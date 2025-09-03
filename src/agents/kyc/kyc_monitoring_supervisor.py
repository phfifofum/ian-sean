"""
KYC Monitoring Supervisor - Supervisor-Worker Pattern
====================================================

Transaction monitoring supervisor that follows the same pattern as SimpleOnboardingSupervisor.
Coordinates specialist workers for transaction risk analysis and monitoring decisions.

Architecture:
- Supervisor node: Routes work to specialist workers using LLM
- Worker nodes: Specialist analysis functions
- Integration: Compiles as subgraph for KYC master workflow
"""

from typing import Dict, List, Any, Optional, TypedDict, Annotated, Literal
from datetime import datetime, timedelta
import logging
from decimal import Decimal

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool, InjectedToolCallId
from pydantic import BaseModel, Field
from utils.llm_models import get_supervisor_llm
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, RequestType, AgentDecision,
    CustomerProfile, RiskLevel, AlertType, MonitoringTrigger
)
from utils.elastic_and_neo_search import ElasticAndNeoSearch

# Policy Compliance Schema
class PolicyComplianceDecision(BaseModel):
    """Schema for structured policy compliance violation extraction"""
    # Core decision
    compliance_status: str = Field(description="Overall compliance status: 'COMPLIANT', 'VIOLATIONS_DETECTED', or 'REQUIRES_REVIEW'")
    decision: str = Field(description="Final recommendation: 'APPROVED', 'FLAGGED_FOR_REVIEW', or 'REJECTED'")
    
    # Specific violations (structured codes)
    compliance_violations: List[str] = Field(description="List of specific violation codes, e.g., ['pep_enhanced_monitoring_required', 'exceeds_low_risk_threshold']")
    violation_details: Dict[str, str] = Field(description="Map of violation code to detailed explanation")
    
    # Reasoning
    risk_factors: List[str] = Field(description="List of identified risk factors")
    positive_factors: List[str] = Field(description="List of positive compliance factors")
    decision_reasoning: str = Field(description="Clear explanation of the compliance decision")
    
    # Actions required
    required_actions: List[str] = Field(description="Specific actions needed if violations detected")
    monitoring_requirements: List[str] = Field(description="Ongoing monitoring requirements")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== STATE SCHEMA ====================

class MonitoringState(TypedDict):
    """Monitoring supervisor state - matches master KYC state structure"""
    
    # SHARED STATE - must match master KYC state for proper integration
    messages: Annotated[List[BaseMessage], add_messages]
    customer_id: str
    request_type: str  # Should be "monitoring"
    customer_data: Dict[str, Any]  # CRITICAL: Contains sale/transaction data from master state
    
    # TRANSACTION CONTEXT
    transaction_id: str
    transaction_data: Dict[str, Any]
    
    # WORKER RESULTS
    transaction_risk_analysis: Dict[str, Any]
    customer_history_analysis: Dict[str, Any] 
    policy_compliance_check: Dict[str, Any]
    risk_scoring_results: Dict[str, Any]
    
    # DECISION RESULTS
    final_decision: str  # "pass" or "edd_required"
    decision_reasoning: List[str]
    risk_level: str  # "LOW", "MEDIUM", "HIGH" - shared with master state
    
    # COMBINED RISK INDICATORS (shared across workers)
    combined_risk_indicators: List[str]  # All risk indicators from all workers combined
    all_risk_factors: List[str]  # Detailed risk factors with source attribution
    
    # TASK STATUS TRACKING (matches master state pattern)
    monitoring_supervisor_task_status: str  # 'processing', 'task_complete', 'failed'
    
    # WORKFLOW CONTROL
    assigned_worker: Optional[str]
    workflow_status: str

# ==================== SUPERVISOR TOOLS ====================

@tool
def assign_monitoring_worker(
    worker_name: Literal["transaction_risk_analyzer", "customer_history_analyzer", "policy_compliance_checker", "risk_scoring_engine", "final_decision_maker"],
    task_description: str,
    reasoning: str,
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> str:
    """Assign monitoring work to a specialist worker.
    
    Available workers:
    - transaction_risk_analyzer: Analyze individual transaction for risk flags
    - customer_history_analyzer: Analyze customer transaction patterns and velocity
    - policy_compliance_checker: Check against KYC policies and limits
    - risk_scoring_engine: Aggregate risk scores and provide final assessment
    - final_decision_maker: Make final pass/investigation decision
    """
    return f"ASSIGNED to {worker_name}: {task_description}. Reasoning: {reasoning}"

# ==================== REAL DATABASE INTEGRATION ====================
# Using real KYCDatabaseService instead of mock data

# ==================== SUPERVISOR CLASS ====================

class SimpleMonitoringSupervisor:
    """
    KYC Monitoring Supervisor - Supervisor-Worker Pattern
    
    Follows the same pattern as SimpleOnboardingSupervisor:
    - Supervisor node routes work using LLM
    - Specialist workers perform analysis
    - Compiles as subgraph for master workflow integration
    """
    
    def __init__(self):
        self.llm = get_supervisor_llm(tools=[assign_monitoring_worker])
        
        # Use real KYC database service instead of mock
        from services.kyc.kyc_database_service import KYCDatabaseService
        import os
        self.database_service = KYCDatabaseService(
            postgres_dsn=os.getenv('POSTGRES_URL', "postgresql://saas_user:devpassword@localhost:5432/saas_agents"),
            elasticsearch_url=os.getenv('ELASTICSEARCH_URL', "http://localhost:9200"),
            neo4j_uri=os.getenv('NEO4J_URI', "bolt://localhost:7687"),
            neo4j_user=os.getenv('NEO4J_USER', "neo4j"),
            neo4j_password=os.getenv('NEO4J_PASSWORD', "devpassword")
        )
        
        # Search service for policy compliance
        self.search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # No arbitrary thresholds - use customer's declared limits only
        self.analysis_thresholds = {
            "velocity_multiplier": 10.0,  # 10x normal velocity is suspicious (was 3.0 - too sensitive)
            "high_risk_indicators": 3,   # 3+ risk indicators = HIGH
            "low_risk_indicators": 2  # 1-2 risk indicators = LOW, 3+ = HIGH
        }
    
    # ==================== CHECKLIST CONTEXT SYSTEM ====================
    
    def _generate_monitoring_checklist(self, state: MonitoringState) -> Dict[str, Any]:
        """Generate comprehensive monitoring checklist for progress tracking"""
        
        # Define all monitoring phases
        phases = {
            "data_loading": {
                "name": "📊 Data Loading & Initialization",
                "completed": bool(state.get("transaction_data") and state.get("customer_id")),
                "description": "Load transaction data and customer information"
            },
            "transaction_risk": {
                "name": "🔍 Transaction Risk Analysis", 
                "completed": bool(state.get("transaction_risk_analysis")),
                "description": "Analyze individual transaction for risk flags"
            },
            "customer_history": {
                "name": "📈 Customer History Analysis",
                "completed": bool(state.get("customer_history_analysis")),
                "description": "Analyze customer transaction patterns and velocity"
            },
            "policy_compliance": {
                "name": "📋 Policy Compliance Check",
                "completed": bool(state.get("policy_compliance_check")),
                "description": "Check against KYC policies and limits"
            },
            "risk_scoring": {
                "name": "⚖️ Risk Score Aggregation",
                "completed": bool(state.get("risk_scoring_results")),
                "description": "Aggregate risk scores and provide assessment"
            },
            "final_decision": {
                "name": "⚡ Final Decision Making",
                "completed": bool(state.get("final_decision") and state.get("final_decision") != "pending"),
                "description": "Make final pass/investigation decision"
            }
        }
        
        # Calculate progress metrics
        completed_count = sum(1 for phase in phases.values() if phase["completed"])
        total_count = len(phases)
        progress_percentage = (completed_count / total_count) * 100
        
        # Determine current phase
        current_phase = None
        next_phase = None
        for phase_key, phase_info in phases.items():
            if not phase_info["completed"]:
                if current_phase is None:
                    current_phase = phase_key
                elif next_phase is None:
                    next_phase = phase_key
                    break
        
        return {
            "phases": phases,
            "progress": {
                "completed": completed_count,
                "total": total_count,
                "percentage": progress_percentage,
                "current_phase": current_phase,
                "next_phase": next_phase
            }
        }
    
    def _log_monitoring_checklist(self, checklist: Dict[str, Any], transaction_id: str):
        """Log comprehensive monitoring checklist with visual progress"""
        
        logger.info("=" * 80)
        logger.info(f"🎯 KYC MONITORING SUPERVISOR CHECKLIST - Transaction: {transaction_id}")
        logger.info("=" * 80)
        
        progress = checklist["progress"]
        phases = checklist["phases"]
        
        # Progress summary
        logger.info(f"📊 PROGRESS OVERVIEW: {progress['completed']}/{progress['total']} phases completed ({progress['percentage']:.1f}%)")
        
        if progress['current_phase']:
            current_phase_info = phases[progress['current_phase']]
            logger.info(f"🔄 CURRENT PHASE: {current_phase_info['name']}")
            logger.info(f"   Description: {current_phase_info['description']}")
        
        if progress['next_phase']:
            next_phase_info = phases[progress['next_phase']]
            logger.info(f"⏭️ NEXT PHASE: {next_phase_info['name']}")
        
        logger.info("")
        logger.info("🗂️ DETAILED PHASE STATUS:")
        
        for phase_key, phase_info in phases.items():
            status_icon = "✅" if phase_info["completed"] else "⏳"
            status_text = "COMPLETED" if phase_info["completed"] else "PENDING"
            
            logger.info(f"   {status_icon} {phase_info['name']}: {status_text}")
            
            # Add extra details for current phase
            if phase_key == progress['current_phase']:
                logger.info(f"      → {phase_info['description']} [IN PROGRESS]")
        
        logger.info("=" * 80)
    
    # ==================== SUPERVISOR NODE ====================
    
    async def supervisor_node(self, state: MonitoringState) -> Dict[str, Any]:
        """Supervisor node that routes work to specialist workers using LangGraph tools with checklist tracking"""
        transaction_id = state.get("transaction_id", "unknown")
        logger.info(f"=== MONITORING SUPERVISOR: Processing transaction {transaction_id} ===")
        
        # Generate and log comprehensive checklist for handoff tracking
        checklist = self._generate_monitoring_checklist(state)
        self._log_monitoring_checklist(checklist, transaction_id)
        
        # Check if final decision has been made - if so, mark as complete and return
        if state.get("final_decision") and state.get("final_decision") != "pending":
            logger.info(f"🏁 WORKFLOW COMPLETE - Final decision: {state.get('final_decision')}")
            logger.info(f"✅ All {checklist['progress']['total']} monitoring phases completed successfully")
            
            # Final checklist log for completion
            final_checklist = self._generate_monitoring_checklist(state)
            logger.info(f"📊 FINAL STATUS: {final_checklist['progress']['completed']}/{final_checklist['progress']['total']} phases completed")
            
            # Only mark workflow as completed if no EDD is required
            current_decision = state.get('final_decision')
            if current_decision == "edd_required":
                workflow_status = "processing"  # More work needed - EDD supervisor required
            else:
                workflow_status = "completed"   # Monitoring workflow can end here
            
            return {
                "monitoring_supervisor_task_status": "task_complete",
                "workflow_status": workflow_status,
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"MONITORING SUPERVISOR {'EDD REQUIRED' if current_decision == 'edd_required' else 'COMPLETE'}: Decision {current_decision}")]
            }
        
        # Check if we need to load transaction data first
        if not state.get("transaction_data") or not state.get("customer_id"):
            logger.info("🔄 PHASE: Data Loading & Initialization - Loading transaction data...")
            try:
                # Initialize database service
                await self.database_service.initialize()
                
                # For monitoring workflow, we usually have sale/transaction data passed from the sale creation
                # If no transaction_data in state, try to load from sale reference
                if not state.get("transaction_data"):
                    # The transaction_id might be a sale_reference, try to load sale data
                    if transaction_id and transaction_id != "unknown":
                        # Try to get sale by reference (not by ID)
                        query = "SELECT * FROM sales WHERE sale_reference = $1"
                        result = await self.database_service.postgres_pool.fetchrow(query, transaction_id)
                        if result:
                            # Convert row to dict
                            transaction_data = dict(result)
                            # Map sale data to transaction format
                            transaction = {
                                "transaction_id": transaction_data.get("sale_reference", transaction_id),
                                "customer_id": transaction_data.get("customer_id", ""),
                                "amount": float(transaction_data.get("total_amount", 0)),
                                "currency": transaction_data.get("currency", "USD"),
                                "transaction_type": "precious_metals_purchase",
                                "timestamp": str(transaction_data.get("sale_date", "")),
                                "country_code": "US",  # Default, could be extracted from customer profile
                                "payment_method": transaction_data.get("payment_method", ""),
                                "counterparty_id": transaction_data.get("customer_id", ""),
                                "counterparty_name": "Precious Metals Purchase",
                                "sale_data": transaction_data  # Keep original sale data
                            }
                            logger.info(f"✅ PHASE COMPLETE: Data Loading - Sale data loaded for {transaction_id}")
                            logger.info(f"   Amount: {transaction['currency']}{transaction['amount']:,.2f}")
                            logger.info(f"   Payment Method: {transaction['payment_method']}")
                            return {
                                "transaction_data": transaction,
                                "customer_id": transaction.get("customer_id", state.get("customer_id", "")),
                                "messages": (state.get("messages") or []) + [HumanMessage(content=f"Transaction data loaded for {transaction_id} - ready for monitoring analysis")]
                            }
                
                # Fallback: use existing customer_data if available (from API call)
                customer_data = state.get("customer_data", {})
                if customer_data and isinstance(customer_data, dict):
                    # Map customer_data (which might be sale data) to transaction format
                    transaction = {
                        "transaction_id": customer_data.get("sale_reference", transaction_id),
                        "customer_id": customer_data.get("customer_id", state.get("customer_id", "")),
                        "amount": float(customer_data.get("total_amount", 0)),
                        "currency": customer_data.get("currency", "USD"),
                        "transaction_type": "precious_metals_purchase", 
                        "timestamp": str(customer_data.get("sale_date", "")),
                        "country_code": "US",  # Default
                        "payment_method": customer_data.get("payment_method", ""),
                        "counterparty_id": customer_data.get("customer_id", ""),
                        "counterparty_name": "Precious Metals Purchase",
                        "sale_data": customer_data
                    }
                    logger.info(f"✅ PHASE COMPLETE: Data Loading - Used customer_data for {transaction_id}")
                    logger.info(f"   Amount: {transaction['currency']}{transaction['amount']:,.2f}")
                    logger.info(f"   Payment Method: {transaction['payment_method']}")
                    return {
                        "transaction_data": transaction,
                        "customer_id": transaction.get("customer_id", state.get("customer_id", "")),
                        "messages": (state.get("messages") or []) + [HumanMessage(content=f"Transaction data loaded from customer_data for {transaction_id}")]
                    }
                
                # If we get here, we couldn't load transaction data
                raise ValueError(f"Could not load transaction data for {transaction_id}")
                
            except Exception as e:
                logger.error(f"❌ PHASE FAILED: Data Loading - {e}")
                # NO FALLBACKS - let error propagate
                raise e
            finally:
                # Close database connection
                try:
                    await self.database_service.close()
                except:
                    pass
        
        # Determine completed workers and next actions based on checklist
        current_phase = checklist["progress"]["current_phase"]
        progress = checklist["progress"]
        
        # Map phases to workers
        phase_to_worker = {
            "transaction_risk": "transaction_risk_analyzer",
            "customer_history": "customer_history_analyzer", 
            "policy_compliance": "policy_compliance_checker",
            "risk_scoring": "risk_scoring_engine",
            "final_decision": "final_decision_maker"
        }
        
        # Supervisor makes final decision directly when all analysis phases complete
        if progress["completed"] >= 5:  # All phases except final_decision
            logger.info("🎯 SUPERVISOR FINAL DECISION: All analysis phases complete - making final decision")
            logger.info("📋 CHECKLIST STATUS: Supervisor has all information needed for decision")
            
            # Extract analysis results for decision making
            transaction_risk = state.get("transaction_risk_analysis", {})
            customer_history = state.get("customer_history_analysis", {})
            policy_compliance = state.get("policy_compliance_check", {})
            risk_scoring = state.get("risk_scoring_results", {})
            
            # Get qualitative risk level from risk scoring - NO FALLBACKS
            final_risk_level = risk_scoring.get("risk_level")
            if not final_risk_level:
                raise ValueError(f"Risk scoring engine failed to provide risk_level. State: {risk_scoring}")
            
            # Make final decision based on qualitative risk assessment (LOW vs HIGH only)
            if final_risk_level == "HIGH":
                final_decision = "edd_required"
                decision_reason = f"{final_risk_level} risk level requires Enhanced Due Diligence"
            elif any("error" in analysis for analysis in [transaction_risk, customer_history, policy_compliance, risk_scoring] if analysis):
                final_decision = "edd_required"
                decision_reason = "System errors during analysis require Enhanced Due Diligence review"
            else:  # LOW risk
                final_decision = "pass"
                decision_reason = f"{final_risk_level} risk level allows transaction to proceed"
            
            reasoning = f"SUPERVISOR FINAL DECISION: {final_decision} - {decision_reason}"
            
            logger.info(f"✅ SUPERVISOR DECISION: {final_decision} for transaction {state['transaction_id']}")
            logger.info(f"📊 FINAL STATUS: 6/6 phases completed (100%)")
            
            # Set appropriate workflow status based on decision
            if final_decision == "edd_required":
                workflow_status = "processing"  # More work needed - EDD supervisor required
            else:
                workflow_status = "completed"   # Monitoring workflow can end here
            
            return {
                "final_decision": final_decision,
                "risk_level": final_risk_level,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "monitoring_supervisor_task_status": "task_complete",
                "workflow_status": workflow_status,
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"SUPERVISOR FINAL DECISION: {reasoning}")]
            }
        
        # Build enhanced context for LLM routing with checklist integration
        transaction_data = state.get("transaction_data", {})
        amount = transaction_data.get("amount", 0)
        country = transaction_data.get("country_code", "GB")
        
        # Create context with checklist information
        context = f"""
        MONITORING SUPERVISOR ANALYSIS WITH CHECKLIST CONTEXT
        
        Transaction: {state["transaction_id"]}
        Customer: {state.get("customer_id", "Unknown")}
        Amount: £{amount:,.2f}
        Country: {country}
        
        📊 WORKFLOW PROGRESS: {progress["completed"]}/{progress["total"]} phases completed ({progress["percentage"]:.1f}%)
        
        🔄 CURRENT PHASE: {checklist["phases"][current_phase]["name"] if current_phase else "Workflow Complete"}
        
        🗂️ PHASE STATUS SUMMARY:
        """
        
        # Add phase status to context
        for phase_key, phase_info in checklist["phases"].items():
            status = "✅ COMPLETED" if phase_info["completed"] else "⏳ PENDING"
            context += f"\n        {status}: {phase_info['name']}"
            if phase_key == current_phase:
                context += " [NEXT TO EXECUTE]"
        
        if current_phase:
            worker_name = phase_to_worker.get(current_phase)
            context += f"""
        
        🎯 RECOMMENDED ACTION:
        Assign work to {worker_name} to execute {checklist["phases"][current_phase]["name"]}
        Task: {checklist["phases"][current_phase]["description"]}
        
        Please use the assign_monitoring_worker tool to route this work appropriately.
        """
            
            # Use LLM with tools for routing decision - LangGraph best practice
            llm = get_supervisor_llm()
            llm_with_tools = llm.bind_tools([assign_monitoring_worker])
            
            # Create system message for LLM routing context
            system_message = SystemMessage(content=f"""
            You are a KYC Monitoring Supervisor routing work to specialist workers.
            
            Current workflow status: {progress['completed']}/{progress['total']} phases completed
            Next phase needed: {checklist['phases'][current_phase]['name']}
            
            Use the assign_monitoring_worker tool to route this work appropriately.
            """)
            
            # Create human message with transaction context
            routing_message = HumanMessage(content=context)
            
            logger.info(f"🤖 SUPERVISOR LLM ROUTING: Requesting assignment for {checklist['phases'][current_phase]['name']}")
            logger.info(f"💹 HANDOFF CONTEXT: Phase {progress['completed']+1}/{progress['total']} - {worker_name}")
            
            try:
                # Get LLM routing decision with tool call - LangGraph pattern
                messages_to_llm = [system_message, routing_message]
                response = await llm_with_tools.ainvoke(messages_to_llm)
                
                # Return updated messages for ToolNode processing
                return {
                    "messages": (state.get("messages") or []) + messages_to_llm + [response],
                }
                
            except Exception as e:
                logger.error(f"❌ LLM ROUTING FAILED: {e}")
                # NO FALLBACKS - let error propagate
                raise e
        
        # If no current phase, something went wrong - raise error instead of fallback
        logger.error("⚠️ No current phase detected - invalid workflow state")
        raise ValueError(f"Invalid workflow state: no current phase detected in checklist")
    
    # ==================== WORKER NODES ====================
    
    async def transaction_risk_analyzer_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Analyze transaction-specific risk factors using LLM inference"""
        logger.info("=== WORKER: Transaction Risk Analyzer (LLM-Powered) ===")
        
        # Log handoff context from supervisor
        transaction_id = state.get("transaction_id", "unknown")
        logger.info(f"🔄 HANDOFF RECEIVED: Transaction Risk Analysis for {transaction_id}")
        logger.info(f"📊 CHECKLIST CONTEXT: Phase 1/6 - LLM analyzing transaction-specific risk factors")
        logger.info(f"🎯 WORKER OBJECTIVE: Analyze individual transaction for risk flags")
        
        # Add detailed state logging
        logger.info(f"🔍 STATE ANALYSIS:")
        logger.info(f"   Transaction ID: {transaction_id}")
        logger.info(f"   Customer ID: {state.get('customer_id', 'Not found')}")
        logger.info(f"   Transaction Data Keys: {list(state.get('transaction_data', {}).keys())}")
        
        try:
            logger.info("📋 Step 1: Extracting transaction data from state...")
            transaction = state.get("transaction_data", {})
            customer_id_raw = state.get("customer_id", "")
            
            # Convert customer_id to string if it's a UUID object
            customer_id = str(customer_id_raw) if customer_id_raw else ""
            logger.info(f"✅ Step 1 Complete: Customer ID converted to string: {customer_id}")
            
            logger.info("📋 Step 2: Extracting transaction details...")
            # Extract transaction data for LLM analysis
            amount = float(transaction.get("amount", 0))
            currency = transaction.get("currency", "USD")
            payment_method = transaction.get("payment_method", "")
            delivery_address = transaction.get("sale_data", {}).get("delivery_address", "")
            logger.info(f"✅ Step 2 Complete: Amount={amount}, Currency={currency}, Payment={payment_method}")
            
            logger.info("📋 Step 3: Getting customer profile from database...")
            # Get customer profile for comparison
            await self.database_service.initialize()
            customer_profile = await self.database_service.get_customer_profile(customer_id)
            logger.info(f"✅ Step 3 Complete: Customer profile retrieved: {customer_profile is not None}")
            
            logger.info("📋 Step 4: Building customer context...")
            customer_country = customer_profile.address['country'] if customer_profile and customer_profile.address else 'Unknown'
            customer_address = f"{customer_profile.address['line1']}, {customer_profile.address['city']}, {customer_profile.address['country']}" if customer_profile and customer_profile.address else 'Unknown'
            customer_name = customer_profile.name if customer_profile else 'Unknown'
            
            logger.info(f"🤖 LLM Transaction Risk Analysis:")
            logger.info(f"   Amount: {currency}{amount:,.2f}")
            logger.info(f"   Payment Method: {payment_method}")
            logger.info(f"   Customer Country: {customer_country}")
            logger.info(f"   Delivery Address: {delivery_address}")
            logger.info(f"✅ Step 4 Complete: Customer context built")
            
            logger.info("📋 Step 5: Preparing for LLM risk analysis...")
            # NO DEFAULT VALUES - let errors propagate if LLM fails
            logger.info(f"✅ Step 5 Complete: Ready for LLM analysis")
            
            # Comprehensive LLM transaction risk analysis prompt
            transaction_risk_prompt = f"""
You are an expert AML compliance analyst for precious metals transactions. Analyze this transaction for risk factors and return ONLY "LOW RISK" or "HIGH RISK".

TRANSACTION DETAILS:
- Amount: {currency}{amount:,.2f}
- Payment Method: {payment_method}
- Customer Registered Country: {customer_country}
- Customer Registered Address: {customer_address}
- Customer Name: {customer_name}
- Delivery Address: {delivery_address}
- Transaction Type: Precious metals purchase

ANALYZE FOR THESE RISK PATTERNS:

1. CROSS-BORDER DELIVERY RISK:
   - Compare customer registered country vs delivery address country
   - Identify if delivery crosses international borders
   - Assess if delivery routing is unusual or suspicious

2. GEOGRAPHIC RISK ASSESSMENT:
   - Identify if delivery address is in known tax havens using your knowledge
   - Check if delivery country has sanctions, political instability, or AML concerns
   - Evaluate if geographic pattern suggests risk avoidance

3. PAYMENT METHOD RISK:
   - Assess payment method risk (crypto/cash = higher risk, bank transfers = lower risk)
   - Consider if payment method matches transaction size appropriately
   - Evaluate traceability and regulatory oversight of payment method

4. THIRD-PARTY INDICATORS:
   - Compare customer registered address vs delivery address for third-party delivery
   - Assess if transaction pattern suggests straw purchases or nominees

5. TRANSACTION VALUE RISK:
   - Evaluate if transaction amount is appropriate for declared customer profile
   - Consider reporting thresholds and unusual patterns

Based on your expert analysis of these factors, return ONLY:
- "LOW RISK" - if transaction appears normal and compliant
- "HIGH RISK" - if any significant risk factors are identified

DECISION:"""

            try:
                logger.info("📋 Step 6: Starting Claude Sonnet 4 LLM analysis...")
                # Use Claude Sonnet 4 for transaction risk analysis
                from langchain_anthropic import ChatAnthropic
                from langchain_core.messages import SystemMessage, HumanMessage
                
                transaction_llm = ChatAnthropic(
                    model="claude-sonnet-4-20250514",
                    temperature=0.1,  # Low temperature for consistent risk assessment
                    max_tokens=1000
                )
                
                logger.info("🧠 Invoking Claude Sonnet 4 for transaction risk analysis...")
                
                llm_response = await transaction_llm.ainvoke([
                    SystemMessage(content="You are an expert AML compliance analyst specializing in precious metals transaction risk assessment."),
                    HumanMessage(content=transaction_risk_prompt)
                ])
                
                llm_risk_decision = llm_response.content.strip().upper()
                logger.info(f"🎯 LLM Risk Decision: {llm_risk_decision}")
                logger.info(f"✅ Step 6 Complete: LLM analysis successful")
                
                logger.info("📋 Step 7: Processing LLM response...")
                # Extract risk level from LLM response
                if "HIGH RISK" in llm_risk_decision:
                    risk_level = "HIGH"
                    risk_reasoning = "LLM identified significant transaction risk factors"
                elif "LOW RISK" in llm_risk_decision:
                    risk_level = "LOW" 
                    risk_reasoning = "LLM found no significant transaction risk factors"
                else:
                    # NO FALLBACKS - raise error for unclear responses
                    raise ValueError(f"LLM returned unclear risk assessment: {llm_risk_decision}. Expected 'LOW RISK' or 'HIGH RISK'.")
                logger.info(f"✅ Step 7 Complete: Risk level determined - {risk_level}")
                
            except Exception as llm_error:
                logger.error(f"❌ Step 6 FAILED: LLM transaction risk analysis failed: {llm_error}")
                # NO FALLBACKS - let the error propagate
                raise llm_error
            
            logger.info("📋 Step 8: Building analysis result...")
            analysis_result = {
                "risk_level": risk_level,
                "risk_reasoning": risk_reasoning,
                "amount": amount,
                "currency": currency,
                "payment_method": payment_method,
                "customer_country": customer_country,
                "delivery_address": delivery_address,
                "llm_decision": llm_risk_decision,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"LLM Transaction analysis: {risk_level} - {risk_reasoning}"
            logger.info(f"✅ Step 8 Complete: Analysis result built with risk_level={risk_level}")
            
            logger.info("📋 Step 9: Building return state...")
            return_state = {
                "transaction_risk_analysis": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"TRANSACTION RISK ANALYZER COMPLETE: {reasoning}")],
                # Pass risk level for aggregation
                "transaction_risk_level": risk_level
            }
            logger.info(f"✅ Step 9 Complete: Return state built")
            
            # Log completion
            logger.info(f"✅ WORKER COMPLETE: LLM Transaction Risk Analysis - {risk_level}")
            logger.info(f"🔄 HANDOFF BACK: Returning to supervisor with LLM analysis results")
            
            return return_state
            
        except Exception as e:
            logger.error(f"❌ TRANSACTION RISK ANALYZER FAILED: {e}")
            logger.error(f"❌ Exception Type: {type(e).__name__}")
            logger.error(f"❌ Exception Args: {e.args}")
            import traceback
            logger.error(f"❌ Full Traceback: {traceback.format_exc()}")
            # NO FALLBACKS - let error propagate
            raise e
        finally:
            # Close database connection
            try:
                await self.database_service.close()
            except:
                pass
    
    async def customer_history_analyzer_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Analyze customer profile and trading history for risk assessment"""
        logger.info("=== WORKER: Customer History Analyzer ===")
        
        try:
            customer_id = str(state.get("customer_id", ""))  # Ensure customer_id is always a string
            current_amount = float(state.get("transaction_data", {}).get("amount", 0))
            
            logger.info(f"🔍 Processing customer_id: {customer_id} (type: {type(customer_id)})")
            logger.info(f"🔍 Transaction amount: {current_amount}")
            logger.info(f"🔍 State keys: {list(state.keys())}")
            
            # Initialize database and get comprehensive customer profile
            await self.database_service.initialize()
            logger.info(f"🔍 About to call get_customer_profile with customer_id: {customer_id}")
            customer_profile = await self.database_service.get_customer_profile(customer_id)
            logger.info(f"🔍 Customer profile result: {type(customer_profile)} - {customer_profile is not None}")
            customer_risk_indicators = []
            
            logger.info(f"👤 Customer Profile Analysis:")
            
            # Check if customer profile exists
            if customer_profile is None:
                logger.error(f"❌ Customer profile not found for customer_id: {customer_id}")
                # Return error analysis indicating customer not found
                return {
                    "customer_profile_analysis": {
                        "error": "customer_not_found",
                        "customer_id": customer_id,
                        "risk_indicators": ["customer_profile_not_found"],
                        "message": f"Customer profile not found in database for ID: {customer_id}"
                    }
                }
            
            # PEP (Politically Exposed Person) Status
            if customer_profile.is_pep if customer_profile else False:
                customer_risk_indicators.append("politically_exposed_person")
                logger.info(f"⚠️ Customer is PEP: {getattr(customer_profile, 'pep_category', 'N/A')}")  # pep_category might not exist
            
            # Risk Level from customer profile (using risk_category)
            compliance_risk_level_value = customer_profile.risk_category.value if customer_profile and customer_profile.risk_category else 'medium'
            customer_risk_level = (compliance_risk_level_value or 'medium').upper()
            if customer_risk_level == 'HIGH':
                customer_risk_indicators.append("high_risk_customer_profile")
                logger.info(f"⚠️ Customer has HIGH risk profile")
            elif customer_risk_level == 'VERY_HIGH':
                customer_risk_indicators.append("very_high_risk_customer_profile")
                logger.info(f"⚠️ Customer has VERY HIGH risk profile")
            
            # Enhanced Due Diligence (EDD) Requirements
            if getattr(customer_profile, 'edd_required', False):
                customer_risk_indicators.append("enhanced_due_diligence_required")
                logger.info(f"⚠️ Customer requires Enhanced Due Diligence")
            
            # Sanctions Screening Results
            if getattr(customer_profile, 'sanctions_match_found', False):
                customer_risk_indicators.append("sanctions_match_found")
                logger.info(f"⚠️ Customer has sanctions screening matches")
            
            # Country Risk (from customer profile)
            customer_country = customer_profile.address['country'] if customer_profile and customer_profile.address else 'GB'
            high_risk_countries = ["AF", "IR", "KP", "SY", "RU", "BY"]
            if customer_country in high_risk_countries:
                customer_risk_indicators.append("high_risk_jurisdiction_customer")
                logger.info(f"⚠️ Customer from high-risk jurisdiction: {customer_country}")
            
            # Identity Verification Status
            if not (customer_profile.identity_verified if customer_profile else False):
                customer_risk_indicators.append("identity_not_verified")
                logger.info(f"⚠️ Customer identity not fully verified")
            
            # Address Verification Status  
            if not (customer_profile.address_verified if customer_profile else False):
                customer_risk_indicators.append("address_not_verified")
                logger.info(f"⚠️ Customer address not verified")
            
            # Account Status Issues
            account_status = getattr(customer_profile, 'account_status', 'active')
            if account_status in ['suspended', 'restricted']:
                customer_risk_indicators.append("restricted_account_status")
                logger.info(f"⚠️ Customer account status: {account_status}")
            
            # Compliance Status
            compliance_status = customer_profile.compliance_status if customer_profile else 'compliant'
            logger.info(f"⚠️ Customer compliance status: {compliance_status}")
            if compliance_status != 'compliant':
                customer_risk_indicators.append("non_compliant_status")
                logger.info(f"⚠️ Customer has non-compliant status: {compliance_status}")
            
            # Source of Wealth/Funds Issues
            logger.info(f"🔍 DEBUGGING SOURCE OF WEALTH:")
            logger.info(f"   customer_profile exists: {customer_profile is not None}")
            if customer_profile:
                logger.info(f"   customer_profile.declared_source_of_wealth value: {repr(getattr(customer_profile, 'declared_source_of_wealth', 'ATTRIBUTE_NOT_FOUND'))}")
                logger.info(f"   direct access: {repr(customer_profile.declared_source_of_wealth)}")
                
            declared_source_value = customer_profile.declared_source_of_wealth if customer_profile else ''
            logger.info(f"   final declared_source_value: {repr(declared_source_value)}")
            
            if not declared_source_value:
                customer_risk_indicators.append("undeclared_source_of_wealth")
                logger.info(f"⚠️ Customer has not declared source of wealth - value was: {repr(declared_source_value)}")
            else:
                logger.info(f"✅ Customer has declared source of wealth: {declared_source_value[:100]}...")
                
            verification_status = customer_profile.source_verification_status if customer_profile else 'pending'
            logger.info(f"🔍 Source verification status: {repr(verification_status)}")
            if verification_status != 'verified':
                customer_risk_indicators.append("unverified_source_of_funds")
                logger.info(f"⚠️ Customer source of funds not verified - status: {verification_status}")
            else:
                logger.info(f"✅ Customer source of funds verified")
            
            # TRADING VOLUME & FREQUENCY ANALYSIS (customer profile limits vs transaction history)
            logger.info(f"📈 Trading Volume Analysis:")
            try:
                # Get customer's declared trading limits from profile
                expected_monthly_volume = customer_profile.expected_monthly_volume or 0
                annual_trading_limit = customer_profile.annual_trading_limit or 0
                single_transaction_limit = customer_profile.single_transaction_limit or 0
                
                logger.info(f"   Expected Monthly Volume: £{expected_monthly_volume:,.2f}")
                logger.info(f"   Annual Trading Limit: £{annual_trading_limit:,.2f}")
                logger.info(f"   Single Transaction Limit: £{single_transaction_limit:,.2f}")
                
                # Get customer's actual transaction history using available method
                logger.info(f"🔍 About to call get_customer_transaction_patterns with customer_id: {customer_id} (type: {type(customer_id)})")
                transaction_patterns = await self.database_service.get_customer_transaction_patterns(customer_id, days=30)
                logger.info(f"🔍 Transaction patterns result: {type(transaction_patterns)}")
                transaction_history = {
                    'current_month_total': transaction_patterns.get('monthly_total', 0),
                    'current_year_total': transaction_patterns.get('yearly_total', 0),
                    'last_7_days': transaction_patterns.get('recent_transactions', [])[:10],  # Last 7 days approximation
                    'last_48_hours': transaction_patterns.get('recent_transactions', [])[:2],  # Last 48 hours approximation
                    'current_month_count': len(transaction_patterns.get('recent_transactions', []))
                }
                current_month_total = transaction_history.get('current_month_total', 0)
                current_year_total = transaction_history.get('current_year_total', 0)
                
                logger.info(f"   Current Month Total: £{current_month_total:,.2f}")
                logger.info(f"   Current Year Total: £{current_year_total:,.2f}")
                
                # Check single transaction limits
                if single_transaction_limit > 0 and current_amount > single_transaction_limit:
                    customer_risk_indicators.append("exceeds_single_transaction_limit")
                    logger.info(f"⚠️ Transaction exceeds single transaction limit (£{current_amount:,.2f} > £{single_transaction_limit:,.2f})")
                
                # Check cumulative monthly limits
                if expected_monthly_volume > 0:
                    projected_month_total = current_month_total + current_amount
                    if projected_month_total > expected_monthly_volume:
                        customer_risk_indicators.append("exceeds_monthly_volume_limit")
                        logger.info(f"⚠️ Transaction would exceed monthly volume limit (£{projected_month_total:,.2f} > £{expected_monthly_volume:,.2f})")
                        
                    # REMOVED: Proportional monthly volume check - only care about declared limits
                
                # Check cumulative annual limits
                if annual_trading_limit > 0:
                    projected_year_total = current_year_total + current_amount
                    if projected_year_total > annual_trading_limit:
                        customer_risk_indicators.append("exceeds_annual_trading_limit")
                        logger.info(f"⚠️ Transaction would exceed annual trading limit (£{projected_year_total:,.2f} > £{annual_trading_limit:,.2f})")
                
                # Check velocity patterns - rapid succession of transactions
                recent_transactions = transaction_history.get('last_7_days', [])
                if len(recent_transactions) > 10:  
                    customer_risk_indicators.append("high_transaction_velocity")
                    logger.info(f"⚠️ High transaction velocity: {len(recent_transactions)} transactions in last 7 days")
                
                # Check for multiple purchases in 48 hours
                transactions_48h = transaction_history.get('last_48_hours', [])
                if len(transactions_48h) >= 1:  
                    customer_risk_indicators.append("multiple_purchases_48_hours")
                    logger.info(f"⚠️ Multiple purchases within 48 hours: {len(transactions_48h) + 1} transactions (including current)")
                
                # Check for more than 5 transactions in current month
                transactions_current_month = transaction_history.get('current_month_count', 0)
                if transactions_current_month >= 5:  
                    customer_risk_indicators.append("excessive_monthly_transaction_frequency")
                    logger.info(f"⚠️ Excessive monthly frequency: {transactions_current_month + 1} transactions this month (including current)")
                    
            except Exception as volume_error:
                logger.warning(f"Could not complete trading volume analysis: {volume_error}")
            
            analysis_result = {
                "customer_risk_indicators": customer_risk_indicators,
                "customer_risk_level": customer_risk_level,
                "is_pep": customer_profile.is_pep if customer_profile else False,
                "country": customer_country,
                "identity_verified": customer_profile.identity_verified if customer_profile else False,
                "address_verified": customer_profile.address_verified if customer_profile else False,
                "edd_required": getattr(customer_profile, 'edd_required', False),  # This field might not exist
                "sanctions_match": len(customer_profile.sanctions_matches) > 0 if customer_profile and customer_profile.sanctions_matches else False,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"Customer profile analysis: {len(customer_risk_indicators)} risk indicators from customer profile and trading history: {customer_risk_indicators}"
            
            # LOG WORKER OUTPUT BEFORE RETURN
            logger.info("📤 CUSTOMER HISTORY ANALYZER WORKER OUTPUT:")
            logger.info(f"   Analysis Result: {analysis_result}")
            logger.info(f"   Decision Reasoning: {reasoning}")
            logger.info(f"   Key Return Values:")
            logger.info(f"     - customer_risk_indicators: {customer_risk_indicators} (count: {len(customer_risk_indicators)})")
            logger.info(f"     - customer_risk_level: {customer_risk_level}")
            logger.info(f"     - is_pep: {getattr(customer_profile, 'is_pep', False)}")
            
            return {
                "customer_history_analysis": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"CUSTOMER HISTORY ANALYZER COMPLETE: {reasoning}")],
                # Shared keys for combining across workers
                "combined_risk_indicators": (state.get("combined_risk_indicators") or []) + customer_risk_indicators,
                "all_risk_factors": (state.get("all_risk_factors") or []) + [f"Customer Profile: {indicator}" for indicator in customer_risk_indicators]
            }
            
        except Exception as e:
            logger.error(f"Customer history analysis failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
        finally:
            # Close database connection
            try:
                await self.database_service.close()
            except:
                pass
    
    async def policy_compliance_checker_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Check policy compliance using thresholds from risk matrices and KYC status"""
        logger.info("=== WORKER: Policy Compliance Checker ===")
        
        try:
            # Get data from previous workers
            transaction_analysis = state.get("transaction_risk_analysis", {})
            customer_analysis = state.get("customer_history_analysis", {})
            customer_id = str(state.get("customer_id", ""))  # Ensure customer_id is always a string
            
            logger.info("📋 Policy Compliance Analysis:")
            logger.info(f"   Transaction Analysis: {transaction_analysis}")
            logger.info(f"   Customer Analysis: {customer_analysis}")
            
            # Extract key data
            transaction_amount = transaction_analysis.get("amount", 0)
            payment_method = transaction_analysis.get("payment_method", "")
            transaction_country = transaction_analysis.get("country_code", "GB")
            
            customer_risk_level = customer_analysis.get("customer_risk_level", "MEDIUM")
            is_pep = customer_analysis.get("is_pep", False)
            customer_country = customer_analysis.get("country", "GB")
            edd_required = customer_analysis.get("edd_required", False)
            sanctions_match = customer_analysis.get("sanctions_match", False)
            identity_verified = customer_analysis.get("identity_verified", False)
            address_verified = customer_analysis.get("address_verified", False)
            
            # Get customer KYC approval status
            try:
                await self.database_service.initialize()
                customer_profile = await self.database_service.get_customer_profile(customer_id)
                kyc_status = getattr(customer_profile, 'kyc_status', 'pending')
                kyc_approved = kyc_status in ['approved', 'completed']
                account_status = getattr(customer_profile, 'account_status', 'pending')
                
                logger.info(f"👤 Customer KYC Status: {kyc_status} (Approved: {kyc_approved})")
                logger.info(f"👤 Account Status: {account_status}")
            except Exception as e:
                logger.warning(f"Could not retrieve KYC status: {e}")
                kyc_approved = False
                kyc_status = "unknown"
            
            # ==================== LLM-POWERED POLICY COMPLIANCE ANALYSIS ====================
            
            # Step 1: Gather comprehensive data for LLM analysis
            logger.info("🤖 LLM-Powered Policy Compliance Analysis")
            
            # Prepare customer profile data for LLM
            customer_context = {
                "customer_id": customer_id,
                "kyc_status": kyc_status,
                "kyc_approved": kyc_approved,
                "account_status": account_status,
                "customer_risk_level": customer_risk_level,
                "is_pep": is_pep,
                "identity_verified": identity_verified,
                "address_verified": address_verified,
                "edd_required": edd_required,
                "sanctions_match": sanctions_match,
                "customer_country": customer_country
            }
            
            # Prepare transaction context for LLM
            transaction_context = {
                "amount": transaction_amount,
                "payment_method": payment_method,
                "transaction_country": transaction_country,
                "currency": "GBP",
                "transaction_type": "precious_metals_purchase"
            }
            
            logger.info(f"📊 Customer Context: {customer_context}")
            logger.info(f"💰 Transaction Context: {transaction_context}")
            
            # Step 2: LLM Policy Analysis Strategy
            logger.info("🧠 Phase 1: LLM Policy Analysis Strategy")
            
            policy_strategy_prompt = f"""
You are a compliance expert analyzing a precious metals transaction for policy compliance.

CUSTOMER PROFILE:
{customer_context}

CURRENT TRANSACTION:
{transaction_context}

Based on this customer's profile and the current transaction, analyze:

1. POLICY AREAS TO INVESTIGATE:
   - What specific compliance policies need to be checked?
   - Which regulatory thresholds might apply?
   - What risk factors need investigation?

2. SEARCH STRATEGY:
   - What are the 3-5 most important policy searches needed?
   - What specific terms should be used in policy database searches?
   - What compliance areas have highest priority?

3. PRELIMINARY RISK ASSESSMENT:
   - What immediate compliance concerns exist?
   - Are there any automatic triggers (PEP, sanctions, account status)?
   - What is the preliminary compliance risk level?

Provide a structured analysis with specific policy search recommendations.
"""
            
            try:
                # Import LLM (Claude 4 Sonnet)
                from langchain_anthropic import ChatAnthropic
                from langchain_core.messages import SystemMessage, HumanMessage
                
                policy_llm = ChatAnthropic(
                    model="claude-sonnet-4-20250514",  # Latest Claude 4 Sonnet model
                    temperature=0.1,  # Low temperature for consistent compliance analysis
                    max_tokens=2000
                )
                
                policy_strategy_response = await policy_llm.ainvoke([
                    SystemMessage(content="You are a compliance expert specializing in AML/KYC policy analysis for precious metals trading."),
                    HumanMessage(content=policy_strategy_prompt)
                ])
                
                llm_policy_strategy = policy_strategy_response.content
                logger.info(f"🎯 LLM Policy Strategy: {llm_policy_strategy[:500]}...")
                
            except Exception as llm_error:
                logger.error(f"LLM policy strategy analysis failed: {llm_error}")
                # NO FALLBACKS - let the error propagate
                raise llm_error
            
            # Step 3: Execute Targeted Policy Searches Based on LLM Strategy
            logger.info("🔍 Phase 2: Targeted Policy Searches")
            
            # Execute targeted policy searches based on LLM strategy
            policy_searches = [
                f"KYC approval requirements {customer_risk_level} risk customer transaction £{transaction_amount}",
                f"{payment_method} payment method compliance thresholds precious metals",
                f"PEP politically exposed person transaction monitoring £{transaction_amount}" if is_pep else f"transaction monitoring thresholds {customer_risk_level} risk",
                f"sanctions screening enhanced due diligence compliance requirements" if sanctions_match else f"{customer_country} jurisdiction risk requirements",
                f"identity verification address verification transaction thresholds £{transaction_amount}"
            ]
            
            policy_search_results = []
            
            for search_query in policy_searches:
                try:
                    logger.info(f"   🔍 Searching: {search_query}")
                    
                    search_result = await self.search_util.db_search(
                        query=search_query,
                        limit=5,
                        search_mode="term",
                        agent_type="kyc_compliance"
                    )
                    
                    policy_search_results.append({
                        "query": search_query,
                        "summary": search_result.get("summary", "No policy found"),
                        "article_count": len(search_result.get("articles", [])),
                        "articles": search_result.get("articles", [])[:3]  # Top 3 articles
                    })
                    
                except Exception as search_error:
                    logger.warning(f"Policy search failed for '{search_query}': {search_error}")
                    policy_search_results.append({
                        "query": search_query,
                        "summary": "Search failed",
                        "error": str(search_error)
                    })
            
            # Step 4: LLM Policy Application and Final Decision
            logger.info("⚖️ Phase 3: LLM Policy Application and Decision")
            
            policy_application_prompt = f"""
You are a compliance expert making the final policy compliance decision.

CUSTOMER PROFILE:
{customer_context}

CURRENT TRANSACTION:
{transaction_context}

POLICY SEARCH RESULTS:
{policy_search_results}

Based on the policy search results and customer/transaction context, provide:

1. COMPLIANCE VIOLATIONS:
   - List specific compliance violations (if any)
   - Use clear violation codes (e.g., "transaction_requires_kyc_approval", "pep_enhanced_monitoring_required")
   - Explain the policy basis for each violation

2. COMPLIANCE DECISION:
   - Should this transaction be: APPROVED, FLAGGED_FOR_REVIEW, or REJECTED?
   - What is the primary compliance reasoning?
   - What risk factors drove the decision?

3. REQUIRED ACTIONS:
   - What specific actions are needed (if any)?
   - What monitoring requirements apply?
   - What documentation is needed?

Provide a structured compliance decision with clear reasoning.
"""
            
            try:
                # Step 1: Get natural language compliance analysis
                logger.info("🔍 STEP 1: Requesting natural language compliance analysis from LLM...")
                policy_decision_response = await policy_llm.ainvoke([
                    SystemMessage(content="You are a compliance expert making final policy compliance decisions based on search results."),
                    HumanMessage(content=policy_application_prompt)
                ])
                
                llm_compliance_decision = policy_decision_response.content
                logger.info(f"✅ STEP 1 COMPLETE: Natural language compliance analysis received")
                logger.info(f"📝 Natural Language Decision (first 500 chars): {llm_compliance_decision[:500]}...")
                logger.info(f"📊 Natural Language Decision Length: {len(llm_compliance_decision)} characters")
                
                # Step 2: Extract structured data from natural language response
                logger.info("🔍 STEP 2: Creating structured output LLM for data extraction...")
                structured_llm = policy_llm.with_structured_output(PolicyComplianceDecision)
                
                extraction_prompt = f"""
                Extract structured compliance information from this natural language compliance analysis:

                NATURAL LANGUAGE ANALYSIS:
                {llm_compliance_decision}

                EXTRACTION INSTRUCTIONS:
                - Set compliance_status to 'COMPLIANT' if no violations, 'VIOLATIONS_DETECTED' if violations found, 'REQUIRES_REVIEW' if unclear
                - Set decision to 'APPROVED', 'FLAGGED_FOR_REVIEW', or 'REJECTED' based on the analysis
                - Extract specific violation codes (e.g., 'pep_enhanced_monitoring_required', 'exceeds_low_risk_threshold')
                - Include detailed explanations in violation_details mapping
                - List all positive and negative factors mentioned
                - Extract required actions and monitoring requirements
                - Provide clear decision reasoning

                Focus on extracting factual compliance information without changing the underlying analysis.
                """
                
                logger.info("🔍 STEP 2: Sending extraction prompt to structured LLM...")
                logger.info(f"📝 Extraction Prompt Length: {len(extraction_prompt)} characters")
                
                structured_decision = await structured_llm.ainvoke([
                    SystemMessage(content="You are a compliance data extractor. Extract structured information from natural language compliance decisions."),
                    HumanMessage(content=extraction_prompt)
                ])
                
                logger.info("✅ STEP 2 COMPLETE: Structured data extraction received")
                logger.info(f"📊 Structured Compliance Status: {structured_decision.compliance_status}")
                logger.info(f"📊 Structured Decision: {structured_decision.decision}")
                logger.info(f"📊 Structured Violations: {structured_decision.compliance_violations}")
                logger.info(f"📊 Structured Violation Count: {len(structured_decision.compliance_violations)}")
                logger.info(f"📊 Structured Risk Factors: {structured_decision.risk_factors}")
                logger.info(f"📊 Structured Positive Factors: {structured_decision.positive_factors}")
                logger.info(f"📝 Structured Decision Reasoning: {structured_decision.decision_reasoning}")
                
                compliance_violations = structured_decision.compliance_violations
                logger.info(f"📋 FINAL EXTRACTION RESULT: {structured_decision.compliance_status} - {len(compliance_violations)} violations detected")
                
            except Exception as llm_error:
                logger.error(f"LLM compliance decision failed: {llm_error}")
                llm_compliance_decision = "LLM decision unavailable - manual review required"
                compliance_violations = ["llm_analysis_failed"]
            
            logger.info(f"📋 Final Compliance Violations: {compliance_violations}")
            
            analysis_result = {
                "compliance_violations": compliance_violations,
                "policy_searches_conducted": policy_searches,
                "transaction_amount": transaction_amount,
                "payment_method": payment_method,
                "customer_risk_level": customer_risk_level,
                "is_pep": is_pep,
                "sanctions_match": sanctions_match,
                "edd_required": edd_required,
                "compliance_status": structured_decision.compliance_status if 'structured_decision' in locals() else None,
                "analysis_timestamp": datetime.now().isoformat(),
                # LLM reasoning chain for audit trail
                "llm_reasoning_chain": {
                    "policy_strategy_analysis": llm_policy_strategy,
                    "policy_search_results": policy_search_results,
                    "compliance_decision": llm_compliance_decision,
                    "customer_context": customer_context,
                    "transaction_context": transaction_context,
                    "model_used": "claude-sonnet-4-20250514"
                }
            }
            
            reasoning = f"Policy compliance search: {len(compliance_violations)} policy violations found from {len(policy_searches)} searches: {compliance_violations}"
            
            # LOG WORKER OUTPUT BEFORE RETURN
            logger.info("📤 POLICY COMPLIANCE CHECKER WORKER OUTPUT:")
            logger.info(f"   Analysis Result: {analysis_result}")
            logger.info(f"   Decision Reasoning: {reasoning}")
            logger.info(f"   Key Return Values:")
            logger.info(f"     - compliance_violations: {compliance_violations} (count: {len(compliance_violations)})")
            logger.info(f"     - policy_searches: {len(policy_searches)} searches conducted")
            
            return {
                "policy_compliance_check": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"POLICY COMPLIANCE CHECKER COMPLETE: {reasoning}")],
                # Shared keys for combining across workers
                "combined_risk_indicators": (state.get("combined_risk_indicators") or []) + compliance_violations,
                "all_risk_factors": (state.get("all_risk_factors") or []) + [f"Policy Compliance: {violation}" for violation in compliance_violations]
            }
            
        except Exception as e:
            logger.error(f"Policy compliance check failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
        finally:
            # Close database connection
            try:
                await self.database_service.close()
            except:
                pass
    
    async def risk_scoring_engine_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Aggregate all analyses and provide final LLM-based LOW/HIGH risk assessment"""
        logger.info("=== WORKER: Risk Scoring Engine (LLM Decision Aggregation) ===")
        
        try:
            # Get all analysis results from workers
            transaction_risk = state.get("transaction_risk_analysis", {})
            customer_history = state.get("customer_history_analysis", {})
            policy_compliance = state.get("policy_compliance_check", {})
            
            # Get individual risk levels
            transaction_risk_level = state.get("transaction_risk_level", "UNKNOWN")
            customer_risk_level = customer_history.get("customer_risk_level", "UNKNOWN")
            compliance_violations = policy_compliance.get("compliance_violations", [])
            
            logger.info("🤖 LLM Final Risk Assessment:")
            logger.info(f"   Transaction Risk Level: {transaction_risk_level}")
            logger.info(f"   Customer Risk Level: {customer_risk_level}")
            logger.info(f"   Compliance Violations: {len(compliance_violations)}")
            
            # Comprehensive LLM final risk assessment prompt
            final_risk_prompt = f"""
You are a senior compliance officer making the final risk determination for a precious metals transaction. Based on all analyses, return ONLY "LOW RISK" or "HIGH RISK".

ANALYSIS SUMMARY:

1. TRANSACTION RISK ANALYSIS:
{transaction_risk}

2. CUSTOMER HISTORY ANALYSIS:
{customer_history}

3. POLICY COMPLIANCE CHECK:
{policy_compliance}

WORKER ASSESSMENTS:
- Transaction Risk Level: {transaction_risk_level}
- Customer Risk Level: {customer_risk_level}  
- Compliance Violations Found: {len(compliance_violations)}

FINAL RISK DETERMINATION CRITERIA:

1. AGGREGATE RISK ASSESSMENT:
   - Consider all worker findings together
   - Evaluate cumulative risk across transaction, customer, and compliance dimensions
   - Apply AML best practices for precious metals trading

2. REGULATORY COMPLIANCE:
   - Assess if transaction meets regulatory thresholds for enhanced scrutiny
   - Consider if Enhanced Due Diligence (EDD) is warranted under AML regulations
   - Evaluate if transaction patterns suggest money laundering or sanctions evasion

3. OVERALL RISK PROFILE:
   CRITICAL: Consider BOTH customer risk level AND transaction risk level together:
   
   - LOW RISK if: Low-risk customer + transaction within normal patterns (minor limit violations acceptable for established low-risk customers)
   - LOW RISK if: Customer risk level is LOW AND transaction risk level is LOW/UNKNOWN (no significant suspicious activity)
   - HIGH RISK if: High-risk customer profile (PEPs, sanctions matches, adverse media)
   - HIGH RISK if: Significant compliance violations (major limit breaches, suspicious patterns, cross-border issues)
   - HIGH RISK if: Transaction shows money laundering indicators or sanctions evasion patterns
   
   BALANCE: A low-risk customer with a low-risk transaction should generally result in LOW overall risk, even with minor administrative violations

Based on your comprehensive assessment, return ONLY:
- "LOW RISK" - if transaction can proceed without Enhanced Due Diligence
- "HIGH RISK" - if Enhanced Due Diligence (EDD) is required

FINAL DECISION:"""

            try:
                # Use Claude Sonnet 4 for final risk determination
                from langchain_anthropic import ChatAnthropic
                from langchain_core.messages import SystemMessage, HumanMessage
                
                final_risk_llm = ChatAnthropic(
                    model="claude-sonnet-4-20250514",
                    temperature=0.1,  # Low temperature for consistent decisions
                    max_tokens=1000
                )
                
                logger.info("🧠 Invoking Claude Sonnet 4 for final risk determination...")
                
                llm_response = await final_risk_llm.ainvoke([
                    SystemMessage(content="You are a senior compliance officer specializing in AML risk assessment for precious metals transactions."),
                    HumanMessage(content=final_risk_prompt)
                ])
                
                llm_final_decision = llm_response.content.strip().upper()
                logger.info(f"🎯 LLM Final Risk Decision: {llm_final_decision}")
                
                # Extract final risk level from LLM response
                if "HIGH RISK" in llm_final_decision:
                    final_risk_level = "HIGH"
                    recommendation = "edd_required"
                    risk_reasoning = "LLM determined HIGH risk based on comprehensive analysis"
                elif "LOW RISK" in llm_final_decision:
                    final_risk_level = "LOW"
                    recommendation = "pass"
                    risk_reasoning = "LLM determined LOW risk based on comprehensive analysis"
                else:
                    # NO FALLBACKS - raise error for unclear responses
                    raise ValueError(f"LLM returned unclear final risk assessment: {llm_final_decision}. Expected 'LOW RISK' or 'HIGH RISK'.")
                
            except Exception as llm_error:
                logger.error(f"LLM final risk assessment failed: {llm_error}")
                # NO FALLBACKS - let the error propagate
                raise llm_error
            
            logger.info(f"📊 FINAL RISK ASSESSMENT:")
            logger.info(f"   Final Risk Level: {final_risk_level}")
            logger.info(f"   Recommendation: {recommendation}")
            logger.info(f"   Reasoning: {risk_reasoning}")
            logger.info(f"   Policy Basis: Only HIGH risk triggers Enhanced Due Diligence (EDD)")
            
            analysis_result = {
                "risk_level": final_risk_level,
                "recommendation": recommendation,
                "risk_reasoning": risk_reasoning,
                "transaction_risk_level": transaction_risk_level,
                "customer_risk_level": customer_risk_level,
                "compliance_violations_count": len(compliance_violations),
                "llm_final_decision": llm_final_decision,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"LLM Final risk assessment: {final_risk_level} - {risk_reasoning}"
            
            # LOG WORKER OUTPUT BEFORE RETURN
            logger.info("📤 RISK SCORING ENGINE WORKER OUTPUT:")
            logger.info(f"   Analysis Result: {analysis_result}")
            logger.info(f"   Decision Reasoning: {reasoning}")
            logger.info(f"   Key Return Values:")
            logger.info(f"     - risk_level: {final_risk_level}")
            logger.info(f"     - recommendation: {recommendation}")
            
            return {
                "risk_scoring_results": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"RISK SCORING ENGINE COMPLETE: {reasoning}")]
            }
            
        except Exception as e:
            logger.error(f"Risk scoring failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
    
    async def final_decision_maker_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Make final pass/investigation decision using LLM analysis of all worker results"""
        logger.info("=== WORKER: Final Decision Maker (LLM-Powered) ===")
        
        try:
            # Gather all analysis results for comprehensive LLM decision making
            transaction_risk = state.get("transaction_risk_analysis", {})
            customer_history = state.get("customer_history_analysis", {})
            policy_compliance = state.get("policy_compliance_check", {})
            risk_scoring = state.get("risk_scoring_results", {})
            
            # Extract key context for LLM analysis
            transaction_id = state.get("transaction_id", "unknown")
            compliance_violations = policy_compliance.get("compliance_violations", [])
            risk_level = risk_scoring.get("risk_level", "UNKNOWN")
            total_risk_indicators = risk_scoring.get("total_risk_indicators", 0)
            
            logger.info(f"🧠 Preparing comprehensive final decision analysis for transaction {transaction_id}")
            logger.info(f"   📊 Risk Level: {risk_level}")
            logger.info(f"   🚨 Compliance Violations: {len(compliance_violations)}")
            logger.info(f"   📈 Total Risk Indicators: {total_risk_indicators}")
            
            # Comprehensive LLM decision making prompt
            final_decision_prompt = f"""
You are a senior compliance officer making the final decision on a precious metals transaction after comprehensive analysis.

TRANSACTION ID: {transaction_id}

ANALYSIS SUMMARY:
- Risk Level: {risk_level}
- Total Risk Indicators: {total_risk_indicators}
- Compliance Violations: {compliance_violations}

DETAILED WORKER ANALYSIS:

1. TRANSACTION RISK ANALYSIS:
{transaction_risk}

2. CUSTOMER HISTORY ANALYSIS:  
{customer_history}

3. POLICY COMPLIANCE CHECK:
{policy_compliance}

4. RISK SCORING RESULTS:
{risk_scoring}

Based on this comprehensive analysis, provide your final decision:

1. DECISION: Choose one of:
   - "APPROVE" - Transaction can proceed without further review
   - "INVESTIGATE" - Requires investigation before proceeding
   - "REJECT" - Transaction should be rejected

2. DECISION RATIONALE:
   - What are the key factors driving your decision?
   - Which analysis results were most influential?
   - What specific risks or compliance issues are you addressing?

3. REQUIRED ACTIONS:
   - What immediate actions are needed?
   - What monitoring or documentation requirements apply?
   - What escalation (if any) is required?

4. CONFIDENCE LEVEL:
   - How confident are you in this decision (1-100)?
   - What additional information would increase confidence?

Provide a structured decision with clear regulatory compliance reasoning.
"""
            
            try:
                # Import LLM (Claude 4 Sonnet) for final decision
                from langchain_anthropic import ChatAnthropic
                from langchain_core.messages import SystemMessage, HumanMessage
                
                final_decision_llm = ChatAnthropic(
                    model="claude-sonnet-4-20250514",  # Latest Claude 4 Sonnet model
                    temperature=0.1,  # Low temperature for consistent decisions
                    max_tokens=2000
                )
                
                logger.info("🤖 Invoking Claude 4 Sonnet for final decision analysis...")
                
                final_decision_response = await final_decision_llm.ainvoke([
                    SystemMessage(content="You are a senior compliance officer with expertise in AML/KYC regulations for precious metals trading."),
                    HumanMessage(content=final_decision_prompt)
                ])
                
                llm_decision_analysis = final_decision_response.content
                logger.info(f"🎯 LLM Final Decision Analysis: {llm_decision_analysis[:500]}...")
                
                # Extract decision from LLM response (pattern matching)
                llm_analysis_lower = llm_decision_analysis.lower()
                if "approve" in llm_analysis_lower and "decision" in llm_analysis_lower:
                    final_decision = "pass"
                    decision_reason = "LLM analysis recommends APPROVAL based on comprehensive risk assessment"
                elif "investigate" in llm_analysis_lower and "decision" in llm_analysis_lower:
                    final_decision = "edd_required"  
                    decision_reason = "LLM analysis recommends INVESTIGATION - routing to Enhanced Due Diligence"
                elif "reject" in llm_analysis_lower and "decision" in llm_analysis_lower:
                    final_decision = "edd_required"  # Treat reject as EDD for safety
                    decision_reason = "LLM analysis recommends REJECTION - routing to Enhanced Due Diligence"
                else:
                    # Fallback based on risk scoring if LLM decision unclear
                    recommendation = risk_scoring.get("recommendation", "edd_required")
                    final_decision = "edd_required" if recommendation == "edd_required" else "pass"
                    decision_reason = f"LLM decision unclear - falling back to risk scoring: {recommendation}"
                
            except Exception as llm_error:
                logger.error(f"LLM final decision analysis failed: {llm_error}")
                # Fallback to risk scoring results
                recommendation = risk_scoring.get("recommendation", "edd_required")
                final_decision = "edd_required" if recommendation == "edd_required" else "pass"
                decision_reason = f"LLM unavailable - using risk scoring recommendation: {recommendation}"
                llm_decision_analysis = "LLM analysis unavailable - decision based on risk scoring"
            
            reasoning = f"FINAL DECISION: {final_decision} - {decision_reason}"
            
            logger.info(f"⚖️ Final decision for transaction {transaction_id}: {final_decision}")
            logger.info(f"📋 Decision reasoning: {decision_reason}")
            
            analysis_result = {
                "final_decision": final_decision,
                "decision_reason": decision_reason,
                "risk_level": risk_level,
                "compliance_violations_count": len(compliance_violations),
                "total_risk_indicators": total_risk_indicators,
                "analysis_timestamp": datetime.now().isoformat(),
                # LLM decision analysis for audit trail
                "llm_decision_analysis": llm_decision_analysis,
                "model_used": "claude-sonnet-4-20250514"
            }
            
            # Create the appropriate completion message for master supervisor parsing
            if final_decision == "edd_required":
                completion_message = f"MONITORING SUPERVISOR EDD REQUIRED: {reasoning}"
                workflow_status = "processing"  # More work needed - EDD supervisor required
            else:
                completion_message = f"MONITORING SUPERVISOR TASK COMPLETE: {reasoning}"
                workflow_status = "completed"   # Monitoring workflow can end here
            
            return {
                "final_decision": final_decision,
                "final_decision_analysis": analysis_result,
                "risk_level": risk_level,  # Ensure risk_level propagates to shared state
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "monitoring_supervisor_task_status": "task_complete",
                "workflow_status": workflow_status,
                "messages": (state.get("messages") or []) + [HumanMessage(content=completion_message)]
            }
            
        except Exception as e:
            logger.error(f"Final decision making failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
    

    
    # ==================== WORKFLOW BUILDER ====================
    
    def create_workflow(self) -> StateGraph:
        """Create monitoring supervisor workflow"""
        workflow = StateGraph(MonitoringState)
        
        # Add supervisor node
        workflow.add_node("monitoring_supervisor", self.supervisor_node)
        
        # Add supervisor tools node for LLM routing
        supervisor_tools = ToolNode([assign_monitoring_worker])
        workflow.add_node("supervisor_tools", supervisor_tools)
        
        # Add worker nodes
        workflow.add_node("transaction_risk_analyzer", self.transaction_risk_analyzer_worker)
        workflow.add_node("customer_history_analyzer", self.customer_history_analyzer_worker)
        workflow.add_node("policy_compliance_checker", self.policy_compliance_checker_worker)
        workflow.add_node("risk_scoring_engine", self.risk_scoring_engine_worker)
        workflow.add_node("final_decision_maker", self.final_decision_maker_worker)
        
        # Set entry point
        workflow.set_entry_point("monitoring_supervisor")
        
        # Supervisor routing - uses tools_condition for LLM tool-based routing
        workflow.add_conditional_edges(
            "monitoring_supervisor",
            tools_condition,
            {"tools": "supervisor_tools", END: END}
        )
        
        # Tool routing - routes to appropriate workers based on tool calls
        def route_after_tools(state: MonitoringState) -> str:
            """Route to appropriate worker after tool call following LangGraph best practices"""
            messages = state.get("messages", [])
            if not messages:
                return "final_decision_maker"
                
            # Find the most recent ToolMessage (result of tool execution)
            for message in reversed(messages):
                if hasattr(message, 'content') and isinstance(message.content, str):
                    # Check if this is our tool assignment message
                    if "ASSIGNED to " in message.content:
                        # Extract worker name from tool response
                        for worker in ["transaction_risk_analyzer", "customer_history_analyzer", 
                                      "policy_compliance_checker", "risk_scoring_engine", 
                                      "final_decision_maker"]:
                            if worker in message.content:
                                logger.info(f"🔧 TOOL ROUTING: Directing to {worker} based on tool response")
                                return worker
            
            # Fallback to final decision maker
            logger.info("🔧 TOOL ROUTING: No clear assignment found, routing to final_decision_maker")
            return "final_decision_maker"
        
        # Route from supervisor tools to workers using LangGraph best practice pattern
        workflow.add_conditional_edges(
            "supervisor_tools",
            route_after_tools,
            {
                "transaction_risk_analyzer": "transaction_risk_analyzer",
                "customer_history_analyzer": "customer_history_analyzer",
                "policy_compliance_checker": "policy_compliance_checker",
                "risk_scoring_engine": "risk_scoring_engine", 
                "final_decision_maker": "final_decision_maker"
            }
        )
        
        # All workers route back to supervisor for next phase determination
        workflow.add_edge("transaction_risk_analyzer", "monitoring_supervisor")
        workflow.add_edge("customer_history_analyzer", "monitoring_supervisor")
        workflow.add_edge("policy_compliance_checker", "monitoring_supervisor")
        workflow.add_edge("risk_scoring_engine", "monitoring_supervisor")
        workflow.add_edge("final_decision_maker", END)
        
        return workflow.compile()  # No checkpointer for subgraph - handled at master level
    
    @classmethod
    def create_compiled_subgraph(cls):
        """Create compiled subgraph for master workflow integration"""
        supervisor = cls()
        return supervisor.create_workflow()
    
    # ==================== MAIN ENTRY POINT ====================
    
    async def process_monitoring(self, transaction_id: str, customer_id: str = "", customer_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Main entry point for transaction monitoring"""
        logger.info(f"=== MONITORING SUPERVISOR: Processing transaction {transaction_id} ===")
        
        # Create workflow
        workflow = self.create_workflow()
        
        # Initialize state
        initial_state = MonitoringState(
            messages=[HumanMessage(content=f"Processing transaction monitoring for {transaction_id}")],
            customer_id=customer_id or "",
            request_type="monitoring",
            transaction_id=transaction_id,
            transaction_data=customer_data or {},
            transaction_risk_analysis={},
            customer_history_analysis={},
            policy_compliance_check={},
            risk_scoring_results={},
            final_decision="pending",
            decision_reasoning=[],
            monitoring_supervisor_task_status="processing",
            assigned_worker=None,
            workflow_status="in_progress"
        )
        
        try:
            # Execute workflow
            result = await workflow.ainvoke(initial_state)
            
            logger.info(f"Monitoring supervisor completed: {result.get('final_decision', 'unknown')}")
            
            return {
                "transaction_id": transaction_id,
                "decision": result.get("final_decision", "edd_required"),
                "risk_level": result.get("risk_scoring_results", {}).get("risk_level"),
                "reasoning": result.get("decision_reasoning", []),
                "monitoring_supervisor_task_status": result.get("monitoring_supervisor_task_status", "task_complete"),
                "analysis_details": {
                    "transaction_risk": result.get("transaction_risk_analysis", {}),
                    "customer_history": result.get("customer_history_analysis", {}),
                    "policy_compliance": result.get("policy_compliance_check", {}),
                    "risk_scoring": result.get("risk_scoring_results", {})
                }
            }
            
        except Exception as e:
            logger.error(f"Monitoring supervisor failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e

# ==================== FACTORY FUNCTION ====================

def create_simple_monitoring_supervisor():
    """Factory function to create monitoring supervisor"""
    return SimpleMonitoringSupervisor()

def create_simple_monitoring_graph():
    """Factory function to create monitoring supervisor compiled graph"""
    return SimpleMonitoringSupervisor.create_compiled_subgraph()

# ==================== TESTING ====================

async def test_monitoring_supervisor():
    """Test the monitoring supervisor"""
    logger.info("🧪 Testing Simple Monitoring Supervisor")
    
    supervisor = create_simple_monitoring_supervisor()
    
    # Test transaction
    result = await supervisor.process_monitoring(
        transaction_id="test_txn_001",
        customer_id="test_customer_123"
    )
    
    print("=== MONITORING SUPERVISOR TEST RESULTS ===")
    print(f"Transaction ID: {result['transaction_id']}")
    print(f"Decision: {result['decision']}")
    print(f"Risk Level: {result.get('risk_level', 'Unknown')}")
    print(f"Task Status: {result['monitoring_supervisor_task_status']}")
    print(f"Reasoning: {result['reasoning']}")
    
    return result

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_monitoring_supervisor())