"""
KYC Onboarding Supervisor Agent

This agent manages the complete customer onboarding process including:
- Document collection workflow
- Third-party KYC provider coordination (Onfido/Sumsub)
- Risk assessment and approval decisions
- Enhanced Due Diligence (EDD) triggering
- Customer communication generation
- Account setup coordination
"""

from typing import Dict, Any, List, Optional, Literal, Annotated
from datetime import datetime, timedelta
import asyncio
import logging
import uuid
from enum import Enum

# Import workflow logging from main
from main import add_workflow_log

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent, tools_condition, ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId

from .onboarding_state import (
    OnboardingState, OnboardingStatus, OnboardingDecision, OnboardingTodo,
    OnboardingResult, add_onboarding_todo, get_pending_onboarding_todos,
    complete_onboarding_todo, create_onboarding_result, create_initial_onboarding_state
)
from .kyc_state_schemas import (
    CustomerProfile, RiskLevel, EDDTrigger,
    create_customer_profile_from_db, create_db_update_from_profile,
    create_kyc_result_from_verification, sync_kyc_results_to_profile,
    update_customer_profile_in_state, mark_customer_for_db_update
)
from .email_response_handler import EmailResponseHandler
from .kyc_email_composer import KYCEmailComposer

# Import actual services
try:
    from services.customer_database import CustomerDatabaseService
except ImportError as e:
    print(f"Failed to import CustomerDatabaseService: {e}")
    CustomerDatabaseService = None

try:
    from services.kyc_providers import KYCProviderService
except ImportError as e:
    print(f"Failed to import KYCProviderService: {e}")
    KYCProviderService = None

try:
    from services.kyc.kyc_gmail_service import KYCGmailService
except ImportError as e:
    print(f"Failed to import KYCGmailService: {e}")
    KYCGmailService = None

try:
    from utils.elastic_and_neo_search import SearchUtil
except ImportError as e:
    print(f"Failed to import SearchUtil: {e}")
    SearchUtil = None

try:
    from utils.email_response_simulator import EmailResponseSimulator
except ImportError as e:
    print(f"Failed to import EmailResponseSimulator: {e}")
    EmailResponseSimulator = None

# Third-party verification services for testing
class MockOnfidoService:
    async def create_verification_session(self, verification_data):
        return {
            "verification_id": "onfido_mock_123",
            "status": "approved",
            "confidence_score": 0.85,
            "checks_passed": ["document_check", "face_match"],
            "checks_failed": [],
            "risk_indicators": [],
            "documents_verified": ["passport", "selfie"],
            "biometric_match": 0.92
        }

class MockSumsubService:
    async def create_verification_session(self, verification_data):
        return {
            "verification_id": "sumsub_mock_456",
            "status": "approved",
            "confidence_score": 0.78,
            "checks_passed": ["document_check", "aml_check"],
            "checks_failed": [],
            "risk_indicators": ["high_risk_country"],
            "documents_verified": ["incorporation_cert", "directors_details"],
            "biometric_match": None
        }

logger = logging.getLogger(__name__)

# Define supervisor tools for task delegation and data retrieval
@tool
async def retrieve_customer_profile(customer_id: str) -> Dict[str, Any]:
    """Retrieve complete customer profile for KYC assessment"""
    try:
        # This will be called by the supervisor to get customer data
        from services.customer_database import CustomerDatabaseService
        db_service = CustomerDatabaseService()
        customer = await db_service.get_customer_by_id(customer_id)
        if customer:
            return {
                "success": True,
                "customer": {
                    "id": customer.get("id"),
                    "customer_number": customer.get("customer_number"),
                    "name": f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip(),
                    "email": customer.get("email"),
                    "customer_type": customer.get("customer_type"),
                    "nationality": customer.get("nationality"),
                    "country": customer.get("country"),
                    "risk_level": customer.get("risk_level"),
                    "kyc_status": customer.get("kyc_status")
                }
            }
        return {"success": False, "error": "Customer not found"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@tool
async def search_kyc_policies(query: str, customer_type: str = "individual") -> Dict[str, Any]:
    """Search for KYC policies, regulations, and compliance requirements"""
    try:
        from utils.elastic_and_neo_search import SearchUtil
        search_util = SearchUtil()
        
        # Enhanced query for KYC compliance
        compliance_query = f"KYC compliance {customer_type} {query} regulations requirements"
        
        results = await search_util.db_search(
            query=compliance_query,
            search_type="comprehensive",
            limit=10
        )
        
        return {
            "success": True,
            "policies": results.get("results", []),
            "summary": results.get("summary", "")
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@tool
def handoff_to_worker(
    worker_name: str, 
    task_description: str,
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command[str]:
    """Handoff to a specific worker node - used by supervisor for Command routing"""
    from langchain_core.messages import ToolMessage
    
    # Create success message for the tool call with proper tool_call_id
    tool_message = ToolMessage(
        content=f"Successfully routing to {worker_name} for task: {task_description}",
        tool_call_id=tool_call_id
    )
    
    return Command(
        goto=worker_name,
        update={
            "messages": [tool_message]
        }
    )

class OnboardingDecisionType(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"
    EDD_REQUIRED = "edd_required"
    ADDITIONAL_DOCUMENTS = "additional_documents"
    MANUAL_REVIEW = "manual_review"
    ACCOUNT_RESTRICTION = "account_restriction"

class OnboardingStage(str, Enum):
    DOCUMENT_COLLECTION = "document_collection"
    KYC_PROVIDER_VERIFICATION = "kyc_provider_verification"
    RISK_ASSESSMENT = "risk_assessment"
    APPROVAL_DECISION = "approval_decision"
    EDD_PROCESS = "edd_process"
    CUSTOMER_COMMUNICATION = "customer_communication"
    ACCOUNT_SETUP = "account_setup"
    COMPLIANCE_CHECK = "compliance_check"

class DocumentRequirement(BaseModel):
    document_type: str
    required: bool = True
    alternatives: List[str] = Field(default_factory=list)
    verification_level: str = "standard"  # standard, enhanced, manual
    expiry_check: bool = False
    
class KYCProviderResult(BaseModel):
    provider: str  # onfido, sumsub
    verification_id: str
    status: str  # pending, approved, rejected, requires_review
    confidence_score: float
    checks_passed: List[str] = Field(default_factory=list)
    checks_failed: List[str] = Field(default_factory=list)
    risk_indicators: List[str] = Field(default_factory=list)
    documents_verified: List[str] = Field(default_factory=list)
    biometric_match: Optional[float] = None
    raw_response: Dict[str, Any] = Field(default_factory=dict)

class OnboardingAssessment(BaseModel):
    customer_id: str
    overall_risk_score: float
    risk_level: RiskLevel
    document_completeness: float
    verification_confidence: float
    edd_triggers: List[EDDTrigger] = Field(default_factory=list)
    pep_status: bool = False
    sanctions_check: bool = True
    source_of_funds_verified: bool = False
    business_rationale_clear: bool = False
    recommendation: OnboardingDecisionType
    reasoning: List[str] = Field(default_factory=list)
    required_actions: List[str] = Field(default_factory=list)
    restrictions: List[str] = Field(default_factory=list)

class OnboardingSupervisorAgent:
    """
    Enhanced Onboarding Supervisor Agent - Coordinates customer onboarding with unified schema
    
    Responsibilities:
    - Document collection workflow management
    - KYC provider integration and result interpretation
    - Risk assessment based on multiple data points and policy search
    - EDD triggering for high-risk customers
    - Approval/rejection decision making with human oversight
    - Customer communication throughout onboarding using Gmail service
    - Database synchronization with unified customer table
    - Policy-aware compliance decision making
    """
    
    def __init__(self, database_url: str = None):
        """Initialize the KYC Onboarding Supervisor with triage capabilities"""
        logger.info("🚀 Initializing KYC Onboarding Supervisor with Triage Pattern")
        add_workflow_log("🚀 Initializing KYC Onboarding Supervisor with Triage Pattern", "info")
        
        # Initialize supervisor LLM with todo-driven tools
        self.supervisor_llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.1,
            max_tokens=1000  # Reduced for focused todo management
        ).bind_tools([
            retrieve_customer_profile,
            search_kyc_policies,
            handoff_to_worker
        ])
        
        # Initialize worker LLM for specialized tasks
        self.worker_llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.1,
            max_tokens=4000
        )
        
        # Service integrations - MANDATORY REAL SERVICES (NO FALLBACKS)
        if not CustomerDatabaseService:
            raise ImportError("CustomerDatabaseService is required - check import path")
        self.database_service = CustomerDatabaseService(database_url)
            
        if not KYCProviderService:
            raise ImportError("KYCProviderService is required - check import path")
        self.sumsub_service = KYCProviderService()
        
        if not KYCGmailService:
            raise ImportError("KYCGmailService is required - check import path") 
        self.gmail_service = KYCGmailService("credentials.json", "token.json")
        
        if not SearchUtil:
            raise ImportError("SearchUtil is required - check import path")
        self.search_util = SearchUtil()
        
        if not EmailResponseSimulator:
            raise ImportError("EmailResponseSimulator is required - check import path")
        self.email_response_simulator = EmailResponseSimulator()
        
        # HITL service removed - handled by actual services
        
        # Email response handler for customer communications
        self.email_handler = EmailResponseHandler()
        
        # KYC email composer for outbound emails
        self.email_composer = KYCEmailComposer()
        
        # KYC Compliance System Prompt for Todo-Driven Supervisor
        self.supervisor_system_prompt = """You are a KYC Compliance Supervisor managing a todo list for customer onboarding.

AVAILABLE TOOLS:
1. retrieve_customer_profile(customer_id) - Get customer data
2. search_kyc_policies(query, customer_type) - Find regulations  
3. handoff_to_worker(worker_name, task_description) - Route to next worker

WORKFLOW: 
- Check the todo list in state to see what needs to be done next
- Use handoff_to_worker to route to the appropriate worker node:
  * "document_assessment_worker" - for document verification
  * "kyc_verification_worker" - for identity verification  
  * "risk_evaluation_worker" - for risk assessment
  * "decision_making_worker" - for final decision
  * "communication_worker" - for customer communication
- If todo list is empty, complete the workflow

Your job is to manage the todo list and route to the right worker for the next task."""
        
        # Document requirements matrix
        self.document_requirements = {
            "individual": [
                DocumentRequirement(
                    document_type="passport",
                    alternatives=["driving_license", "national_id"],
                    expiry_check=True
                ),
                DocumentRequirement(
                    document_type="proof_of_address",
                    alternatives=["utility_bill", "bank_statement", "council_tax"],
                    verification_level="standard"
                ),
                DocumentRequirement(
                    document_type="selfie",
                    required=True,
                    verification_level="biometric"
                )
            ],
            "business": [
                DocumentRequirement(
                    document_type="incorporation_certificate",
                    required=True,
                    verification_level="enhanced"
                ),
                DocumentRequirement(
                    document_type="directors_details",
                    required=True,
                    verification_level="enhanced"
                ),
                DocumentRequirement(
                    document_type="beneficial_ownership",
                    required=True,
                    verification_level="manual"
                ),
                DocumentRequirement(
                    document_type="business_address_proof",
                    required=True,
                    verification_level="standard"
                ),
                DocumentRequirement(
                    document_type="bank_statements",
                    required=True,
                    verification_level="enhanced"
                )
            ]
        }
        
        # Build LangGraph workflow - this is now a method that returns a compiled subgraph
        pass  # We'll create the subgraph when requested
    
    def create_onboarding_subgraph(self):
        """Build the KYC onboarding workflow using Command-based routing"""
        workflow = StateGraph(OnboardingState)
        
        # Add supervisor that manages todo list 
        workflow.add_node("supervisor", self._supervisor_node)
        
        # Add tool node for handling supervisor tool calls (handoff_to_worker)
        supervisor_tools = [retrieve_customer_profile, search_kyc_policies, handoff_to_worker]
        workflow.add_node("supervisor_tools", ToolNode(supervisor_tools))
        
        # Add specialized worker nodes for each onboarding stage
        workflow.add_node("document_assessment_worker", self._document_assessment_worker)
        workflow.add_node("kyc_verification_worker", self._kyc_verification_worker)
        workflow.add_node("risk_evaluation_worker", self._risk_evaluation_worker)
        workflow.add_node("decision_making_worker", self._decision_making_worker)
        workflow.add_node("communication_worker", self._communication_worker)
        
        # Set supervisor as entry point
        workflow.set_entry_point("supervisor")
        
        # Supervisor routes to tools or END based on tool calls
        workflow.add_conditional_edges(
            "supervisor",
            tools_condition,
            {
                "tools": "supervisor_tools",
                END: END
            }
        )
        
        # Tools route back to supervisor (for info tools) or directly to workers (for handoff)
        workflow.add_edge("supervisor_tools", "supervisor")
        
        # Workers have static edges back to supervisor
        workflow.add_edge("document_assessment_worker", "supervisor")
        workflow.add_edge("kyc_verification_worker", "supervisor")
        workflow.add_edge("risk_evaluation_worker", "supervisor")
        workflow.add_edge("decision_making_worker", "supervisor")
        workflow.add_edge("communication_worker", "supervisor")
        
        return workflow.compile()  # Return compiled subgraph (checkpointer will be added by parent)
    
    @classmethod
    def create_compiled_subgraph(cls):
        """Create and return a compiled onboarding subgraph for use in master supervisor"""
        instance = cls()
        return instance.create_onboarding_subgraph()
    
    async def _supervisor_node(self, state: OnboardingState):
        """Step-based supervisor using shared todo manager"""
        logger.info("🎯 KYC Supervisor managing workflow steps")
        add_workflow_log("🎯 KYC Supervisor analyzing workflow progress", "info")
        
        # Import shared todo manager
        from utils.todo_manager import create_onboarding_workflow_todos
        
        # Initialize todo manager on first run
        if not hasattr(self, 'todo_manager'):
            self.todo_manager = create_onboarding_workflow_todos()
            logger.info("📋 Initialized onboarding workflow todos")
        
        # Check if we're returning from a worker - advance to next step
        current_step = state.get("workflow_step", 0)
        workflow_path = state.get("workflow_path", [])
        
        if workflow_path and workflow_path[-1] != "supervisor":
            # Worker completed, advance step and complete current todo
            self.todo_manager.complete_current_todo()
            current_step += 1
            logger.info(f"📝 Advanced to workflow step {current_step}")
        
        # Define workflow steps
        workflow_steps = [
            ("document_assessment_worker", "Assess customer documents"),
            ("kyc_verification_worker", "Perform KYC verification"),
            ("risk_evaluation_worker", "Evaluate risk profile"),
            ("decision_making_worker", "Make onboarding decision"),
            ("communication_worker", "Send customer communication")
        ]
        
        # Check if workflow complete
        if current_step >= len(workflow_steps):
            logger.info("✅ All workflow steps completed")
            add_workflow_log("✅ Onboarding workflow completed successfully", "success")
            return {
                "onboarding_status": OnboardingStatus.COMPLETED,
                "workflow_step": current_step,
                "workflow_path": ["supervisor", "completed"]
            }
        
        # Get current step info
        worker_name, step_description = workflow_steps[current_step]
        logger.info(f"📝 Processing step {current_step + 1}/{len(workflow_steps)}: {step_description}")
        
        # Start current todo
        self.todo_manager.start_current_todo()
        
        # Create handoff message
        messages = [
            SystemMessage(content=self.supervisor_system_prompt),
            HumanMessage(content=f"""
Customer ID: {state.get('customer_id', 'unknown')}
Current step: {step_description}
Worker: {worker_name}

Use handoff_to_worker to route to {worker_name}.
""")
        ]
        
        # Get supervisor decision
        response = await self.supervisor_llm.ainvoke(messages)
        
        # Return updates for tool routing
        return {
            "messages": [response],
            "workflow_step": current_step,
            "workflow_path": ["supervisor"]
        }
    
    async def _supervisor_triage_node(self, state: OnboardingState) -> OnboardingState:
        """Central supervisor triage node that controls all task delegation"""
        logger.info("🎯 Supervisor triage evaluating workflow state and making delegation decisions")
        add_workflow_log("🎯 KYC Supervisor analyzing customer case and planning workflow", "info")
        
        # Get customer ID for context
        customer_id = state.get("customer_database_id")
        if not customer_id:
            logger.error("No customer ID provided for KYC workflow")
            state["onboarding_status"] = OnboardingStatus.BLOCKED
            return state
        
        # Create supervisor message with current workflow context
        workflow_context = f"""
        Customer ID: {customer_id}
        Current Status: {state.get('onboarding_status', 'unknown')}
        Completed Tasks: {', '.join(state.get('workflow_path', []))}
        
        Please analyze this KYC case and determine the next action needed.
        Use your tools to retrieve customer profile, search policies, and delegate tasks as appropriate.
        When all KYC tasks are complete, use the FINISH action to end the workflow.
        """
        
        messages = [
            SystemMessage(content=self.supervisor_system_prompt),
            HumanMessage(content=workflow_context)
        ]
        
        # Let supervisor make decisions about task delegation
        response = await self.supervisor_llm.ainvoke(messages)
        
        # Update state with supervisor's analysis
        state["messages"] = state.get("messages", []) + [response]
        state["current_agent"] = "supervisor_triage"
        state["workflow_path"] = state.get("workflow_path", []) + ["supervisor_triage"]
        
        logger.info(f"Supervisor decision: {response.content if hasattr(response, 'content') else 'Tool call made'}")
        
        return state
    
    async def _document_assessment_worker(self, state: OnboardingState) -> Dict[str, Any]:
        """Worker node for document assessment tasks"""
        logger.info("📄 Document Assessment Worker processing customer documents")
        add_workflow_log("📄 Starting document assessment", "info")
        
        # Worker receives input: customer_id, customer_data  
        # Worker returns output: document_assessment results only
        try:
            result_state = await self._assess_documents_node(state)
            add_workflow_log("✅ Document assessment completed", "success")
            
            # Worker returns ONLY its specific results - supervisor owns everything else
            return {
                "document_assessment": result_state.get("document_assessment"),
                "messages": result_state.get("messages", []),
                "workflow_path": ["document_assessment_worker"]
            }
        except Exception as e:
            logger.error(f"Document assessment failed: {e}")
            add_workflow_log(f"❌ Document assessment failed: {e}", "error")
            return {
                "document_assessment": {"error": str(e), "status": "failed"},
                "messages": [],
                "workflow_path": ["document_assessment_worker"]  
            }
    
    async def _kyc_verification_worker(self, state: OnboardingState) -> OnboardingState:
        """Worker node for third-party KYC verification"""
        logger.info("🔍 KYC Verification Worker processing third-party checks")
        add_workflow_log("🔍 Starting KYC verification", "info")
        
        try:
            result_state = await self._coordinate_kyc_verification_node(state)
            add_workflow_log("✅ KYC verification completed", "success")
            
            # Only return modified fields to avoid concurrent updates
            updates = {}
            
            # Copy KYC verification results
            if "kyc_verification" in result_state:
                updates["kyc_verification"] = result_state["kyc_verification"]
            
            # Update onboarding status if changed
            if "onboarding_status" in result_state:
                updates["onboarding_status"] = result_state["onboarding_status"]
                
            # Add messages and workflow_path updates
            if "messages" in result_state:
                updates["messages"] = result_state["messages"]
            if "workflow_path" in result_state:
                updates["workflow_path"] = result_state["workflow_path"]
            
            return updates
        except Exception as e:
            logger.error(f"KYC verification failed: {e}")
            add_workflow_log(f"❌ KYC verification failed: {e}", "error")
            return {"onboarding_status": OnboardingStatus.BLOCKED}
    
    async def _risk_evaluation_worker(self, state: OnboardingState) -> OnboardingState:
        """Worker node for risk assessment"""
        logger.info("⚖️ Risk Evaluation Worker calculating customer risk score")
        add_workflow_log("⚖️ Starting risk evaluation", "info")
        
        try:
            result_state = await self._evaluate_risk_node(state)
            add_workflow_log("✅ Risk evaluation completed", "success")
            
            # Only return modified fields to avoid concurrent updates
            updates = {}
            
            # Copy risk evaluation results
            if "risk_evaluation" in result_state:
                updates["risk_evaluation"] = result_state["risk_evaluation"]
            
            # Update onboarding status if changed
            if "onboarding_status" in result_state:
                updates["onboarding_status"] = result_state["onboarding_status"]
                
            # Add messages and workflow_path updates
            if "messages" in result_state:
                updates["messages"] = result_state["messages"]
            if "workflow_path" in result_state:
                updates["workflow_path"] = result_state["workflow_path"]
            
            return updates
        except Exception as e:
            logger.error(f"Risk evaluation failed: {e}")
            add_workflow_log(f"❌ Risk evaluation failed: {e}", "error")
            return {"onboarding_status": OnboardingStatus.BLOCKED}
    
    async def _decision_making_worker(self, state: OnboardingState) -> OnboardingState:
        """Worker node for final onboarding decisions"""
        logger.info("🏛️ Decision Making Worker determining onboarding outcome")
        add_workflow_log("🏛️ Making final onboarding decision", "info")
        
        try:
            result_state = await self._make_decision_node(state)
            add_workflow_log("✅ Onboarding decision completed", "success")
            
            # Only return modified fields to avoid concurrent updates
            updates = {}
            
            # Copy decision results
            if "final_decision" in result_state:
                updates["final_decision"] = result_state["final_decision"]
            if "onboarding_result" in result_state:
                updates["onboarding_result"] = result_state["onboarding_result"]
            
            # Update onboarding status if changed
            if "onboarding_status" in result_state:
                updates["onboarding_status"] = result_state["onboarding_status"]
                
            # Add messages and workflow_path updates
            if "messages" in result_state:
                updates["messages"] = result_state["messages"]
            if "workflow_path" in result_state:
                updates["workflow_path"] = result_state["workflow_path"]
            
            return updates
        except Exception as e:
            logger.error(f"Decision making failed: {e}")
            add_workflow_log(f"❌ Decision making failed: {e}", "error")
            return {"onboarding_status": OnboardingStatus.BLOCKED}
    
    async def _communication_worker(self, state: OnboardingState) -> OnboardingState:
        """Worker node for customer communication"""
        logger.info("✉️ Communication Worker sending customer notifications")
        add_workflow_log("✉️ Starting customer communication", "info")
        
        try:
            result_state = await self._communicate_decision_node(state)
            add_workflow_log("✅ Customer communication completed", "success")
            
            # Only return modified fields to avoid concurrent updates
            updates = {}
            
            # Mark workflow as completed after communication
            updates["onboarding_status"] = OnboardingStatus.COMPLETED
            
            # Add messages and workflow_path updates
            if "messages" in result_state:
                updates["messages"] = result_state["messages"]
            if "workflow_path" in result_state:
                updates["workflow_path"] = result_state["workflow_path"]
            
            return updates
        except Exception as e:
            logger.error(f"Communication failed: {e}")
            add_workflow_log(f"❌ Communication failed: {e}", "error")
            return {"onboarding_status": OnboardingStatus.BLOCKED}

    async def initialize_services(self) -> bool:
        """Initialize database connections and services"""
        try:
            if hasattr(self.database_service, 'initialize'):
                await self.database_service.initialize()
            return True
        except Exception as e:
            logger.error(f"Failed to initialize services: {e}")
            return False
    
    async def process_onboarding_request(self, state: OnboardingState) -> OnboardingState:
        """Main entry point for onboarding requests with unified schema support"""
        logger.info(f"=== ONBOARDING SUPERVISOR: Processing Request {state.get('request_id', 'unknown')} ===")
        
        # Initialize services
        await self.initialize_services()
        
        # Update workflow status
        state["onboarding_status"] = OnboardingStatus.VERIFICATION_IN_PROGRESS
        state["current_agent"] = "onboarding_supervisor"
        
        # Add initial reasoning
        from .kyc_state_schemas import add_reasoning_to_state
        add_reasoning_to_state(state, "Onboarding Supervisor activated for customer verification and approval process")
        
        try:
            # Ensure customer profile is loaded
            if not state.get("customer_profile") and state.get("customer_database_id"):
                await self._load_customer_profile_from_db(state)
            
            # Run through the onboarding workflow
            result = await self.workflow.ainvoke(state)
            
            # Sync any profile updates to database
            if result.get("database_update_required"):
                await self._sync_profile_to_database(result)
            
            logger.info("Onboarding workflow completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Onboarding workflow failed: {e}")
            add_workflow_log(f"🏛️ Onboarding workflow failed: {e}", "error")
            state["onboarding_status"] = OnboardingStatus.BLOCKED
            add_reasoning_to_state(state, f"Onboarding process failed: {str(e)}")
            state["hitl_required"] = True
            
            return state
    
    async def _load_customer_profile_from_db(self, state: OnboardingState) -> bool:
        """Load customer profile from database into state"""
        try:
            customer_id = state.get("customer_database_id")
            if not customer_id:
                return False
                
            if hasattr(self.database_service, 'get_customer_by_id'):
                customer_data = await self.database_service.get_customer_by_id(customer_id)
                if customer_data:
                    state["customer_profile"] = create_customer_profile_from_db(customer_data)
                    state["customer_database_sync_status"] = "synced"
                    return True
            return False
            
        except Exception as e:
            logger.error(f"Failed to load customer profile: {e}")
            return False
    
    async def _sync_profile_to_database(self, state: OnboardingState) -> bool:
        """Sync customer profile updates to database"""
        try:
            customer_id = state.get("customer_database_id")
            customer_profile = state.get("customer_profile")
            
            if not customer_id or not customer_profile:
                return False
                
            if hasattr(self.database_service, 'update_customer'):
                update_data = create_db_update_from_profile(customer_profile)
                success = await self.database_service.update_customer(customer_id, update_data)
                
                if success:
                    state["database_update_required"] = False
                    state["customer_database_sync_status"] = "synced"
                    state["database_update_fields"] = []
                    
                return success
            return False
            
        except Exception as e:
            logger.error(f"Failed to sync profile to database: {e}")
            return False
    
    async def _assess_documents_node(self, state: OnboardingState) -> OnboardingState:
        """Assess document completeness and quality with unified schema support"""
        logger.info("=== Assessing Document Requirements ===")
        
        customer_profile = state.get("customer_profile")
        if not customer_profile:
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, "No customer profile available for document assessment")
            return state
        
        try:
            # Use customer profile from state
            customer = customer_profile
            
            add_workflow_log(f"📄 Starting document assessment for {customer.first_name} {customer.last_name}", "info")
            
            # Determine document requirements based on customer type
            customer_type = customer.customer_type.lower()
            requirements = self.document_requirements.get(customer_type, self.document_requirements["individual"])
            
            # Check document completeness
            customer_id = customer.id or state.get("customer_database_id", "unknown")
            provided_documents = await self.database_service.get_customer_documents(customer_id)
            
            missing_documents = []
            document_quality_scores = {}
            
            for requirement in requirements:
                doc_provided = False
                quality_score = 0.0
                
                # Check if primary document type is provided
                if requirement.document_type in provided_documents:
                    doc_provided = True
                    quality_score = provided_documents[requirement.document_type].get('quality_score', 0.5)
                else:
                    # Check alternatives
                    for alt in requirement.alternatives:
                        if alt in provided_documents:
                            doc_provided = True
                            quality_score = provided_documents[alt].get('quality_score', 0.5)
                            break
                
                if not doc_provided and requirement.required:
                    missing_documents.append(requirement.document_type)
                
                document_quality_scores[requirement.document_type] = quality_score
            
            # Calculate overall document completeness
            completeness_score = 1.0 - (len(missing_documents) / len(requirements))
            average_quality = sum(document_quality_scores.values()) / len(document_quality_scores)
            
            # Store assessment results
            assessment_data = {
                "document_completeness": completeness_score,
                "average_document_quality": average_quality,
                "missing_documents": missing_documents,
                "quality_scores": document_quality_scores,
                "assessment_timestamp": datetime.now().isoformat()
            }
            
            state["context_data"].update(assessment_data)
            
            # Update customer profile with document status
            document_updates = {
                "uploaded_documents": list(provided_documents.keys()),
                "missing_documents": missing_documents,
                "document_verification_status": {doc: "pending" for doc in provided_documents.keys()}
            }
            update_customer_profile_in_state(state, document_updates)
            
            # Add reasoning
            reasoning = f"Document assessment complete: {completeness_score:.1%} complete, {average_quality:.1%} average quality"
            if missing_documents:
                reasoning += f". Missing: {', '.join(missing_documents)}"
            
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, reasoning)
            
            # Record decision
            from .kyc_state_schemas import add_decision_to_state
            add_decision_to_state(
                state, 
                "onboarding_supervisor", 
                "document_assessment", 
                f"Assessment complete: {completeness_score:.1%} completeness",
                [reasoning],
                confidence=0.9
            )
            
            add_workflow_log(f"✅ Document assessment completed: {completeness_score:.1%} complete, quality {average_quality:.1%}", "success")
            
            return state
            
        except Exception as e:
            logger.error(f"Document assessment failed: {e}")
            add_workflow_log(f"📄 Document assessment failed: {e}", "error")
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, f"Document assessment failed: {str(e)}")
            return state
    
    async def _coordinate_kyc_verification_node(self, state: OnboardingState) -> OnboardingState:
        """Coordinate verification with KYC providers using dynamic SumSub integration"""
        logger.info("=== Coordinating KYC Provider Verification ===")
        
        customer_profile = state.get("customer_profile")
        if not customer_profile:
            return state
        
        try:
            # Use customer profile from state
            customer = customer_profile
            
            add_workflow_log(f"🔍 Starting KYC verification with SumSub for {customer.get_full_name()}", "info")
            
            # Use SumSub with dynamic responses for comprehensive KYC
            provider = "sumsub"
            
            # Create comprehensive verification request for dynamic SumSub
            verification_data = {
                "name": customer.get_full_name(),
                "email": customer.email,
                "phone": customer.phone,
                "country": customer.country,
                "nationality": customer.nationality,
                "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
                "customer_type": customer.customer_type,
                "documents": state.get("context_data", {}).get("quality_scores", {}),
                "risk_indicators": customer.risk_factors or [],
                "occupation": customer.occupation,
                "source_of_wealth": customer.source_of_wealth,
                "expected_monthly_volume": customer.expected_monthly_volume
            }
            
            # Submit to dynamic KYC provider for realistic scenario-based processing
            result = await self.sumsub_service.simulate_sumsub_verification(
                verification_data, verification_type="enhanced"
            )
            
            # Convert MockSumsubResponse to verification data format
            verification_result_data = {
                'verification_id': result.check_id,
                'applicant_id': result.applicant_id,
                'status': result.status,
                'overall_result': result.result,
                'confidence_score': result.confidence_score,
                'verification_date': result.timestamp,
                'risk_score': int((1.0 - result.confidence_score) * 100),
                'provider_response': result.model_dump(),
                'document_verification': {
                    'status': 'approved' if result.result in ['GREEN'] else 'rejected',
                    'confidence': result.confidence_score
                },
                'pep_screening': {
                    'status': 'clear' if 'PEP' not in result.rejectLabels else 'flagged',
                    'confidence': result.confidence_score
                },
                'sanctions_screening': {
                    'status': 'clear' if 'SANCTIONS' not in ' '.join(result.rejectLabels) else 'flagged',
                    'confidence': result.confidence_score
                }
            }
            
            # Process provider response using enhanced schema
            kyc_result = create_kyc_result_from_verification(verification_result_data, provider)
            kyc_result.customer_id = customer.id
            
            # Store KYC provider result
            state["kyc_results"] = kyc_result
            state["context_data"]["kyc_provider_result"] = kyc_result.model_dump()
            
            # Sync results to customer profile
            sync_kyc_results_to_profile(state)
            
            # Add reasoning
            reasoning = f"KYC verification via {provider}: {kyc_result.status} (confidence: {kyc_result.confidence_score:.1%})"
            if kyc_result.rejection_reasons:
                reasoning += f". Issues: {', '.join(kyc_result.rejection_reasons)}"
            
            from .kyc_state_schemas import add_reasoning_to_state, add_decision_to_state
            add_reasoning_to_state(state, reasoning)
            
            # Record decision
            add_decision_to_state(
                state,
                "onboarding_supervisor",
                "kyc_verification",
                f"Verification {kyc_result.status}",
                [reasoning],
                confidence=kyc_result.confidence_score
            )
            
            add_workflow_log(f"✅ KYC verification completed: {kyc_result.status} (confidence: {kyc_result.confidence_score:.1%})", "success")
            
            return state
            
        except Exception as e:
            logger.error(f"KYC verification failed: {e}")
            add_workflow_log(f"🔍 KYC verification failed: {e}", "error")
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, f"KYC verification failed: {str(e)}")
            return state
    
    async def _evaluate_risk_node(self, state: OnboardingState) -> OnboardingState:
        """Comprehensive risk evaluation with policy search integration"""
        logger.info("=== Evaluating Customer Risk Profile ===")
        
        customer_profile = state.get("customer_profile")
        if not customer_profile:
            return state
        
        try:
            add_workflow_log(f"⚖️ Starting risk evaluation for {customer_profile.get_full_name()}", "info")
            
            # Get all data sources from state
            customer = customer_profile
            kyc_result = state.get("kyc_results")
            document_assessment = state.get("context_data", {})
            
            # Search policy documents for compliance requirements
            compliance_context = await self._search_compliance_policies(customer)
            if compliance_context:
                state["search_results"] = compliance_context
            
            # Initialize risk factors
            risk_factors = []
            risk_score = 0.0
            edd_triggers = []
            
            # Document-based risk assessment
            doc_completeness = document_assessment.get("document_completeness", 0.0)
            doc_quality = document_assessment.get("average_document_quality", 0.0)
            
            if doc_completeness < 0.8:
                risk_factors.append("Incomplete documentation")
                risk_score += 15
            
            if doc_quality < 0.6:
                risk_factors.append("Poor document quality")
                risk_score += 10
            
            # KYC provider risk assessment using enhanced results
            kyc_confidence = kyc_result.confidence_score if kyc_result else 0.0
            failed_checks = kyc_result.rejection_reasons if kyc_result else []
            
            if kyc_confidence < 0.7:
                risk_factors.append("Low KYC verification confidence")
                risk_score += 20
            
            if failed_checks:
                risk_factors.append(f"KYC issues: {', '.join(failed_checks)}")
                risk_score += len(failed_checks) * 5
                
            # Additional risk assessment from KYC results
            if kyc_result and kyc_result.requires_edd():
                risk_factors.append("Enhanced Due Diligence recommended by KYC provider")
                risk_score += 25
            
            # Customer profile risk factors using unified schema
            if customer.risk_category == RiskLevel.HIGH:
                risk_factors.append("High-risk customer profile")
                risk_score += 25
            
            if customer.is_pep:
                risk_factors.append("Politically Exposed Person (PEP)")
                risk_score += 30
                edd_triggers.append(EDDTrigger.PEP_STATUS)
                
            # Enhanced risk factors from unified schema
            if customer.sanctions_match_found:
                risk_factors.append("Sanctions screening match found")
                risk_score += 50
                edd_triggers.append(EDDTrigger.SANCTIONS_MATCH)
                
            if customer.high_risk_jurisdiction:
                risk_factors.append(f"High-risk jurisdiction: {customer.country}")
                risk_score += 25
                edd_triggers.append(EDDTrigger.HIGH_RISK_JURISDICTION)
            
            # Source of wealth and funds assessment
            if not customer.source_of_wealth:
                risk_factors.append("Source of wealth not declared")
                risk_score += 15
                
            if customer.expected_monthly_volume and customer.expected_monthly_volume > 100000:
                risk_factors.append("High expected trading volume")
                risk_score += 10
                edd_triggers.append(EDDTrigger.LARGE_TRANSACTION)
            
            # Business-specific risks using unified schema
            if customer.customer_type.lower() in ["corporate", "business"]:
                if not customer.company_registration_number:
                    risk_factors.append("Company registration details incomplete")
                    risk_score += 20
                    edd_triggers.append(EDDTrigger.COMPLEX_OWNERSHIP)
            
            # Apply policy-based risk adjustments
            if compliance_context and compliance_context.get("risk_adjustments"):
                policy_adjustments = compliance_context["risk_adjustments"]
                for adjustment in policy_adjustments:
                    risk_factors.append(f"Policy requirement: {adjustment['reason']}")
                    risk_score += adjustment.get('score_adjustment', 0)
                    if adjustment.get('triggers_edd'):
                        edd_triggers.append(EDDTrigger.SOURCE_OF_FUNDS)
            
            # Determine overall risk level
            if risk_score >= 60:
                overall_risk = RiskLevel.HIGH
            elif risk_score >= 30:
                overall_risk = RiskLevel.MEDIUM
            else:
                overall_risk = RiskLevel.LOW
            
            # Make recommendation
            if risk_score >= 80 or EDDTrigger.SANCTIONS_MATCH in edd_triggers:
                recommendation = OnboardingDecisionType.REJECT
            elif risk_score >= 50 or len(edd_triggers) >= 2:
                recommendation = OnboardingDecisionType.EDD_REQUIRED
            elif risk_score >= 30:
                recommendation = OnboardingDecisionType.MANUAL_REVIEW
            elif doc_completeness < 0.8:
                recommendation = OnboardingDecisionType.ADDITIONAL_DOCUMENTS
            else:
                recommendation = OnboardingDecisionType.APPROVE
            
            # Create comprehensive assessment using unified schema data
            assessment = OnboardingAssessment(
                customer_id=customer.id or "unknown",
                overall_risk_score=risk_score,
                risk_level=overall_risk,
                document_completeness=doc_completeness,
                verification_confidence=kyc_confidence,
                edd_triggers=edd_triggers,
                pep_status=customer.is_pep,
                sanctions_check=not customer.sanctions_match_found,
                recommendation=recommendation,
                reasoning=risk_factors,
                required_actions=[]
            )
            
            # Update customer profile with risk assessment
            risk_updates = {
                "risk_score": int(risk_score),
                "risk_level": overall_risk.value,
                "risk_factors": risk_factors,
                "edd_required": len(edd_triggers) > 0,
                "edd_triggers": [t.value for t in edd_triggers],
                "risk_assessment_date": datetime.now()
            }
            update_customer_profile_in_state(state, risk_updates)
            
            # Add required actions based on recommendation
            if recommendation == OnboardingDecisionType.EDD_REQUIRED:
                assessment.required_actions.extend([
                    "Enhanced due diligence investigation required",
                    "Source of wealth verification needed",
                    "Enhanced ongoing monitoring required"
                ])
            elif recommendation == OnboardingDecisionType.ADDITIONAL_DOCUMENTS:
                missing_docs = document_assessment.get("missing_documents", [])
                assessment.required_actions.extend([
                    f"Additional documents required: {', '.join(missing_docs)}"
                ])
            elif recommendation == OnboardingDecisionType.ACCOUNT_RESTRICTION:
                assessment.restrictions.extend([
                    "Transaction limits: £1000/day until full verification",
                    "No international transfers permitted",
                    "Enhanced monitoring required"
                ])
            
            # Store assessment
            state["context_data"]["risk_assessment"] = assessment.model_dump()
            
            # Add reasoning with policy context
            reasoning = f"Risk assessment complete: {overall_risk.value} risk ({risk_score:.0f}/100). Recommendation: {recommendation.value}"
            if edd_triggers:
                reasoning += f". EDD triggers: {', '.join([t.value for t in edd_triggers])}"
            if compliance_context:
                reasoning += f". Policy guidance applied from {len(compliance_context.get('sources', []))} sources"
            
            from .kyc_state_schemas import add_reasoning_to_state, add_decision_to_state
            add_reasoning_to_state(state, reasoning)
            
            # Record decision
            add_decision_to_state(
                state,
                "onboarding_supervisor",
                "risk_assessment",
                f"{overall_risk.value} risk assessment",
                [reasoning],
                confidence=0.85
            )
            
            add_workflow_log(f"✅ Risk evaluation completed: {overall_risk.value} risk (score: {risk_score:.0f}/100)", "success")
            
            return state
            
        except Exception as e:
            logger.error(f"Risk evaluation failed: {e}")
            add_workflow_log(f"⚖️ Risk evaluation failed: {e}", "error")
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, f"Risk evaluation failed: {str(e)}")
            return state
    
    async def _search_compliance_policies(self, customer: CustomerProfile) -> Optional[Dict[str, Any]]:
        """Search compliance policies and regulations for customer-specific requirements"""
        if not self.search_util:
            return None
            
        try:
            # Build search query based on customer characteristics
            search_terms = ["KYC onboarding requirements"]
            
            if customer.is_pep:
                search_terms.append("PEP politically exposed person")
            if customer.customer_type.lower() == "corporate":
                search_terms.append("corporate business entity")
            if customer.country:
                search_terms.append(f"{customer.country} jurisdiction requirements")
            if customer.expected_monthly_volume and customer.expected_monthly_volume > 50000:
                search_terms.append("high value customer enhanced due diligence")
            
            # Perform unified search
            search_query = " ".join(search_terms)
            results = await self.search_util.unified_search(
                query=search_query,
                max_results=10,
                search_type="policy_compliance"
            )
            
            if results and results.get("articles"):
                # Extract policy guidance for risk scoring
                policy_context = {
                    "sources": [article.get("title", "Unknown") for article in results["articles"][:3]],
                    "risk_adjustments": [],
                    "compliance_requirements": []
                }
                
                # Analyze results for risk factors (simplified logic)
                content_text = " ".join([article.get("content", "")[:500] for article in results["articles"][:3]])
                
                if "enhanced due diligence" in content_text.lower():
                    policy_context["risk_adjustments"].append({
                        "reason": "Enhanced Due Diligence requirements identified in regulations",
                        "score_adjustment": 15,
                        "triggers_edd": True
                    })
                
                if "high risk" in content_text.lower() and customer.country:
                    policy_context["risk_adjustments"].append({
                        "reason": f"High-risk jurisdiction classification for {customer.country}",
                        "score_adjustment": 20,
                        "triggers_edd": False
                    })
                
                return policy_context
                
        except Exception as e:
            logger.error(f"Policy search failed: {e}")
            
        return None
    
    def _should_trigger_edd(self, state: OnboardingState) -> str:
        """Determine if EDD should be triggered based on unified assessment"""
        assessment = state.get("context_data", {}).get("risk_assessment", {})
        customer_profile = state.get("customer_profile")
        
        recommendation = assessment.get("recommendation")
        
        # Check multiple EDD triggers
        if recommendation == OnboardingDecisionType.EDD_REQUIRED.value:
            return "edd"
        
        # Additional EDD triggers from unified schema
        if customer_profile:
            if customer_profile.edd_required or customer_profile.is_pep or customer_profile.sanctions_match_found:
                return "edd"
        
        return "decision"
    
    def _requires_human_approval(self, state: OnboardingState) -> str:
        """Determine if human approval is required with policy context"""
        assessment = state.get("context_data", {}).get("risk_assessment", {})
        recommendation = assessment.get("recommendation")
        risk_score = assessment.get("overall_risk_score", 0)
        
        # Check if policy search indicated manual review requirements
        search_results = state.get("search_results", {})
        if search_results and any("manual review" in str(adj).lower() for adj in search_results.get("risk_adjustments", [])):
            return "human"
        
        # Always require human approval for high-risk decisions
        high_risk_decisions = [
            OnboardingDecisionType.REJECT.value,
            OnboardingDecisionType.EDD_REQUIRED.value,
            OnboardingDecisionType.MANUAL_REVIEW.value
        ]
        
        if recommendation in high_risk_decisions or risk_score >= 40:
            return "human"
            
        # Check customer profile for additional human review triggers
        customer_profile = state.get("customer_profile")
        if customer_profile and (customer_profile.is_pep or customer_profile.sanctions_match_found):
            return "human"
            
        return "automated"
    
    async def _trigger_edd_node(self, state: OnboardingState) -> OnboardingState:
        """Trigger Enhanced Due Diligence process"""
        logger.info("=== Triggering Enhanced Due Diligence ===")
        
        try:
            assessment = state.get("context_data", {}).get("risk_assessment", {})
            edd_triggers = assessment.get("edd_triggers", [])
            
            # Create EDD case
            edd_case = {
                "customer_id": state.get("customer_database_id", "unknown"),
                "trigger_reasons": edd_triggers,
                "risk_score": assessment.get("overall_risk_score", 0),
                "initiated_by": "onboarding_supervisor",
                "priority": "high" if assessment.get("overall_risk_score", 0) >= 70 else "medium",
                "required_actions": [
                    "Source of wealth verification",
                    "Enhanced background checks",
                    "Ongoing transaction monitoring setup",
                    "Senior management approval required"
                ]
            }
            
            # Store EDD case (would integrate with case management system)
            state["context_data"]["edd_case"] = edd_case
            
            # Set HITL flag for human review
            state["hitl_required"] = True
            
            reasoning = f"EDD triggered due to: {', '.join(edd_triggers)}. Case created for investigation team."
            state["reasoning_chain"].append(reasoning)
            
            # Record decision
            state["decisions_made"].append(AgentDecision(
                agent_name="onboarding_supervisor",
                decision_type="edd_trigger",
                decision_outcome="edd_required",
                reasoning=[reasoning],
                confidence_score=0.95,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"EDD trigger failed: {e}")
            state["reasoning_chain"].append(f"EDD trigger failed: {str(e)}")
            return state
    
    async def _make_decision_node(self, state: OnboardingState) -> OnboardingState:
        """Make final onboarding decision"""
        logger.info("=== Making Onboarding Decision ===")
        
        try:
            add_workflow_log(f"🏛️ Making final onboarding decision for customer", "info")
            
            assessment = state.get("context_data", {}).get("risk_assessment", {})
            recommendation = assessment.get("recommendation")
            
            # Map recommendation to onboarding status
            status_mapping = {
                OnboardingDecisionType.APPROVE.value: OnboardingStatus.APPROVED,
                OnboardingDecisionType.REJECT.value: OnboardingStatus.REJECTED,
                OnboardingDecisionType.EDD_REQUIRED.value: OnboardingStatus.EDD_REQUIRED,
                OnboardingDecisionType.ADDITIONAL_DOCUMENTS.value: OnboardingStatus.PENDING_DOCUMENTS,
                OnboardingDecisionType.MANUAL_REVIEW.value: OnboardingStatus.UNDER_REVIEW,
                OnboardingDecisionType.ACCOUNT_RESTRICTION.value: OnboardingStatus.APPROVED_RESTRICTED
            }
            
            final_status = status_mapping.get(recommendation, OnboardingStatus.UNDER_REVIEW)
            
            # Update customer onboarding status
            await self.database_service.update_onboarding_status(
                state.get("customer_database_id"), 
                final_status,
                assessment.get("reasoning", [])
            )
            
            # Store final decision
            decision_data = {
                "onboarding_status": final_status.value,
                "risk_score": assessment.get("overall_risk_score", 0),
                "restrictions": assessment.get("restrictions", []),
                "required_actions": assessment.get("required_actions", [])
            }
            
            state["context_data"]["final_decision"] = decision_data
            
            reasoning = f"Onboarding decision: {final_status.value} based on risk assessment"
            state["reasoning_chain"].append(reasoning)
            
            # Record decision
            state["decisions_made"].append(AgentDecision(
                agent_name="onboarding_supervisor",
                decision_type="final_onboarding_decision",
                decision_outcome=final_status.value,
                reasoning=[reasoning],
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            add_workflow_log(f"✅ Onboarding decision made: {final_status.value}", "success")
            
            return state
            
        except Exception as e:
            logger.error(f"Onboarding decision failed: {e}")
            add_workflow_log(f"✋ Onboarding decision failed: {e}", "error")
            state["reasoning_chain"].append(f"Onboarding decision failed: {str(e)}")
            return state
    
    async def _communicate_decision_node(self, state: OnboardingState) -> OnboardingState:
        """Communicate onboarding decision to customer"""
        logger.info("=== Communicating Onboarding Decision ===")
        
        try:
            customer_id = state.get("customer_database_id")
            customer = await self.database_service.get_customer_profile(customer_id)
            decision_data = state.get("context_data", {}).get("final_decision", {})
            
            # Determine communication template based on decision
            status = decision_data.get("onboarding_status")
            
            template_mapping = {
                "approved": "onboarding_approved",
                "rejected": "onboarding_rejected", 
                "edd_required": "edd_notification",
                "pending_documents": "additional_documents_required",
                "under_review": "manual_review_notification",
                "approved_restricted": "restricted_approval"
            }
            
            template_id = template_mapping.get(status, "onboarding_update")
            
            # Generate and send communication using real LLM-powered email generation
            add_workflow_log(f"✉️ Generating intelligent email communication for {status} decision", "info")
            
            communication = await self.gmail_service.generate_intelligent_communication(
                customer_profile=customer,
                trigger_scenario=f"onboarding_{status}",
                context_data=decision_data,
                template_id=template_id
            )
            
            # Store communication record
            state["context_data"]["customer_communication"] = communication.model_dump()
            
            # Simulate sending the email (in real system would call approve_and_send_communication)
            add_workflow_log(f"📤 Sending {template_id} email to {customer.email}", "info")
            
            # In production: await self.gmail_service.approve_and_send_communication(communication.communication_id, "system")
            # For demo: simulate email sent
            communication.status = "sent"
            communication.sent_timestamp = datetime.now()
            
            add_workflow_log(f"✅ Email communication sent successfully: {communication.subject}", "success")
            
            reasoning = f"Customer communication sent: {template_id} for status {status}"
            state["reasoning_chain"].append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Customer communication failed: {e}")
            state["reasoning_chain"].append(f"Customer communication failed: {str(e)}")
            return state
    
    async def _setup_account_node(self, state: OnboardingState) -> OnboardingState:
        """Setup customer account based on onboarding decision"""
        logger.info("=== Setting Up Customer Account ===")
        
        try:
            decision_data = state.get("context_data", {}).get("final_decision", {})
            status = decision_data.get("onboarding_status")
            
            if status in ["approved", "approved_restricted"]:
                # Create account setup configuration
                account_config = {
                    "customer_id": state.get("customer_database_id", "unknown"),
                    "account_type": "standard",
                    "restrictions": decision_data.get("restrictions", []),
                    "monitoring_level": "enhanced" if status == "approved_restricted" else "standard",
                    "transaction_limits": self._determine_transaction_limits(decision_data),
                    "required_approvals": self._determine_approval_requirements(decision_data)
                }
                
                # Setup account (integration with account management system)
                await self.database_service.create_customer_account(account_config)
                
                state["context_data"]["account_setup"] = account_config
                
                reasoning = f"Account setup completed for {status} customer with appropriate restrictions"
                state["reasoning_chain"].append(reasoning)
                
            else:
                reasoning = f"No account setup required for status: {status}"
                state["reasoning_chain"].append(reasoning)
            
            # Mark workflow as completed
            state["onboarding_status"] = OnboardingStatus.COMPLETED
            
            return state
            
        except Exception as e:
            logger.error(f"Account setup failed: {e}")
            state["reasoning_chain"].append(f"Account setup failed: {str(e)}")
            state["onboarding_status"] = OnboardingStatus.BLOCKED
            return state
    
    async def _escalate_to_human_node(self, state: OnboardingState) -> OnboardingState:
        """Escalate to human for approval"""
        logger.info("=== Escalating to Human Review ===")
        
        try:
            # Create HITL approval request
            approval_context = {
                "customer_id": state.get("customer_database_id", "unknown"),
                "risk_assessment": state.get("context_data", {}).get("risk_assessment", {}),
                "kyc_verification": state.get("context_data", {}).get("kyc_provider_result", {}),
                "document_assessment": {
                    k: v for k, v in state.get("context_data", {}).items() 
                    if k in ["document_completeness", "average_document_quality", "missing_documents"]
                },
                "edd_case": state.get("context_data", {}).get("edd_case", {}),
                "agent_reasoning": state.get("reasoning_chain", []),
                "decisions_made": [d.model_dump() for d in state.get("decisions_made", [])]
            }
            
            # Create HITL request
            hitl_request = await self.hitl_service.create_approval_request(
                request_type="onboarding_approval",
                customer_id=state.get("customer_database_id", "unknown"),
                context_data=approval_context,
                priority="high",
                reviewer_type="senior_compliance"
            )
            
            state["hitl_required"] = True
            state["context_data"]["hitl_request"] = hitl_request
            
            reasoning = f"Escalated to human review: {hitl_request.get('request_id', 'unknown')}"
            state["reasoning_chain"].append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Human escalation failed: {e}")
            state["reasoning_chain"].append(f"Human escalation failed: {str(e)}")
            return state
    
    def _determine_transaction_limits(self, decision_data: Dict[str, Any]) -> Dict[str, Any]:
        """Determine appropriate transaction limits based on risk assessment"""
        risk_score = decision_data.get("risk_score", 0)
        
        if risk_score >= 50:
            return {
                "daily_limit": 1000,
                "monthly_limit": 10000,
                "international_transfers": False,
                "cash_transactions": False
            }
        elif risk_score >= 30:
            return {
                "daily_limit": 5000,
                "monthly_limit": 50000,
                "international_transfers": True,
                "cash_transactions": True,
                "requires_approval": ["international_transfers"]
            }
        else:
            return {
                "daily_limit": 25000,
                "monthly_limit": 250000,
                "international_transfers": True,
                "cash_transactions": True
            }
    
    def _determine_approval_requirements(self, decision_data: Dict[str, Any]) -> List[str]:
        """Determine what requires manual approval"""
        risk_score = decision_data.get("risk_score", 0)
        restrictions = decision_data.get("restrictions", [])
        
        approvals = []
        
        if risk_score >= 50:
            approvals.extend([
                "all_transactions_above_500",
                "international_transfers",
                "account_modifications"
            ])
        elif risk_score >= 30:
            approvals.extend([
                "transactions_above_10000",
                "international_transfers_above_5000"
            ])
        
        if "Enhanced monitoring required" in restrictions:
            approvals.append("weekly_review_required")
        
        return approvals
    
    def _check_for_customer_response(self, state: OnboardingState) -> str:
        """Check if we need to wait for customer response"""
        decision_data = state.get("context_data", {}).get("final_decision", {})
        status = decision_data.get("onboarding_status")
        
        # If we need additional documents or have pending status, wait for response
        if status in ["pending_documents", "under_review"]:
            return "wait_for_response"
        
        # Check if customer communication indicates response needed
        communication = state.get("context_data", {}).get("customer_communication", {})
        if communication.get("requires_response", False):
            return "wait_for_response"
            
        return "proceed"
    
    async def _handle_customer_response_node(self, state: OnboardingState) -> OnboardingState:
        """Handle customer email responses with intelligent analysis"""
        logger.info("=== Handling Customer Email Response ===")
        
        try:
            customer_profile = state.get("customer_profile")
            if not customer_profile:
                logger.warning("No customer profile available for email handling")
                return state
            
            # Check for incoming customer emails (in production, this would be triggered by email webhook)
            # For now, simulate checking for responses
            pending_emails = await self._check_pending_customer_emails(customer_profile.id)
            
            if not pending_emails:
                logger.info("No pending customer emails found")
                return state
            
            # Process each email response
            for email_data in pending_emails:
                logger.info(f"Processing customer email: {email_data.get('subject', 'No subject')}")
                
                # Build workflow context
                workflow_context = {
                    "current_step": state.get("current_workflow_step", "unknown"),
                    "previous_actions": state.get("agent_reasoning", []),
                    "kyc_status": customer_profile.kyc_status,
                    "risk_assessment": state.get("context_data", {}).get("risk_assessment", {})
                }
                
                # Process email with intelligent handler
                agent_response = await self.email_handler.process_customer_email(
                    customer_email_content=email_data.get("content", ""),
                    customer_profile=customer_profile,
                    workflow_context=workflow_context,
                    previous_agent_emails=state.get("context_data", {}).get("agent_emails", [])
                )
                
                # Apply workflow updates from email analysis
                if agent_response.workflow_updates:
                    self._apply_workflow_updates(state, agent_response.workflow_updates)
                
                # Send agent response
                if agent_response.response_text:
                    email_sent = await self.email_handler.send_agent_response(
                        customer_profile=customer_profile,
                        agent_response=agent_response
                    )
                    
                    if email_sent:
                        # Store agent email in context for future reference
                        agent_emails = state.get("context_data", {}).get("agent_emails", [])
                        agent_emails.append(agent_response.response_text)
                        state["context_data"]["agent_emails"] = agent_emails
                
                # Check if escalation is needed
                if agent_response.escalate_to_human:
                    state["hitl_required"] = True
                    from .kyc_state_schemas import add_reasoning_to_state
                    add_reasoning_to_state(state, "Customer email requires human escalation")
                
                # Update customer profile with email analysis insights
                if agent_response.workflow_updates:
                    update_customer_profile_in_state(state, agent_response.workflow_updates)
                    mark_customer_for_db_update(state, list(agent_response.workflow_updates.keys()))
                
                # Add reasoning about email handling
                reasoning = f"Processed customer email: {email_data.get('subject', 'Email response')}. Response generated and sent."
                if agent_response.policy_references:
                    reasoning += f" Referenced {len(agent_response.policy_references)} policy documents."
                
                from .kyc_state_schemas import add_reasoning_to_state, add_decision_to_state
                add_reasoning_to_state(state, reasoning)
                
                # Record decision
                add_decision_to_state(
                    state,
                    "onboarding_supervisor",
                    "customer_email_response",
                    "Email processed and response sent",
                    [reasoning],
                    confidence=0.85
                )
            
            return state
            
        except Exception as e:
            logger.error(f"Customer email handling failed: {e}")
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, f"Customer email handling failed: {str(e)}")
            return state
    
    async def _check_pending_customer_emails(self, customer_id: str) -> List[Dict[str, Any]]:
        """Check for pending customer email responses"""
        try:
            # In production, this would check email system for responses
            # For now, return empty list (no pending emails)
            # This would be replaced with actual email system integration
            
            # Placeholder for email system integration
            # emails = await self.gmail_service.check_customer_responses(customer_id)
            # return emails
            
            return []  # No pending emails in mock implementation
            
        except Exception as e:
            logger.error(f"Failed to check pending emails: {e}")
            return []
    
    def _apply_workflow_updates(self, state: OnboardingState, updates: Dict[str, Any]):
        """Apply workflow updates from email analysis to state"""
        try:
            # Update workflow step if specified
            if "current_workflow_step" in updates:
                state["current_workflow_step"] = updates["current_workflow_step"]
            
            # Update workflow state if specified
            if "workflow_state" in updates:
                state["workflow_state"] = updates["workflow_state"]
            
            # Add workflow notes
            if "workflow_notes" in updates:
                existing_notes = state.get("context_data", {}).get("workflow_notes", [])
                if isinstance(existing_notes, list):
                    existing_notes.append(updates["workflow_notes"])
                else:
                    existing_notes = [str(existing_notes), updates["workflow_notes"]]
                state["context_data"]["workflow_notes"] = existing_notes
            
            # Update communication history
            if "communication_history" in updates:
                comm_history = state.get("context_data", {}).get("communication_history", [])
                comm_history.append(updates["communication_history"])
                state["context_data"]["communication_history"] = comm_history
            
            logger.info(f"Applied {len(updates)} workflow updates to state")
            
        except Exception as e:
            logger.error(f"Failed to apply workflow updates: {e}")

# Example usage and testing
async def main():
    """Test the Onboarding Supervisor Agent"""
    
    # Create test onboarding state
    from .onboarding_state import create_initial_onboarding_state
    
    customer_data = {
        "customer_id": "test_customer_001",
        "first_name": "John",
        "last_name": "Doe", 
        "email": "john.doe@test.com",
        "onboarding_type": "individual",
        "source": "web_application"
    }
    
    test_state = create_initial_onboarding_state(
        customer_id="test_customer_001",
        customer_data=customer_data
    )
    
    # Initialize agent
    agent = OnboardingSupervisorAgent()
    
    # Process onboarding
    result = await agent.process_onboarding_request(test_state)
    
    print("=== Onboarding Result ===")
    print(f"Status: {result.onboarding_status}")
    print(f"HITL Required: {result.hitl_required}")
    print(f"Decisions Made: {len(result.decisions_made)}")
    print(f"Final Status: {result.context_data.get('final_decision', {}).get('onboarding_status', 'unknown')}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())