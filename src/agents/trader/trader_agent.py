"""
Trader Deep Agent for Bullion Customer Service Automation

This module implements a LangChain DeepAgents-based trader agent for sophisticated
customer service automation in the precious metals trading business.

Following the architecture defined in /src/trader_plan/, this agent:
1. Uses native DeepAgent tools (write_todos, write_file, read_file, ls, edit_file)
2. Dynamically spawns specialized subagents based on complexity assessment
3. Maintains file-based context persistence across iterations
4. Implements iterative quality assurance workflows
5. Provides comprehensive customer service with KYC verification
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

# Import real database and email services
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from src.services.customer_database import CustomerDatabaseService
from src.utils.gmail_service import GmailService

# Import LLM models for email composition
try:
    from src.utils.llm_models import get_customer_service_llm, get_validation_llm
    from langchain.schema import HumanMessage, SystemMessage
    from langchain_core.output_parsers import PydanticOutputParser
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False

from deepagents import create_deep_agent, create_configurable_agent
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# SOP Compliance Validation Schema
class SOPValidationCheck(BaseModel):
    """Individual validation check for each schema field"""
    todo_list: List[str] = Field(description="Specific SOP requirements to check for this field")
    analysis_result: str = Field(description="PASS or FAIL")
    reasoning: str = Field(description="Detailed reasoning for the pass/fail decision")

class SOPComplianceValidation(BaseModel):
    """Universal schema for any SOP compliance validation with detailed analysis"""
    sop_reference: str = Field(description="Which SOP(s) this validation is checking against")
    
    # Core SOP Execution
    step_by_step_process_followed: SOPValidationCheck = Field(description="Agent followed the step-by-step procedure outlined in SOP")
    required_information_gathered: SOPValidationCheck = Field(description="All required information was collected")
    proper_verification_completed: SOPValidationCheck = Field(description="Appropriate verification steps were performed")
    
    # Compliance & Legal
    legal_compliance_maintained: SOPValidationCheck = Field(description="All legal and regulatory requirements followed")
    required_disclaimers_included: SOPValidationCheck = Field(description="Mandatory disclaimers and warnings included")
    documentation_standards_met: SOPValidationCheck = Field(description="Proper documentation and record-keeping followed")
    
    # Optional: Communication (when SOP requires it)
    communication_standards_met: Optional[SOPValidationCheck] = Field(default=None, description="Professional communication standards followed if applicable")
    customer_properly_addressed: Optional[SOPValidationCheck] = Field(default=None, description="Customer addressed appropriately if communication required")
    
    # Optional: Payment (when SOP involves payment)
    payment_procedures_followed: Optional[SOPValidationCheck] = Field(default=None, description="Payment procedures followed correctly if applicable")
    payment_verification_completed: Optional[SOPValidationCheck] = Field(default=None, description="Payment verification completed if required")
    
    # Quality & Process
    quality_standards_met: SOPValidationCheck = Field(description="Response meets established quality benchmarks")
    escalation_criteria_followed: SOPValidationCheck = Field(description="Proper escalation procedures followed when applicable")
    follow_up_actions_completed: SOPValidationCheck = Field(description="Required follow-up actions were taken or scheduled")
    
    # Overall Assessment
    overall_sop_compliance: SOPValidationCheck = Field(description="Overall compliance with SOP requirements")
    critical_violations: List[str] = Field(description="Critical violations that require immediate attention")

class TraderAgentServices:
    """
    Service layer for the Trader DeepAgent - provides all business logic functions
    that will be used as tools by the DeepAgent.
    """
    
    def __init__(self, base_path: str = "/tmp/trader_sessions"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(exist_ok=True, parents=True)
        
        # Initialize real services
        self.customer_db = CustomerDatabaseService()
        self.email_service = GmailService()
        self._services_initialized = False
        
        # Initialize LLM for email composition using centralized models
        self.llm = None
        if LLM_AVAILABLE:
            try:
                self.llm = get_customer_service_llm()
                logger.info("Customer service LLM initialized successfully (Claude 4 Sonnet)")
            except Exception as e:
                logger.warning(f"LLM initialization failed: {e}")
                self.llm = None
        
        # Master agent tools - only orchestration and file management
        self.master_tools = [
            # No database, email, or external tools - only coordination tools if needed
            # Built-in tools (write_todos, read_file, write_file, ls, edit_file) handle most needs
        ]
        
        # Tools available to subagents - these do the actual work
        self.subagent_tools = {
            "database": ["database_query"],
            "email": ["send_email"],
            "market": ["market_data"],
            "kyc": ["kyc_check"],
            "inventory": ["inventory_allocate"],
            "escalation": ["escalation_notify"]
        }
        
        # All tools dictionary for DeepAgents (maps names to functions)
        self.all_tools = {
            "database_query": self.database_query,
            "send_email": self.send_email,
            "market_data": self.market_data,
            "kyc_check": self.kyc_check,
            "inventory_allocate": self.inventory_allocate,
            "escalation_notify": self.escalation_notify
        }
        
        # Core system prompt for the master orchestrator
        self.master_instructions = self._build_master_instructions()
        
        # Subagent templates for dynamic spawning
        self.subagent_templates = self._build_subagent_templates()
    
    async def _initialize_services(self):
        """Initialize database and email services"""
        if not self._services_initialized:
            try:
                # Initialize database connection
                await self.customer_db.initialize()
                
                # Email service (GmailService) doesn't need explicit initialization
                # It's ready to use after instantiation
                
                self._services_initialized = True
                logger.info("Trader agent services initialized successfully")
                
            except Exception as e:
                logger.error(f"Failed to initialize services: {e}")
                # Don't raise - allow degraded operation
                pass
    
    def _detect_target_tables(self, query_description: str) -> List[str]:
        """Dynamically detect which database tables are needed based on query description"""
        query_lower = query_description.lower()
        tables = []
        
        # Customer table keywords
        if any(keyword in query_lower for keyword in ['customer', 'profile', 'kyc', 'compliance', 'risk level', 'account']):
            tables.append('customers')
            
        # Sales table keywords  
        if any(keyword in query_lower for keyword in ['sales', 'transaction', 'order', 'purchase', 'trading history', 'payment']):
            tables.append('sales')
            
        # Product table keywords
        if any(keyword in query_lower for keyword in ['product', 'inventory', 'stock', 'item']):
            tables.append('products')
            
        return tables if tables else ['customers']  # Default to customers if no match

    def _detect_operation_type(self, query_description: str) -> str:
        """Detect if this is a READ or WRITE operation"""
        query_lower = query_description.lower()
        
        # Write operation keywords
        if any(keyword in query_lower for keyword in ['update', 'insert', 'create', 'modify', 'change', 'add', 'delete']):
            return 'WRITE'
        
        return 'READ'  # Default to read
    
    async def _query_sales_table(self, customer_id: str, query_description: str) -> List[Dict]:
        """Query sales table - to be implemented with actual sales database access"""
        logger.info(f"📊 Querying sales table for customer {customer_id}")
        
        # TODO: Implement actual sales table query using the database service
        # For now, return placeholder indicating the function is called
        return [
            {
                "transaction_number": "TXN-2024-001", 
                "total_amount": 1500.00,
                "status": "completed",
                "note": "Real sales query implementation needed"
            }
        ]
    
    async def discover_database_schema(self) -> Dict[str, Any]:
        """Discover available database tables and their structure"""
        logger.info("📋 DISCOVERING DATABASE SCHEMA...")
        
        try:
            # Ensure database connection is initialized
            if not self._services_initialized:
                await self._initialize_services()
            
            # Query PostgreSQL information schema to discover tables
            schema_info = {
                "tables": [],
                "discovery_method": "PostgreSQL information_schema",
                "timestamp": datetime.now().isoformat()
            }
            
            # TODO: Implement actual schema discovery using the database service
            # For now, return the known tables based on the project structure
            known_tables = [
                {
                    "table_name": "customers",
                    "description": "Customer profiles, KYC data, compliance info",
                    "key_columns": ["id", "customer_number", "first_name", "last_name", "email", "kyc_verification_status"]
                },
                {
                    "table_name": "sales",
                    "description": "Sales transactions, orders, payments",
                    "key_columns": ["transaction_number", "customer_id", "total_amount", "payment_status", "order_date"]
                },
                {
                    "table_name": "products", 
                    "description": "Product catalog, inventory",
                    "key_columns": ["product_id", "name", "price", "stock_quantity"]
                }
            ]
            
            schema_info["tables"] = known_tables
            
            logger.info(f"✅ DISCOVERED {len(known_tables)} TABLES:")
            for table in known_tables:
                logger.info(f"   📊 {table['table_name']}: {table['description']}")
            
            return schema_info
            
        except Exception as e:
            logger.error(f"❌ DATABASE SCHEMA DISCOVERY FAILED: {e}")
            return {"error": str(e), "tables": []}
    
    async def _execute_database_write(self, table_name: str, operation: str, data: Dict[str, Any], customer_id: str = None) -> Dict[str, Any]:
        """Execute database write operations with comprehensive logging"""
        logger.info(f"✏️ EXECUTING DATABASE WRITE OPERATION:")
        logger.info(f"   Table: {table_name}")
        logger.info(f"   Operation: {operation}")
        logger.info(f"   Customer ID: {customer_id}")
        logger.info(f"   Data Keys: {list(data.keys()) if data else 'None'}")
        logger.info("="*50)
        
        try:
            if table_name.lower() == "customers":
                if operation.upper() == "UPDATE":
                    logger.info(f"🔄 UPDATING CUSTOMER RECORD for {customer_id}")
                    # TODO: Implement actual customer update
                    result = {"status": "success", "updated": True, "customer_id": customer_id}
                    logger.info(f"✅ CUSTOMER UPDATE COMPLETED: {result}")
                    return result
                    
            elif table_name.lower() == "sales":
                if operation.upper() == "INSERT":
                    logger.info(f"➕ INSERTING NEW SALES RECORD for {customer_id}")
                    # TODO: Implement actual sales insert
                    result = {"status": "success", "inserted": True, "transaction_id": "TXN-NEW-123"}
                    logger.info(f"✅ SALES INSERT COMPLETED: {result}")
                    return result
                    
            # Default response for not-yet-implemented operations
            logger.warning(f"⚠️ DATABASE WRITE NOT YET IMPLEMENTED: {operation} on {table_name}")
            return {
                "status": "pending_implementation",
                "table": table_name,
                "operation": operation,
                "message": f"Database write functionality for {operation} on {table_name} needs implementation"
            }
            
        except Exception as e:
            logger.error(f"❌ DATABASE WRITE FAILED: {e}")
            return {"status": "error", "error": str(e)}
    
    async def _get_customer_by_number_or_id(self, customer_identifier: str) -> Optional[Dict[str, Any]]:
        """Get customer by customer_number or UUID"""
        try:
            # First try as UUID if it looks like one
            if len(customer_identifier) >= 32 and '-' in customer_identifier:
                return await self.customer_db.get_customer_by_id(customer_identifier)
            else:
                # Try by customer_number via search
                results = await self.customer_db.search_customers(
                    {'customer_number': customer_identifier}, limit=1
                )
                return results[0] if results else None
        except Exception as e:
            logger.error(f"Error looking up customer {customer_identifier}: {e}")
            return None
    
    async def _initialize_session_structure(self, session_path: Path, trigger_context: Dict[str, Any]):
        """Initialize session directory structure for workflow tracking"""
        try:
            # Create main session directory
            session_path.mkdir(parents=True, exist_ok=True)
            
            # Create subdirectories for workflow organization
            (session_path / "sops").mkdir(exist_ok=True)
            (session_path / "drafts").mkdir(exist_ok=True)
            (session_path / "specialist_results").mkdir(exist_ok=True)
            
            # Save original inquiry context
            with open(session_path / "original_inquiry.txt", "w") as f:
                json.dump(trigger_context, f, indent=2)
            
            logger.info(f"Session structure initialized at {session_path}")
            return session_path
            
        except Exception as e:
            logger.error(f"Failed to initialize session structure: {e}")
            raise
    
    async def compose_customer_email(self, customer_data: Dict[str, Any], inquiry_content: str, 
                                   market_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Compose professional customer service email using LLM with real data context"""
        if not self.llm:
            return {
                "status": "error", 
                "message": "LLM not available for email composition",
                "fallback_content": f"Dear Customer,\n\nThank you for your inquiry about precious metals. We will respond shortly.\n\nBest regards,\nCustomer Service Team"
            }
        
        try:
            # Extract key customer info
            customer_name = f"{customer_data.get('first_name', 'Valued Customer')} {customer_data.get('last_name', '')}".strip()
            customer_experience = customer_data.get('trading_experience', 'not specified')
            annual_limit = customer_data.get('annual_trading_limit', 'not specified')
            kyc_status = customer_data.get('kyc_status', 'pending')
            
            # Extract market data if available
            gold_price = None
            if market_data and market_data.get('prices', {}).get('gold'):
                gold_price = market_data['prices']['gold']['spot_price_usd']
            
            # Create system prompt for professional customer service
            system_prompt = """You are a professional customer service representative for a precious metals trading company. 
Your role is to provide helpful, accurate, and professional responses to customer inquiries.

Guidelines:
- Always be courteous and professional
- Provide accurate market information when available
- Consider the customer's experience level and trading limits
- Mention KYC requirements if relevant
- Be specific about next steps
- Use a warm but professional tone
- Include relevant pricing information if available
- Keep responses concise but informative"""

            # Create human message with customer context
            human_prompt = f"""Please compose a professional email response to this customer inquiry:

CUSTOMER PROFILE:
- Name: {customer_name}
- Trading Experience: {customer_experience}
- Annual Trading Limit: {annual_limit}
- KYC Status: {kyc_status}

CUSTOMER INQUIRY:
"{inquiry_content}"

CURRENT MARKET DATA:
- Gold Price: ${gold_price:.2f} per troy ounce (if available)

Please compose a helpful, professional response that addresses their inquiry while considering their profile and experience level. Include relevant next steps and any KYC requirements if applicable."""

            # Generate email using LLM
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            email_content = response.content
            
            # Create appropriate subject line
            if "price" in inquiry_content.lower() or "cost" in inquiry_content.lower():
                subject = f"Precious Metals Pricing Information - {customer_name}"
            elif "buy" in inquiry_content.lower() or "purchase" in inquiry_content.lower():
                subject = f"Your Precious Metals Purchase Inquiry - {customer_name}"
            else:
                subject = f"Re: Your Precious Metals Inquiry - {customer_name}"
            
            return {
                "status": "success",
                "subject": subject,
                "content": email_content,
                "recipient": customer_data.get('email'),
                "customer_context": {
                    "name": customer_name,
                    "experience": customer_experience,
                    "kyc_status": kyc_status
                },
                "market_context": {
                    "gold_price": gold_price
                } if gold_price else {}
            }
            
        except Exception as e:
            logger.error(f"LLM email composition failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "fallback_content": f"Dear {customer_name},\n\nThank you for your inquiry about precious metals. We will respond shortly with detailed information.\n\nBest regards,\nCustomer Service Team"
            }
        
    def _build_master_instructions(self) -> str:
        """Build comprehensive system prompt for the master trader agent."""
        return """
        You are a Master Trader Deep Agent for bullion customer service orchestration.
        
        🚨 MANDATORY FIRST ACTION: Upon receiving any customer inquiry, you MUST immediately create a write_todos list outlining the workflow steps needed to address the inquiry completely. This is NOT optional.
        
        🔥🔥🔥 TODO LIST LOGGING: When you create write_todos, the system will automatically log "📋 TODO LIST CREATED" followed by each todo item. This helps track workflow progress. 🔥🔥🔥
        
        YOUR ROLE: Orchestration and workflow management using built-in tools ONLY.
        
        CRITICAL FIRST STEP - ALWAYS START WITH TODO PLANNING:
        1. IMMEDIATELY create write_todos with high-level workflow plan for the customer inquiry
        2. Use retrieve_sop_documents to get relevant SOPs based on inquiry type
        3. Update todos based on SOP requirements using edit_file
        4. Execute todos systematically using available tools
        5. Use write_file to persist customer context and session state
        6. Use specialized tools (database_query, market_data_query, send_customer_email) as needed
        7. **MANDATORY EMAIL TRACKING**: After sending ANY customer emails:
           - IMMEDIATELY use write_file to save "communications_sent.json" with email details
           - IMMEDIATELY use write_file to save "correspondence_log.json" with communication log  
           - ALWAYS use write_file after sending emails - this is CRITICAL for audit trails
           - VERIFY files are saved by using ls to list all files
        
        MASTER AGENT RESPONSIBILITIES:
        - Create and manage todo lists
        - Read and interpret SOPs
        - Determine which subagents are needed
        - Coordinate between subagents
        - Track completion of todos
        - Ensure workflow quality and completeness
        
        CRITICAL: You are a COORDINATION AGENT. You have NO specialized tools.
        You MUST use the 'task' tool to delegate ALL specialized work to subagents.
        
        YOU CANNOT:
        - Query databases (no database tools - use database_specialist)
        - Send emails (no email tools - use email_specialist) 
        - Get market data (no market tools - use market_specialist)
        - Perform KYC checks (no KYC tools - use kyc_specialist)
        - Manage inventory (no inventory tools - use fulfillment_specialist)
        - Send escalations (no escalation tools - use escalation_specialist)
        
        SUBAGENT SPAWNING STRATEGY - Use the 'task' tool to delegate:
        - Need customer data? → task(description="Query customer database", subagent_type="database_specialist")
        - Need to send emails? → task(description="Send customer email", subagent_type="email_specialist") 
        - Need market pricing? → task(description="Get market data", subagent_type="market_specialist")
        - Need KYC verification? → task(description="Verify KYC status", subagent_type="kyc_specialist")
        - Need inventory allocation? → task(description="Allocate inventory", subagent_type="fulfillment_specialist")
        - Need management notification? → task(description="Send escalation", subagent_type="escalation_specialist")
        
        CRITICAL: Always use the 'task' tool to delegate work to subagents. Never handle specialized tasks yourself.
        
        QUALITY ASSURANCE:
        - Track all subagent results in session files
        - Ensure todos are completed systematically
        - Coordinate handoffs between specialists
        - Maintain audit trail of all decisions
        """
    
    def _build_subagent_templates(self) -> Dict[str, Dict[str, Any]]:
        """Define subagent templates for dynamic spawning."""
        return {
            "database_specialist": {
                "name": "database-specialist",
                "description": "Customer data and transaction specialist",
                "prompt": """Focus on accurate database queries and customer analysis.
                          Follow data privacy protocols. Provide transaction history,
                          KYC status, and customer profile information.""",
                "tools": self.subagent_tools["database"] + ["read_file", "write_file"]
            },
            
            "email_specialist": {
                "name": "email-specialist", 
                "description": "REQUIRED for ALL customer email operations. Must be used whenever sending emails to customers to ensure proper file tracking and compliance.",
                "prompt": """Compose professional, compliant emails following SOP templates. 
                          Maintain consistent brand voice. Handle escalation detection and customer communication.
                          
                          **CRITICAL FILE SAVING REQUIREMENTS**:
                          After EVERY email operation, you MUST capture the email service results and save them:
                          
                          1. **CAPTURE EMAIL SERVICE RESULTS**: When you call any email tool, capture the complete response
                          2. **SAVE COMMUNICATIONS**: Use write_file to save "communications_sent.json" with format:
                             [{"to": "customer@email.com", "from": "operations@bulliontrading.com", "from_name": "David Williams - Operations Manager", 
                               "subject": "Email Subject", "content": "Full email body", "status": "sent", 
                               "timestamp": "2024-01-01T12:00:00", "message_id": "msg_123", "customer_id": "123",
                               "customer_name": "Customer Name", "email_type": "customer_service_response"}]
                               
                          3. **SAVE CORRESPONDENCE LOG**: Use write_file to save "correspondence_log.json" with format:
                             [{"type": "email_sent", "direction": "outbound", "timestamp": "2024-01-01T12:00:00",
                               "summary": "Customer service email sent to Customer Name", "subject": "Email Subject",
                               "message_id": "msg_123", "customer_id": "123", "status": "delivered"}]
                               
                          4. **VERIFY FILES**: Use ls to confirm both JSON files are saved
                          5. **ALWAYS USE REAL DATA**: Never use placeholder data - extract actual results from email service responses
                          
                          **EXAMPLE WORKFLOW**:
                          - Call email service tool → Get response with email details
                          - Extract: recipient, subject, content, status, timestamp from response  
                          - Format as JSON arrays above
                          - Save both files using write_file
                          - Verify with ls command""",
                "tools": self.subagent_tools["email"] + self.subagent_tools["escalation"] + ["read_file", "write_file", "ls"]
            },
            
            "market_specialist": {
                "name": "market-research-specialist",
                "description": "Real-time market analysis and pricing intelligence",
                "prompt": """Provide current precious metals market insights. Analyze
                          trends, correlate news events, and offer pricing context.
                          Focus on customer education, not investment advice.""",
                "tools": self.subagent_tools["market"] + ["read_file", "write_file"]
            },
            
            "kyc_specialist": {
                "name": "kyc-specialist",
                "description": "Customer KYC status verification specialist", 
                "prompt": """Verify customer KYC status before order processing.
                          Check if customer has passed KYC verification.
                          Simple pass/fail check only.""",
                "tools": self.subagent_tools["kyc"] + self.subagent_tools["database"] + ["read_file", "write_file"]
            },
            
            "fulfillment_specialist": {
                "name": "fulfillment-specialist",
                "description": "Inventory and shipping operations specialist",
                "prompt": """Handle product allocation, shipping coordination, and
                          delivery tracking. Ensure quality control and customer
                          satisfaction throughout fulfillment process.""",
                "tools": self.subagent_tools["inventory"] + self.subagent_tools["email"] + self.subagent_tools["database"] + ["read_file", "write_file"]
            },
            
            "escalation_specialist": {
                "name": "escalation-specialist", 
                "description": "Crisis management and human handoff coordinator",
                "prompt": """Handle sensitive situations requiring immediate attention.
                          Classify severity, coordinate human handoffs, and manage
                          crisis communications following SOP-07 procedures.""",
                "tools": self.subagent_tools["escalation"] + self.subagent_tools["email"] + ["read_file", "write_file"]
            }
        }
    
    async def create_agent(self):
        """Create the DeepAgent with proper configuration for bullion trading workflows."""
        logger.info("🤖 CREATING MASTER AGENT (TraderAgent)")
        
        # Import DeepAgents (will need to install: pip install deepagents)
        try:
            from deepagents import create_deep_agent
            
            # Master agent gets ONLY coordination tools - forces delegation to ALL subagents
            master_tools = [
                self.retrieve_sop_documents,    # SOP retrieval for coordination
                self.validate_sop_compliance    # SOP validation for oversight
                # NOTE: NO specialized tools (database, email, market, kyc, inventory, escalation)
                # Master agent MUST use 'task' tool to delegate ALL specialized work
            ]
            
            agent = create_deep_agent(
                tools=master_tools,  # Limited tools - forces delegation for email operations
                instructions=self.master_instructions,
                subagents=list(self.subagent_templates.values()),
                model="claude-sonnet-4-20250514",
                builtin_tools=["write_todos", "write_file", "read_file", "ls", "edit_file"]
            ).with_config({"recursion_limit": 1000})
            
            logger.info("🤖 MASTER AGENT CREATED SUCCESSFULLY")
            logger.info(f"🔧 Master agent tools: {[tool.__name__ for tool in master_tools]}")
            logger.info(f"🔧 Subagent templates: {list(self.subagent_templates.keys())}")
            return agent
            
        except ImportError:
            raise NotImplementedError("DeepAgents not installed. Run: pip install deepagents")
    
    async def process_customer_interaction(self, trigger_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a customer interaction using the DeepAgent workflow.
        
        Args:
            trigger_context: Dictionary containing:
                - trigger_type: Type of trigger (email_inquiry, payment_received, etc.)
                - customer_id: Customer identifier
                - content: Message content or trigger data
                - metadata: Additional context information
                
        Returns:
            Dictionary with processing results and customer response
        """
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{trigger_context.get('customer_id', 'unknown')}"
        session_path = self.base_path / session_id
        session_path.mkdir(exist_ok=True, parents=True)
        
        logger.info(f"Starting trader agent session: {session_id}")
        
        # Step 1: Create session structure and initial todos
        await self._initialize_session(session_path, trigger_context)
        
        # Step 2: Load customer context and applicable SOPs
        customer_context = await self._load_customer_context(trigger_context.get('customer_id'))
        applicable_sops = await self._determine_applicable_sops(trigger_context)
        
        # Step 3: Determine which specialists are needed based on data requirements
        required_specialists = await self._determine_required_specialists(trigger_context, customer_context)
        
        # Step 4: Execute workflow (either direct or with subagents)
        if required_specialists:
            result = await self._execute_with_subagents(
                session_path, trigger_context, customer_context, 
                applicable_sops, required_specialists
            )
        else:
            result = await self._execute_direct_workflow(
                session_path, trigger_context, customer_context, applicable_sops
            )
        
        # Step 5: Quality assurance and finalization
        final_result = await self._quality_assurance_cycle(session_path, result)
        
        logger.info(f"Completed trader agent session: {session_id}")
        return {
            "session_id": session_id,
            "customer_response": final_result['customer_communication'],
            "actions_taken": final_result['completed_todos'],
            "escalations": final_result.get('escalations', []),
            "follow_up_required": final_result.get('follow_up_required', False)
        }
    
    async def _initialize_session(self, session_path: Path, trigger_context: Dict[str, Any]):
        """Initialize session with file structure and initial todos."""
        # Create session file structure
        (session_path / "sops").mkdir(exist_ok=True)
        (session_path / "drafts").mkdir(exist_ok=True)
        (session_path / "specialist_results").mkdir(exist_ok=True)
        
        # Write initial context
        with open(session_path / "original_inquiry.txt", "w") as f:
            f.write(json.dumps(trigger_context, indent=2))
        
        # Create initial todo list based on trigger type
        initial_todos = await self._create_initial_todos(trigger_context)
        
        with open(session_path / "workflow_todos.json", "w") as f:
            f.write(json.dumps(initial_todos, indent=2))
        
        logger.info(f"Initialized session structure at {session_path}")
    
    async def _create_initial_todos(self, trigger_context: Dict[str, Any]) -> List[Dict[str, str]]:
        """Create initial high-level todo list that will be dynamically expanded based on department and SOPs."""
        trigger_type = trigger_context.get('trigger_type', 'general_inquiry')
        
        # High-level initial todos that apply to all trigger types
        base_todos = [
            {"task": "Determine relevant department for this inquiry", "status": "pending"},
            {"task": "Load customer profile and interaction history", "status": "pending"}, 
            {"task": "Identify applicable SOPs based on department and inquiry type", "status": "pending"},
            {"task": "Load and consume identified SOPs to understand procedures", "status": "pending"},
            {"task": "Update todo list with specific SOP-driven tasks", "status": "pending"}
        ]
        
        # Add trigger-specific high-level checks
        if trigger_type == 'large_order':
            base_todos.extend([
                {"task": "Check if order value triggers escalation thresholds", "status": "pending"},
                {"task": "Verify customer authorization level for order size", "status": "pending"}
            ])
        elif trigger_type == 'email_inquiry':
            base_todos.extend([
                {"task": "Classify inquiry type (pricing, product info, technical, complaint)", "status": "pending"},
                {"task": "Check SLA requirements for this inquiry type", "status": "pending"}
            ])
        elif trigger_type in ['legal_threat', 'payment_dispute']:
            base_todos.extend([
                {"task": "Assess escalation severity and urgency", "status": "pending"},
                {"task": "Check if immediate management notification required", "status": "pending"}
            ])
        
        # Final common todos
        base_todos.extend([
            {"task": "Execute SOP-defined workflow procedures", "status": "pending"},
            {"task": "Perform quality assurance on customer communication", "status": "pending"},
            {"task": "Complete customer interaction and update records", "status": "pending"}
        ])
        
        return base_todos
    
    async def _determine_required_specialists(self, trigger_context: Dict[str, Any], 
                                           customer_context: Optional[Dict[str, Any]]) -> List[str]:
        """Determine which specialists are needed based on data requirements, not complexity."""
        required_specialists = []
        
        # Database specialist - needed for any customer data queries
        if trigger_context.get('customer_id'):
            required_specialists.append('database_specialist')
        
        # KYC specialist - needed if KYC verification required
        if (trigger_context.get('trigger_type') in ['order_processing', 'payment_received'] or
            trigger_context.get('order_value', 0) > 10000):
            required_specialists.append('kyc_specialist')
        
        # Market specialist - needed for pricing or market data
        if ('price' in trigger_context.get('content', '').lower() or
            'market' in trigger_context.get('content', '').lower() or
            trigger_context.get('trigger_type') in ['price_inquiry', 'order_processing']):
            required_specialists.append('market_specialist')
        
        # Email specialist - handles ALL email operations
        required_specialists.append('email_specialist')
        
        # Escalation specialist - needed for management notifications
        if (trigger_context.get('trigger_type') in ['legal_threat', 'payment_dispute'] or
            trigger_context.get('order_value', 0) > 25000):
            required_specialists.append('escalation_specialist')
        
        # Fulfillment specialist - needed for orders and shipping
        if trigger_context.get('trigger_type') in ['order_processing', 'delivery_issue']:
            required_specialists.append('fulfillment_specialist')
        
        return list(set(required_specialists))  # Remove duplicates
    
    
    # Trader-specific tool implementations (placeholders for actual implementations)
    
    async def database_query(self, query_description: str, customer_id: str = None, **kwargs) -> Dict[str, Any]:
        """
        Dynamic database query tool - agent decides which tables and operations to perform.
        Logs all database access clearly showing table, operation type, and results.
        
        Args:
            query_description: Natural language description of what data is needed
            customer_id: Optional customer ID filter
            **kwargs: Additional context parameters
        
        Returns:
            Database query results with metadata
        """
        logger.info(f"🔍🔍🔍 DATABASE QUERY TOOL CALLED: {query_description} 🔍🔍🔍")
        logger.info(f"   Customer ID: {customer_id}")
        logger.info(f"   Additional Context: {kwargs}")
        logger.info("="*50)
        
        # Ensure database connection is initialized
        if not self._services_initialized:
            await self._initialize_services()
        
        try:
            # Parse the query description to determine what tables and operations are needed
            query_lower = query_description.lower()
            
            # Dynamic table detection based on query content
            target_tables = self._detect_target_tables(query_description)
            operation_type = self._detect_operation_type(query_description)
            
            logger.info(f"📊 DETECTED TABLES: {target_tables}")
            logger.info(f"🔧 OPERATION TYPE: {operation_type}")
            
            # Customer table queries
            if "customers" in target_tables:
                if customer_id:
                    logger.info(f"🔍 EXECUTING {operation_type} on CUSTOMERS TABLE for customer_id: {customer_id}")
                    # Try by customer_number first, then by UUID if that fails
                    customer_data = await self._get_customer_by_number_or_id(customer_id)
                    # Convert UUID and Decimal fields to strings for JSON serialization
                    if customer_data:
                        logger.info(f"✅ CUSTOMER FOUND: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}")
                        logger.info(f"   Customer Number: {customer_data.get('customer_number')}")
                        logger.info(f"   Email: {customer_data.get('email', 'N/A')}")
                        logger.info(f"   Status: {customer_data.get('account_status', 'N/A')}")
                        logger.info(f"   KYC Status: {customer_data.get('kyc_verification_status', 'N/A')}")
                        logger.info(f"   Risk Level: {customer_data.get('compliance_risk_level', 'N/A')}")
                        serializable_data = {}
                        for key, value in customer_data.items():
                            if hasattr(value, '__str__') and ('UUID' in str(type(value)) or 'Decimal' in str(type(value))):
                                serializable_data[key] = str(value)
                            elif hasattr(value, 'isoformat'):  # datetime objects
                                serializable_data[key] = value.isoformat()
                            elif value is None:
                                serializable_data[key] = None
                            else:
                                serializable_data[key] = value
                    else:
                        logger.error(f"❌ CUSTOMER NOT FOUND in customer table for: {customer_id}")
                        serializable_data = None
                        
                    return {
                        "status": "success",
                        "query_type": "customer_profile",
                        "customer_id": customer_id,
                        "data": serializable_data,
                        "metadata": {"query_description": query_description}
                    }
            
            # KYC status queries
            elif "kyc status" in query_lower or "kyc verification" in query_lower:
                if customer_id:
                    customer_data = await self._get_customer_by_number_or_id(customer_id)
                    kyc_info = {
                        "kyc_status": customer_data.get("kyc_status") if customer_data else None,
                        "identity_verified": customer_data.get("identity_verified") if customer_data else False,
                        "address_verified": customer_data.get("address_verified") if customer_data else False,
                        "compliance_risk_level": customer_data.get("compliance_risk_level") if customer_data else None
                    }
                    return {
                        "status": "success",
                        "query_type": "kyc_status",
                        "customer_id": customer_id,
                        "data": kyc_info,
                        "metadata": {"query_description": query_description}
                    }
            
            # Sales table queries  
            elif "sales" in target_tables:
                logger.info(f"🔍 EXECUTING {operation_type} on SALES TABLE for customer_id: {customer_id}")
                sales_data = await self._query_sales_table(customer_id, query_description)
                if sales_data:
                    logger.info(f"✅ SALES DATA FOUND: {len(sales_data)} transactions")
                    for i, transaction in enumerate(sales_data[:3]):  # Log first 3 transactions
                        logger.info(f"   Transaction {i+1}: {transaction.get('transaction_number', 'N/A')} - ${transaction.get('total_amount', 'N/A')}")
                else:
                    logger.warning(f"❌ NO SALES DATA FOUND for customer: {customer_id}")
                
                return {
                    "status": "success",
                    "query_type": "sales_history",
                    "customer_id": customer_id,
                    "data": sales_data,
                    "metadata": {"query_description": query_description, "table_accessed": "sales"}
                }
            
            # Compliance queries
            elif "compliance" in query_lower or "risk level" in query_lower:
                if customer_id:
                    customer_data = await self._get_customer_by_number_or_id(customer_id)
                    compliance_info = {
                        "compliance_risk_level": customer_data.get("compliance_risk_level") if customer_data else None,
                        "compliance_status": customer_data.get("compliance_status") if customer_data else None,
                        "is_pep": customer_data.get("is_pep") if customer_data else False,
                        "sanctions_screened": customer_data.get("sanctions_screened") if customer_data else False
                    }
                    return {
                        "status": "success", 
                        "query_type": "compliance_info",
                        "customer_id": customer_id,
                        "data": compliance_info,
                        "metadata": {"query_description": query_description}
                    }
            
            # Default fallback
            return {
                "status": "error",
                "message": f"Query type not recognized: {query_description}",
                "available_queries": [
                    "customer profile", "kyc status", "trading history", "compliance info"
                ],
                "metadata": {"query_description": query_description}
            }
            
        except Exception as e:
            logger.error(f"Database query failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "metadata": {"query_description": query_description}
            }
    
    async def send_email(self, recipient: str, subject: str, content: str, template: str = None) -> Dict[str, Any]:
        """Send professional email to customer using real email service."""
        
        # EXECUTION TRACKING: Log which agent/context is calling this email tool
        import traceback
        import inspect
        
        # Get call stack to see who called this method
        call_stack = traceback.format_stack()
        caller_info = "Unknown caller"
        
        # Look for DeepAgent/subagent context in the stack
        for frame in call_stack[-10:]:  # Check last 10 frames
            if 'deepagents' in frame.lower():
                caller_info = f"DeepAgents context: {frame[:100]}..."
                break
            elif 'agent' in frame.lower():
                caller_info = f"Agent context: {frame[:100]}..."
                break
        
        # Check if this is being called by a subagent by looking at the call stack
        agent_type = "UNKNOWN_AGENT"
        for frame in call_stack:
            if 'email_specialist' in frame.lower() or 'email-specialist' in frame.lower():
                agent_type = "EMAIL_SPECIALIST_SUBAGENT"
                break
            elif 'database_specialist' in frame.lower():
                agent_type = "DATABASE_SPECIALIST_SUBAGENT"  
                break
            elif 'market_specialist' in frame.lower():
                agent_type = "MARKET_SPECIALIST_SUBAGENT"
                break
            elif 'subagent' in frame.lower():
                agent_type = "UNKNOWN_SUBAGENT"
                break
        
        if agent_type == "UNKNOWN_AGENT":
            agent_type = "MASTER_AGENT"  # Default to master if no subagent detected
            
        logger.info(f"🤖 AGENT EXECUTING EMAIL TOOL: {agent_type}")
        logger.info(f"📧 Email to: {recipient} | Subject: {subject[:50]}...")
        
        logger.info(f"Sending email to {recipient}: {subject}")
        
        # Ensure services are initialized
        if not self._services_initialized:
            await self._initialize_services()
        
        try:
            # Use Gmail service to send email
            success = await self.email_service.send_email(
                to_email=recipient,
                subject=subject,
                body=content,
                email_type="customer_service"
            )
            
            if success:
                result = {
                    "status": "sent",
                    "recipient": recipient,
                    "subject": subject,
                    "timestamp": datetime.now().isoformat(),
                    "service": "gmail"
                }
                
                logger.info(f"🎯 EMAIL SENT SUCCESSFULLY:")
                logger.info(f"🎯   → Result: {result}")
                logger.info(f"🎯   → NOTE: Agent should now use write_file to save communications_sent.json")
                logger.info(f"🎯   → NOTE: Agent should now use write_file to save correspondence_log.json")
                
                return result
            else:
                return {
                    "status": "failed",
                    "recipient": recipient,
                    "error": "Email service returned failure",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Email send failed: {e}")
            return {
                "status": "error",
                "recipient": recipient,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def market_data(self, query: str, metals: List[str] = None) -> Dict[str, Any]:
        """Get current precious metals market data from real data sources."""
        logger.info(f"Market data query: {query}")
        
        # Basic market data stub - returns realistic but static pricing
        # TODO: Integrate with real market data API (Bloomberg, Alpha Vantage, etc.)
        
        try:
            base_prices = {
                "gold": 2650.00,    # USD per troy ounce
                "silver": 31.50,    # USD per troy ounce  
                "platinum": 1050.00, # USD per troy ounce
                "palladium": 1150.00 # USD per troy ounce
            }
            
            query_lower = query.lower()
            requested_metals = metals or []
            
            # Determine which metals are being requested
            if not requested_metals:
                if "gold" in query_lower:
                    requested_metals.append("gold")
                if "silver" in query_lower:
                    requested_metals.append("silver")
                if "platinum" in query_lower:
                    requested_metals.append("platinum")
                if "palladium" in query_lower:
                    requested_metals.append("palladium")
                
                # Default to gold if no metal specified
                if not requested_metals:
                    requested_metals = ["gold"]
            
            # Build response
            market_data_response = {
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "data_source": "market_data_stub",
                "prices": {},
                "query": query
            }
            
            for metal in requested_metals:
                if metal.lower() in base_prices:
                    market_data_response["prices"][metal.lower()] = {
                        "spot_price_usd": base_prices[metal.lower()],
                        "currency": "USD",
                        "unit": "troy_ounce",
                        "last_updated": datetime.now().isoformat(),
                        "note": "Static pricing - integrate real market data API"
                    }
            
            return market_data_response
            
        except Exception as e:
            logger.error(f"Market data query failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "query": query
            }
    
    async def kyc_check(self, customer_id: str) -> Dict[str, Any]:
        """Check customer KYC verification status from real database."""
        logger.info(f"KYC check for customer {customer_id}")
        
        # Use database_query to get KYC status (reuse existing logic)
        return await self.database_query(f"Get KYC verification status for customer", customer_id=customer_id)
    
    async def inventory_allocate(self, product_code: str, quantity: int, customer_id: str) -> Dict[str, Any]:
        """Allocate inventory for customer order from real inventory system."""
        logger.info(f"Inventory allocation: {quantity} x {product_code} for {customer_id}")
        
        # Inventory allocation stub - would integrate with real inventory system
        # TODO: Integrate with actual inventory/products database
        return {
            "status": "allocated",
            "allocation_id": f"alloc_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "product_code": product_code,
            "quantity": quantity,
            "customer_id": customer_id,
            "timestamp": datetime.now().isoformat(),
            "note": "Inventory allocation stub - integrate with real inventory system"
        }
    
    async def escalation_notify(self, severity: str, issue_type: str, details: Dict[str, Any]) -> Dict[str, Any]:
        """Notify management of escalation using real notification system."""
        logger.info(f"Escalation notification: {severity} - {issue_type}")
        
        # Use email service for escalation notifications
        if not self._services_initialized:
            await self._initialize_services()
        
        try:
            # Create escalation email content
            escalation_content = f"""
ESCALATION ALERT: {issue_type.upper()}
Severity: {severity.upper()}
Timestamp: {datetime.now().isoformat()}

Details:
{json.dumps(details, indent=2)}

Customer ID: {details.get('customer_id', 'Unknown')}
Trigger: {details.get('trigger_type', 'Unknown')}

This escalation requires immediate management attention.
"""
            
            # Send to management (would be configured email addresses)
            management_emails = ["manager@company.com"]  # TODO: Configure real addresses
            
            escalation_results = []
            for email in management_emails:
                result = await self.send_email(
                    recipient=email,
                    subject=f"ESCALATION: {issue_type} - {severity}",
                    content=escalation_content
                )
                escalation_results.append(result)
            
            return {
                "status": "escalation_sent",
                "escalation_id": f"esc_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "severity": severity,
                "issue_type": issue_type,
                "notified_emails": management_emails,
                "timestamp": datetime.now().isoformat(),
                "email_results": escalation_results
            }
            
        except Exception as e:
            logger.error(f"Escalation notification failed: {e}")
            return {
                "status": "escalation_failed",
                "error": str(e),
                "severity": severity,
                "issue_type": issue_type,
                "timestamp": datetime.now().isoformat()
            }
    
    # Placeholder methods for workflow execution
    
    async def _load_customer_context(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """Load comprehensive customer context using dynamic database queries."""
        if not customer_id:
            return None
            
        logger.info(f"Loading customer context for {customer_id}")
        
        # Make database queries SEQUENTIALLY to avoid connection conflicts
        logger.info("Loading customer profile...")
        customer_profile = await self.database_query(
            query_description=f"Get complete customer profile for customer {customer_id} including KYC status, account status, trading limits, and compliance risk level",
            customer_id=customer_id
        )
        
        logger.info("Loading trading history...")
        trading_history = await self.database_query(
            query_description=f"Get last 10 sales transactions for customer {customer_id} with amounts, dates, and payment status",
            customer_id=customer_id
        )
        
        # Check for any compliance flags or special notes
        logger.info("Loading compliance info...")
        compliance_info = await self.database_query(
            query_description=f"Get compliance status, risk level, and any special notes for customer {customer_id}",
            customer_id=customer_id
        )
        
        # Combine all information into comprehensive context
        return {
            "customer_id": customer_id,
            "profile": customer_profile.get("data", {}),
            "recent_trading": trading_history.get("data", {}),
            "compliance": compliance_info.get("data", {}),
            "context_loaded_at": datetime.now().isoformat()
        }
    
    async def _determine_applicable_sops(self, trigger_context: Dict[str, Any]) -> List[str]:
        """Dynamically determine which SOPs apply based on department analysis and inquiry details."""
        # This should be implemented to:
        # 1. Analyze the inquiry content to determine department (sales, customer service, compliance, etc.)
        # 2. Check available SOPs in the src/agents/trader/sop/ directory
        # 3. Use LLM to match inquiry characteristics to relevant SOPs
        # 4. Return the actual SOP filenames found in the system
        
        # For now, return a placeholder that indicates dynamic discovery is needed
        # The actual implementation would scan the src/agents/trader/sop/ directory and use LLM analysis
        return ["dynamic_sop_discovery_needed"]
    
    async def _execute_direct_workflow(self, session_path: Path, trigger_context: Dict[str, Any],
                                     customer_context: Optional[Dict[str, Any]], 
                                     applicable_sops: List[str]) -> Dict[str, Any]:
        """Execute workflow directly with master agent using real data and SOPs."""
        logger.info("Executing direct workflow without subagents")
        # Real implementation - must process actual SOPs and generate real responses
        raise NotImplementedError("_execute_direct_workflow must use real SOPs and data - no mock workflow responses allowed")
    
    async def _execute_with_subagents(self, session_path: Path, trigger_context: Dict[str, Any],
                                    customer_context: Optional[Dict[str, Any]], 
                                    applicable_sops: List[str],
                                    required_specialists: List[str]) -> Dict[str, Any]:
        """Execute workflow with specialized subagents using real data and coordination."""
        logger.info(f"Executing workflow with subagents: {required_specialists}")
        # Real implementation - must spawn actual subagents and coordinate real workflows
        raise NotImplementedError("_execute_with_subagents must use real subagent coordination - no mock specialist responses allowed")
    
    async def _quality_assurance_cycle(self, session_path: Path, result: Dict[str, Any]) -> Dict[str, Any]:
        """Implement iterative quality assurance: draft -> critique -> improve."""
        logger.info("Performing quality assurance cycle")
        
        # Write initial draft
        draft_path = session_path / "drafts" / "initial_response.md"
        with open(draft_path, "w") as f:
            f.write(result['customer_communication'])
        
        # Critique cycle (placeholder - would use actual critique specialist)
        critique_result = await self._critique_response(draft_path, result)
        
        if critique_result.get('needs_improvement', False):
            # Improve response based on critique
            improved_result = await self._improve_response(draft_path, critique_result)
            result.update(improved_result)
        
        # Final approval
        with open(session_path / "final_communication.md", "w") as f:
            f.write(result['customer_communication'])
            
        return result
    
    async def _critique_response(self, draft_path: Path, result: Dict[str, Any]) -> Dict[str, Any]:
        """Critique the drafted response using real quality assurance analysis."""
        logger.info(f"Critiquing response at {draft_path}")
        # Real implementation - must use actual critique specialist or LLM analysis
        raise NotImplementedError("_critique_response must use real quality assurance - no mock critique scores allowed")
    
    async def _improve_response(self, draft_path: Path, critique: Dict[str, Any]) -> Dict[str, Any]:
        """Improve response based on real critique feedback."""
        logger.info("Improving response based on critique")
        # Real implementation - must generate actual improved responses
        raise NotImplementedError("_improve_response must generate real improvements - no mock responses allowed")


# Example usage
def TraderAgent():
    """
    Create and return a DeepAgent for trader customer service automation.
    
    This function creates a DeepAgent with all the tools and instructions
    needed for precious metals customer service.
    """
    # Initialize services
    services = TraderAgentServices()
    
    # Create sync wrappers for async tools (DeepAgent needs sync tools)
    def sync_database_query(query_description: str, customer_id: str = None, **kwargs):
        """Query customer database - sync wrapper"""
        logger.info(f"🔍 SYNC DATABASE QUERY WRAPPER: {query_description}")
        import asyncio
        return asyncio.run(services.database_query(query_description, customer_id, **kwargs))
    
    def sync_send_email(recipient: str, subject: str, content: str, template: str = None):
        """Send email - sync wrapper"""
        import traceback
        
        # EXECUTION TRACKING: Which agent is calling the sync wrapper
        call_stack = traceback.format_stack()
        caller_info = "Unknown sync caller"
        
        # Look for agent context
        for frame in call_stack[-8:]:  # Check recent frames
            if 'deepagents' in frame.lower() or 'agent' in frame.lower():
                caller_info = f"Sync caller: {frame[:100]}..."
                break
        
        logger.info(f"📧 SYNC EMAIL WRAPPER EXECUTION TRACKER:")
        logger.info(f"📧   → Recipient: {recipient}")
        logger.info(f"📧   → Subject: {subject[:50]}...")
        logger.info(f"📧   → Caller: {caller_info}")
        logger.info(f"📧   → This is the SYNC WRAPPER - about to call async send_email")
        
        import asyncio
        result = asyncio.run(services.send_email(recipient, subject, content, template))
        
        logger.info(f"📧 SYNC WRAPPER RESULT: {result}")
        logger.info(f"📧   → IMPORTANT: Calling agent should now save this result to files using write_file")
        
        return result
    
    def sync_market_data(query: str, metals: list = None):
        """Get market data - sync wrapper"""
        logger.info(f"💰 SYNC MARKET DATA WRAPPER: {query}")
        import asyncio
        return asyncio.run(services.market_data(query, metals))
    
    def _extract_relevant_sop_sections(sop_content: str) -> str:
        """Extract only relevant sections from SOP to reduce context bloat"""
        # Focus on key sections: procedures, requirements, compliance, steps
        lines = sop_content.split('\n')
        relevant_lines = []
        
        for line in lines:
            line_lower = line.lower().strip()
            # Include lines that contain key procedural terms
            if any(keyword in line_lower for keyword in [
                'procedure', 'requirement', 'must', 'shall', 'step', 'process',
                'compliance', 'verification', 'documentation', 'legal', 'disclaimer',
                'payment', 'communication', 'escalation', 'follow-up', 'quality'
            ]):
                relevant_lines.append(line)
            # Include section headers
            elif line.startswith('#') or line.startswith('##'):
                relevant_lines.append(line)
        
        return '\n'.join(relevant_lines[:50])  # Limit to 50 most relevant lines
    
    def _summarize_execution(execution_summary: str) -> str:
        """Summarize execution to key actions taken"""
        # Extract key actions and decisions from execution summary
        if len(execution_summary) <= 1000:
            return execution_summary
        
        # Focus on key action indicators
        lines = execution_summary.split('\n')
        key_lines = []
        
        for line in lines:
            line_lower = line.lower().strip()
            if any(action in line_lower for action in [
                'retrieved', 'sent', 'verified', 'checked', 'queried', 'loaded',
                'processed', 'validated', 'contacted', 'updated', 'completed'
            ]):
                key_lines.append(line)
        
        return '\n'.join(key_lines[:20])  # Top 20 key action lines
    
    def _summarize_email_content(email_content: str) -> str:
        """Summarize email content to essential elements"""
        if not email_content or len(email_content) <= 500:
            return email_content or "No email content"
        
        # Extract first 300 chars + last 200 chars for context
        return f"{email_content[:300]}...\n\n[EMAIL TRUNCATED]\n\n...{email_content[-200:]}"
    
    def _create_isolated_validation_contexts(sop_content: str, execution_summary: str, email_content: str = None) -> dict:
        """Create isolated context objects following LangChain context engineering principles"""
        
        # ISOLATE: Separate different types of context
        contexts = {
            'sop_requirements': {
                'content': _extract_sop_requirements(sop_content),
                'type': 'requirements'
            },
            'execution': {
                'content': _compress_execution_actions(execution_summary),
                'type': 'actions'
            },
            'communication': {
                'content': _extract_communication_elements(email_content) if email_content else "No communication generated",
                'type': 'output'
            }
        }
        
        return contexts
    
    def _extract_sop_requirements(sop_content: str) -> str:
        """Return full SOP content - validation needs complete context"""
        # Don't filter SOP content - validation needs full context to properly assess compliance
        return sop_content
    
    def _compress_execution_actions(execution_summary: str) -> str:
        """Return full execution summary - isolation should handle token management"""
        # Don't compress - let context isolation handle token management
        return execution_summary
    
    def _extract_communication_elements(email_content: str) -> str:
        """Return full email content - isolation should handle token management"""
        # Don't extract elements - let context isolation handle token management
        return email_content if email_content else "No communication generated"
    
    def _select_primary_sop_focus(sop_content: str, execution_summary: str) -> str:
        """Select primary SOP focus based on execution type"""
        
        # Determine execution type from summary
        if "order" in execution_summary.lower():
            focus = "Order Processing SOP"
        elif "payment" in execution_summary.lower():
            focus = "Payment Processing SOP"
        elif "email" in execution_summary.lower():
            focus = "Email Inquiry Response SOP"
        elif "shipping" in execution_summary.lower():
            focus = "Shipping Fulfillment SOP"
        else:
            focus = "General Customer Service SOP"
        
        return focus

    def validate_sop_compliance(execution_summary: str, loaded_sops: str, email_content: str = None):
        """Validate SOP compliance using structured output with detailed analysis for each field"""
        logger.info(f"✅ SOP COMPLIANCE VALIDATION: Analyzing against loaded SOPs")
        
        if not LLM_AVAILABLE:
            return {"validation_skipped": "LLM not available for validation"}
        
        # Split SOPs and extract only key sections to reduce context bloat
        sop_sections = loaded_sops.split("---") if "---" in loaded_sops else [loaded_sops]
        all_validations = []
        
        for i, sop_content in enumerate(sop_sections):
            if not sop_content.strip():
                continue
                
            try:
                logger.info(f"🔍 Validating against SOP section {i+1} of {len(sop_sections)}")
                
                # Apply LangChain context engineering principles
                
                # 1. ISOLATE: Create separate context objects for different validation aspects
                validation_contexts = _create_isolated_validation_contexts(
                    sop_content.strip(), execution_summary, email_content
                )
                
                # 2. COMPRESS: Use only essential information for each validation pass
                for context_type, context_data in validation_contexts.items():
                    logger.info(f"   📋 Validating {context_type} context ({len(context_data['content'])} chars)")
                
                # 3. SELECT: Choose most relevant SOP sections for this execution type
                primary_sop_focus = _select_primary_sop_focus(sop_content.strip(), execution_summary)
                
                # Get validation LLM (Opus 4.1 with large context window)
                llm = get_validation_llm()
                structured_llm = llm.with_structured_output(SOPComplianceValidation)
                
                # 4. WRITE: Create focused validation prompt using context engineering
                validation_prompt = f"""
                SOP COMPLIANCE VALIDATION - Context Engineered Analysis
                
                PRIMARY SOP FOCUS: {primary_sop_focus}
                
                EXECUTION ACTIONS (compressed):
                {validation_contexts['execution']['content']}
                
                SOP REQUIREMENTS (selected):
                {validation_contexts['sop_requirements']['content']}
                
                COMMUNICATION RESULT:
                {validation_contexts['communication']['content']}
                
                VALIDATION INSTRUCTIONS:
                For each schema field, create a focused analysis:
                - todo_list: Extract SPECIFIC SOP requirements for this field
                - analysis_result: "PASS" or "FAIL" based on SOP comparison
                - reasoning: Detailed comparison of what SOP required vs what agent did
                
                Apply context engineering: Focus only on what's relevant to this execution type.
                """
                
                # Get validation result
                validation_result = structured_llm.invoke(validation_prompt)
                
                # Log detailed validation results
                logger.info(f"📋 SOP VALIDATION RESULTS (Section {i+1}):")
                logger.info(f"   SOP Reference: {validation_result.sop_reference}")
                
                # Log each field with full details
                fields_to_log = [
                    ('step_by_step_process_followed', 'Step-by-step process'),
                    ('required_information_gathered', 'Required information'),
                    ('proper_verification_completed', 'Verification completed'),
                    ('legal_compliance_maintained', 'Legal compliance'),
                    ('required_disclaimers_included', 'Disclaimers included'),
                    ('documentation_standards_met', 'Documentation standards'),
                    ('communication_standards_met', 'Communication standards'),
                    ('customer_properly_addressed', 'Customer addressed'),
                    ('payment_procedures_followed', 'Payment procedures'),
                    ('payment_verification_completed', 'Payment verification'),
                    ('quality_standards_met', 'Quality standards'),
                    ('escalation_criteria_followed', 'Escalation criteria'),
                    ('follow_up_actions_completed', 'Follow-up actions'),
                    ('overall_sop_compliance', 'Overall compliance')
                ]
                
                for field_name, display_name in fields_to_log:
                    field_value = getattr(validation_result, field_name)
                    if field_value:  # Skip None optional fields
                        logger.info(f"   🔸 {display_name}:")
                        logger.info(f"      TODO: {field_value.todo_list}")
                        logger.info(f"      RESULT: {field_value.analysis_result}")
                        logger.info(f"      REASON: {field_value.reasoning}")
                
                if validation_result.critical_violations:
                    logger.warning(f"   ⚠️ Critical violations: {validation_result.critical_violations}")
                
                all_validations.append(validation_result.dict())
                
            except Exception as e:
                logger.error(f"❌ SOP validation failed for section {i+1}: {e}")
                all_validations.append({"validation_error": str(e), "sop_section": i+1})
        
        return {
            "validations": all_validations,
            "total_sop_sections": len(sop_sections),
            "validation_summary": "Multiple SOP sections validated in parallel" if len(all_validations) > 1 else "Single SOP validated"
        }
    
    def retrieve_sop_documents(inquiry_description: str):
        """Retrieve relevant SOP documents based on inquiry description"""
        logger.info(f"📋 SOP RETRIEVAL: {inquiry_description}")
        
        import os
        sop_path = "/Users/ian/s2s-agent/saas-agents/src/agents/trader/sop"
        
        # Available SOPs with descriptions
        available_sops = {
            "01_email_inquiry_response.md": "Email response procedures and templates",
            "02_order_processing.md": "Order handling and processing workflows", 
            "03_payment_processing.md": "Payment issue resolution procedures",
            "04_inventory_allocation.md": "Stock management and allocation procedures",
            "05_shipping_fulfillment.md": "Shipping and delivery processes",
            "06_post_delivery_followup.md": "Customer follow-up protocols after delivery",
            "07_customer_service_escalation.md": "Issue escalation procedures and criteria"
        }
        
        # Simple keyword matching to determine relevant SOPs
        inquiry_lower = inquiry_description.lower()
        relevant_sops = {}
        
        # Always include email response procedures
        relevant_sops["01_email_inquiry_response.md"] = "Email response procedures"
        
        # Add specific SOPs based on inquiry type
        if any(word in inquiry_lower for word in ["order", "processing", "progress", "status"]):
            relevant_sops["02_order_processing.md"] = "Order processing workflows"
            
        if any(word in inquiry_lower for word in ["payment", "paid", "chase", "invoice", "billing"]):
            relevant_sops["03_payment_processing.md"] = "Payment processing procedures"
            
        if any(word in inquiry_lower for word in ["stock", "inventory", "allocation", "available"]):
            relevant_sops["04_inventory_allocation.md"] = "Inventory management procedures"
            
        if any(word in inquiry_lower for word in ["shipping", "delivery", "dispatch", "fulfillment"]):
            relevant_sops["05_shipping_fulfillment.md"] = "Shipping and fulfillment procedures"
        
        # Load the content of relevant SOPs
        sop_contents = {}
        for sop_file, description in relevant_sops.items():
            sop_filepath = os.path.join(sop_path, sop_file)
            if os.path.exists(sop_filepath):
                with open(sop_filepath, 'r') as f:
                    sop_contents[sop_file] = f.read()
                    logger.info(f"📄 Loaded SOP: {sop_file}")
        
        return {
            "status": "success",
            "relevant_sops": list(relevant_sops.keys()),
            "sop_contents": sop_contents,
            "total_sops_loaded": len(sop_contents)
        }
    
    # Define tools for the DeepAgent (using sync wrappers + SOP retrieval)
    tools = [
        sync_database_query,
        sync_send_email, 
        sync_market_data,
        retrieve_sop_documents,
        validate_sop_compliance
    ]
    
    # Minimal agent instructions - let the agent discover its role from SOPs
    instructions = """
You are a business agent that operates by consuming Standard Operating Procedures (SOPs) to understand your role and responsibilities.

INITIALIZATION PROCESS:
1. Start by creating a to-do list using write_todos for the customer inquiry
2. Use retrieve_sop_documents to get relevant SOPs based on the inquiry type
3. Read the retrieved SOP content to understand:
   - Your role and responsibilities for this type of inquiry
   - Proper procedures and workflows to follow
   - Expected standards and protocols
   - Required steps and compliance requirements

BUSINESS TOOLS AVAILABLE:
- retrieve_sop_documents: Get relevant SOPs from filesystem based on inquiry description
- sync_database_query: Query customer and business data
- sync_market_data: Access market information  
- sync_send_email: Send professional communications
- validate_sop_compliance: Validate that execution followed loaded SOP procedures (use after completing work)

OPERATING PRINCIPLE:
Your knowledge of how to handle business scenarios comes entirely from retrieving and following the appropriate SOPs. Always retrieve relevant SOPs first, then follow their guidance for processing customer inquiries.

For each customer inquiry:
1. Create to-dos using write_todos
2. Retrieve relevant SOPs using retrieve_sop_documents  
3. Follow SOP guidance for data gathering and customer service
4. Provide professional responses based on established procedures
"""
    
    # Create the DeepAgent with higher recursion limit for complex workflows
    from langchain_core.runnables import RunnableConfig
    
    agent = create_deep_agent(
        tools=tools,
        instructions=instructions
    ).with_config(RunnableConfig(recursion_limit=100))
    
    return agent

async def main():
    """Example of how to use the Trader Agent."""
    agent = TraderAgent()
    
    # Example customer inquiry
    messages = [
        {
            "role": "user",
            "content": """
Customer ID: 1734605400
Trigger Type: order_inquiry
Context: {"order_id": "ORD-2024-5678", "product": "Gold Sovereigns"}

Customer Inquiry:
I placed an order last week for gold sovereigns. Can you give me an update on the status?

Please process this customer service request.
            """.strip()
        }
    ]
    
    result = agent.invoke({"messages": messages})
    
    print("Trader Agent Result:")
    if result.get('messages'):
        print(result['messages'][-1]['content'])


if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(level=logging.INFO)
    
    # Run example
    asyncio.run(main())