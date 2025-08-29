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
    
    # TRANSACTION CONTEXT
    transaction_id: str
    transaction_data: Dict[str, Any]
    
    # WORKER RESULTS
    transaction_risk_analysis: Dict[str, Any]
    customer_history_analysis: Dict[str, Any] 
    policy_compliance_check: Dict[str, Any]
    risk_scoring_results: Dict[str, Any]
    
    # DECISION RESULTS
    final_decision: str  # "pass" or "investigation_required"
    decision_reasoning: List[str]
    risk_level: str  # "LOW", "MEDIUM", "HIGH" - shared with master state
    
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

# ==================== MOCK SERVICES ====================

class MockMonitoringDatabase:
    """Mock database service for transaction monitoring"""
    
    async def get_transaction_details(self, transaction_id: str) -> Dict[str, Any]:
        return {
            "transaction_id": transaction_id,
            "customer_id": "customer_123",
            "amount": 5000.00,
            "currency": "GBP",
            "transaction_type": "transfer",
            "timestamp": "2024-01-15T10:30:00",
            "country_code": "GB",
            "payment_method": "bank_transfer",
            "counterparty_id": "cp_456",
            "counterparty_name": "ABC Limited"
        }
    
    async def get_customer_profile(self, customer_id: str) -> CustomerProfile:
        from .kyc_state_schemas import CustomerType
        return CustomerProfile(
            customer_id=customer_id,
            customer_type=CustomerType.INDIVIDUAL,
            risk_category=RiskLevel.MEDIUM,
            kyc_status="approved",
            country_code="GB",
            pep_status=False,
            is_pep=False,
            risk_factors=["new_customer"]
        )
    
    async def get_customer_transactions(self, customer_id: str, start_time=None, end_time=None) -> List[Dict[str, Any]]:
        return [
            {
                "transaction_id": f"txn_{i}", 
                "amount": 1000 + i*100, 
                "timestamp": "2024-01-15T10:30:00", 
                "country_code": "GB", 
                "counterparty_id": f"cp_{i}", 
                "counterparty_name": f"Company {i}"
            }
            for i in range(10)
        ]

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
        
        # Mock service for now - will be replaced with real services
        self.database_service = MockMonitoringDatabase()
        
        # Search service for policy compliance
        self.search_util = ElasticAndNeoSearch(
            elasticsearch_index="kyc_knowledge_base",
            neo4j_domain_config={
                'name': 'kyc_compliance',
                'entity_types': ['policy', 'regulation', 'requirement'],
                'relationship_types': ['APPLIES_TO', 'REQUIRES', 'REFERENCES']
            }
        )
        
        # Monitoring thresholds
        self.thresholds = {
            "high_amount": 10000,    # £10k+ requires enhanced monitoring
            "velocity_multiplier": 10.0,  # 10x normal velocity is suspicious (was 3.0 - too sensitive)
            "high_risk_indicators": 3,   # 3+ risk indicators = HIGH
            "medium_risk_indicators": 1  # 1-2 risk indicators = MEDIUM, 0 = LOW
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
            
            return {
                "monitoring_supervisor_task_status": "task_complete",
                "workflow_status": "completed",
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"MONITORING SUPERVISOR COMPLETE: Decision {state.get('final_decision')}")]
            }
        
        # Check if we need to load transaction data first
        if not state.get("transaction_data") or not state.get("customer_id"):
            logger.info("🔄 PHASE: Data Loading & Initialization - Loading transaction data...")
            try:
                # Use the transaction_id from state or fallback to customer_id as transaction reference
                txn_id = transaction_id if transaction_id != "unknown" else f"txn_{state.get('customer_id', 'unknown')}"
                transaction = await self.database_service.get_transaction_details(txn_id)
                logger.info(f"✅ PHASE COMPLETE: Data Loading - Transaction data loaded for {txn_id}")
                return {
                    "transaction_data": transaction,
                    "customer_id": transaction.get("customer_id", state.get("customer_id", "")),
                    "messages": (state.get("messages") or []) + [HumanMessage(content=f"Transaction data loaded for {txn_id} - ready for monitoring analysis")]
                }
            except Exception as e:
                logger.error(f"❌ PHASE FAILED: Data Loading - {e}")
                # NO FALLBACKS - let error propagate
                raise e
        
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
            
            # Get qualitative risk level from risk scoring - NO FALLBACK
            final_risk_level = risk_scoring.get("risk_level")
            
            # Make final decision based on qualitative risk assessment
            if final_risk_level == "HIGH" or final_risk_level == "CRITICAL":
                final_decision = "investigation_required"
                decision_reason = f"{final_risk_level} risk level requires investigation"
            elif any("error" in analysis for analysis in [transaction_risk, customer_history, policy_compliance, risk_scoring] if analysis):
                final_decision = "investigation_required"
                decision_reason = "System errors during analysis require manual review"
            elif final_risk_level == "MEDIUM":
                final_decision = "investigation_required"
                decision_reason = f"{final_risk_level} risk level requires investigation"
            else:
                final_decision = "pass"
                decision_reason = f"{final_risk_level} risk level allows transaction to proceed"
            
            reasoning = f"SUPERVISOR FINAL DECISION: {final_decision} - {decision_reason}"
            
            logger.info(f"✅ SUPERVISOR DECISION: {final_decision} for transaction {state['transaction_id']}")
            logger.info(f"📊 FINAL STATUS: 6/6 phases completed (100%)")
            
            return {
                "final_decision": final_decision,
                "risk_level": final_risk_level,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "monitoring_supervisor_task_status": "task_complete",
                "workflow_status": "completed",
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
        """Analyze individual transaction for risk flags with handoff tracking"""
        logger.info("=== WORKER: Transaction Risk Analyzer ===")
        
        # Log handoff context from supervisor
        transaction_id = state.get("transaction_id", "unknown")
        checklist = self._generate_monitoring_checklist(state)
        logger.info(f"🔄 HANDOFF RECEIVED: Transaction Risk Analysis for {transaction_id}")
        logger.info(f"📊 CHECKLIST CONTEXT: Phase 1/6 - Analyzing individual transaction risk patterns")
        logger.info(f"🎯 WORKER OBJECTIVE: {checklist['phases']['transaction_risk']['description']}")
        
        try:
            transaction = state.get("transaction_data", {})
            risk_indicators = []
            
            # Policy-based risk indicator assessment
            amount = float(transaction.get("amount", 0))
            payment_method = transaction.get("payment_method", "")
            country_code = transaction.get("country_code", "GB")
            timestamp_str = transaction.get("timestamp", datetime.now().isoformat())
            
            # Check against policy-defined risk indicators
            if amount > self.thresholds["high_amount"]:
                risk_indicators.append("high_amount_transaction")
            
            if payment_method in ["cash", "cryptocurrency", "money_transfer"]:
                risk_indicators.append("high_risk_payment_method")
            
            high_risk_countries = ["AF", "IR", "KP", "SY", "RU", "BY"]
            if country_code in high_risk_countries:
                risk_indicators.append("high_risk_jurisdiction")
            
            try:
                timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                if timestamp.hour < 6 or timestamp.hour > 23:
                    risk_indicators.append("unusual_time")
            except:
                logger.warning("Could not parse timestamp for time-based risk analysis")
            
            # Determine qualitative risk level from policy context
            indicator_count = len(risk_indicators)
            if indicator_count >= self.thresholds["high_risk_indicators"]:
                risk_level = "HIGH"
            elif indicator_count >= self.thresholds["medium_risk_indicators"]:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
            
            analysis_result = {
                "risk_indicators": risk_indicators,
                "risk_level": risk_level,
                "amount": amount,
                "payment_method": payment_method,
                "country_code": country_code,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"Transaction risk analysis: {len(risk_indicators)} risk indicators, risk level: {risk_level}"
            
            # Log completion with handoff context
            logger.info(f"✅ WORKER COMPLETE: Transaction Risk Analysis finished - {len(risk_indicators)} indicators, risk level: {risk_level}")
            logger.info(f"🔄 HANDOFF BACK: Returning to supervisor with transaction analysis results")
            
            # LOG WORKER OUTPUT BEFORE RETURN
            logger.info("📤 TRANSACTION RISK ANALYZER WORKER OUTPUT:")
            logger.info(f"   Analysis Result: {analysis_result}")
            logger.info(f"   Decision Reasoning: {reasoning}")
            logger.info(f"   Key Return Values:")
            logger.info(f"     - risk_level: {risk_level}")
            logger.info(f"     - risk_indicators: {risk_indicators} (count: {len(risk_indicators)})")
            
            return {
                "transaction_risk_analysis": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"TRANSACTION RISK ANALYZER COMPLETE: {reasoning}")]
            }
            
        except Exception as e:
            logger.error(f"Transaction risk analysis failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
    
    async def customer_history_analyzer_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Analyze customer transaction patterns and velocity"""
        logger.info("=== WORKER: Customer History Analyzer ===")
        
        try:
            customer_id = state.get("customer_id", "")
            current_amount = float(state.get("transaction_data", {}).get("amount", 0))
            
            # Get recent transactions
            recent_transactions = await self.database_service.get_customer_transactions(
                customer_id,
                start_time=datetime.now() - timedelta(days=30),
                end_time=datetime.now()
            )
            
            # Calculate baseline metrics
            if recent_transactions:
                avg_amount = sum(float(t["amount"]) for t in recent_transactions) / len(recent_transactions)
                transaction_count = len(recent_transactions)
            else:
                avg_amount = 1000.0
                transaction_count = 0
            
            # Qualitative customer history analysis (no numerical scoring)
            velocity_indicators = []
            
            # Only flag truly suspicious patterns - no normal business activity
            # For a qualitative system, we only care about clear policy violations
            
            # Extremely high frequency (potential money laundering)
            if transaction_count > 100:  # Much higher threshold
                velocity_indicators.append("extremely_high_frequency")
            
            # Potential structuring (only if clear pattern)
            structuring_score = await self._detect_structuring_pattern(recent_transactions)
            if structuring_score > 0.7:  # Higher threshold - only clear structuring
                velocity_indicators.append("clear_structuring_pattern")
            
            analysis_result = {
                "recent_transaction_count": transaction_count,
                "average_amount": avg_amount,
                "velocity_indicators": velocity_indicators,
                "structuring_score": structuring_score,
                "analysis_timestamp": datetime.now().isoformat(),
                "analysis_type": "qualitative_only"
            }
            
            reasoning = f"Customer history analysis: {len(velocity_indicators)} suspicious patterns found: {velocity_indicators}"
            
            # LOG WORKER OUTPUT BEFORE RETURN
            logger.info("📤 CUSTOMER HISTORY ANALYZER WORKER OUTPUT:")
            logger.info(f"   Analysis Result: {analysis_result}")
            logger.info(f"   Decision Reasoning: {reasoning}")
            logger.info(f"   Key Return Values:")
            logger.info(f"     - velocity_indicators: {velocity_indicators} (count: {len(velocity_indicators)})")
            logger.info(f"     - transaction_count: {transaction_count}")
            logger.info(f"     - analysis_type: {analysis_result['analysis_type']}")
            
            return {
                "customer_history_analysis": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"CUSTOMER HISTORY ANALYZER COMPLETE: {reasoning}")]
            }
            
        except Exception as e:
            logger.error(f"Customer history analysis failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
    
    async def policy_compliance_checker_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Check transaction against KYC policies and limits"""
        logger.info("=== WORKER: Policy Compliance Checker ===")
        
        try:
            customer_id = state.get("customer_id", "")
            transaction_amount = float(state.get("transaction_data", {}).get("amount", 0))
            
            # Get customer profile
            customer_profile = await self.database_service.get_customer_profile(customer_id)
            
            # Policy compliance check using search utility
            policy_query = f"transaction limit compliance customer risk {customer_profile.risk_category.value} amount {transaction_amount}"
            
            try:
                # Search for relevant policies using correct method
                search_results = await self.search_util.db_search(
                    query=policy_query,
                    limit=5,
                    search_mode="term",
                    agent_type="kyc_compliance"
                )
                policy_guidance = search_results.get("summary", "No specific policy guidance found")
            except Exception as search_error:
                logger.warning(f"Policy search failed: {search_error}")
                policy_guidance = "Policy search unavailable - using standard limits"
            
            # Compliance analysis
            compliance_violations = []
            compliance_risk = 0
            
            # Standard limits check
            approved_limit = 50000  # Would come from actual KYC data
            if transaction_amount > approved_limit:
                compliance_violations.append("exceeds_approved_limit")
                compliance_risk += 40
            
            # Risk-based limits
            if customer_profile.risk_category == RiskLevel.HIGH and transaction_amount > 25000:
                compliance_violations.append("high_risk_customer_large_transaction")
                compliance_risk += 30
            
            # PEP compliance
            if customer_profile.is_pep and transaction_amount > 10000:
                compliance_violations.append("pep_large_transaction")
                compliance_risk += 35
            
            # Cross-border compliance
            country_code = state.get("transaction_data", {}).get("country_code", "GB")
            if country_code != "GB" and transaction_amount > 15000:
                compliance_violations.append("cross_border_high_value")
                compliance_risk += 25
            
            analysis_result = {
                "compliance_violations": compliance_violations,
                "compliance_risk_score": compliance_risk,
                "approved_limit": approved_limit,
                "customer_risk_level": customer_profile.risk_category.value,
                "pep_status": customer_profile.is_pep,
                "policy_guidance": policy_guidance,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"Policy compliance check: {len(compliance_violations)} violations, risk: {compliance_risk}"
            
            # LOG WORKER OUTPUT BEFORE RETURN
            logger.info("📤 POLICY COMPLIANCE CHECKER WORKER OUTPUT:")
            logger.info(f"   Analysis Result: {analysis_result}")
            logger.info(f"   Decision Reasoning: {reasoning}")
            logger.info(f"   Key Return Values:")
            logger.info(f"     - compliance_violations: {compliance_violations} (count: {len(compliance_violations)})")
            logger.info(f"     - compliance_risk_score: {compliance_risk}")
            logger.info(f"     - customer_risk_level: {customer_profile.risk_category.value if 'customer_profile' in locals() else 'N/A'}")
            
            return {
                "policy_compliance_check": analysis_result,
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"POLICY COMPLIANCE CHECKER COMPLETE: {reasoning}")]
            }
            
        except Exception as e:
            logger.error(f"Policy compliance check failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
    
    async def risk_scoring_engine_worker(self, state: MonitoringState) -> Dict[str, Any]:
        """Aggregate all risk scores and provide final assessment"""
        logger.info("=== WORKER: Risk Scoring Engine ===")
        
        try:
            # Extract qualitative risk levels from policy-based worker results - NO FALLBACKS
            transaction_risk_analysis = state.get("transaction_risk_analysis", {})
            customer_history_analysis = state.get("customer_history_analysis", {})
            policy_compliance_check = state.get("policy_compliance_check", {})
            
            transaction_risk_level = transaction_risk_analysis.get("risk_level")
            customer_history_indicators = customer_history_analysis.get("velocity_indicators", [])
            compliance_violations = policy_compliance_check.get("compliance_violations", [])
            
            # DETAILED LOGGING: Show exactly what each worker returned
            logger.info("🔍 DETAILED WORKER RESULTS ANALYSIS:")
            logger.info(f"   📊 Transaction Risk Analysis: {transaction_risk_analysis}")
            logger.info(f"   📈 Customer History Analysis: {customer_history_analysis}")
            logger.info(f"   📋 Policy Compliance Check: {policy_compliance_check}")
            logger.info(f"")
            logger.info(f"   🎯 EXTRACTED VALUES:")
            logger.info(f"      Transaction Risk Level: {transaction_risk_level}")
            logger.info(f"      Customer History Indicators: {customer_history_indicators} (count: {len(customer_history_indicators)})")
            logger.info(f"      Compliance Violations: {compliance_violations} (count: {len(compliance_violations)})")
            
            # Search for risk matrix policies to determine decision thresholds
            logger.info("🔍 Searching for risk assessment matrix policies...")
            search_results = await self.search_util.db_search(
                query="risk assessment matrix LOW MEDIUM HIGH investigation pass decision thresholds",
                limit=3
            )
            
            # Aggregate risk levels using highest-risk-wins logic
            risk_levels = [transaction_risk_level] if transaction_risk_level else []
            logger.info(f"   🎯 RISK AGGREGATION LOGIC:")
            logger.info(f"      Starting with transaction risk: {risk_levels}")
            
            # Add customer history risk only if there are actual indicators
            if len(customer_history_indicators) > 0:
                risk_levels.append("MEDIUM")
                logger.info(f"      Added MEDIUM risk due to {len(customer_history_indicators)} customer history indicators: {customer_history_indicators}")
            else:
                logger.info(f"      No customer history indicators - no risk escalation")
            
            # Add compliance risk only if there are actual violations
            if len(compliance_violations) > 0:
                risk_levels.append("HIGH")
                logger.info(f"      Added HIGH risk due to {len(compliance_violations)} compliance violations: {compliance_violations}")
            else:
                logger.info(f"      No compliance violations - no risk escalation")
            
            # Determine overall risk level (highest wins)
            if "HIGH" in risk_levels:
                risk_level = "HIGH"
            elif "MEDIUM" in risk_levels:
                risk_level = "MEDIUM"
            else:
                risk_level = "LOW"
            
            # Use policy-based decision matrix: Only HIGH risk requires investigation
            if risk_level == "HIGH":
                recommendation = "investigation_required"
            else:
                recommendation = "pass"
            
            logger.info(f"📊 POLICY-BASED RISK ASSESSMENT:")
            logger.info(f"   Risk Levels Found: {risk_levels}")
            logger.info(f"   Final Risk Level: {risk_level}")
            logger.info(f"   Recommendation: {recommendation}")
            logger.info(f"   Policy Basis: Only HIGH risk triggers investigation")
            
            analysis_result = {
                "risk_level": risk_level,
                "recommendation": recommendation,
                "component_assessments": {
                    "transaction_risk_level": transaction_risk_level,
                    "customer_history_indicators": len(customer_history_indicators),
                    "compliance_violations": len(compliance_violations)
                },
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            reasoning = f"Risk scoring: {risk_level} risk level, recommendation: {recommendation}"
            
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
        """Make final pass/investigation decision based on analysis"""
        logger.info("=== WORKER: Final Decision Maker ===")
        
        try:
            # Get qualitative recommendation from risk scoring - NO FALLBACKS  
            risk_results = state.get("risk_scoring_results", {})
            recommendation = risk_results.get("recommendation")
            final_risk_level = risk_results.get("risk_level")
            
            # Final decision logic based on qualitative assessment - NO FALLBACKS
            if recommendation == "investigation_required":
                final_decision = "investigation_required"
                decision_reason = f"{final_risk_level} risk level requires investigation"
            elif recommendation == "pass":
                final_decision = "pass"
                decision_reason = f"{final_risk_level} risk level allows transaction to proceed"
            else:
                # NO FALLBACKS - if recommendation is missing/invalid, raise error
                raise ValueError(f"Invalid recommendation from risk scoring: {recommendation}")
            
            reasoning = f"FINAL DECISION: {final_decision} - {decision_reason}"
            
            logger.info(f"Final decision for transaction {state['transaction_id']}: {final_decision}")
            
            return {
                "final_decision": final_decision,
                "risk_level": final_risk_level,  # Ensure risk_level propagates to shared state
                "decision_reasoning": (state.get("decision_reasoning") or []) + [reasoning],
                "monitoring_supervisor_task_status": "task_complete",
                "workflow_status": "completed",
                "messages": (state.get("messages") or []) + [HumanMessage(content=f"FINAL DECISION MAKER COMPLETE: {reasoning}")]
            }
            
        except Exception as e:
            logger.error(f"Final decision making failed: {e}")
            # NO FALLBACKS - let error propagate
            raise e
    
    # ==================== HELPER METHODS ====================
    
    async def _detect_structuring_pattern(self, transactions: List[Dict[str, Any]]) -> float:
        """Detect structuring patterns (transactions just below reporting thresholds)"""
        if len(transactions) < 3:
            return 0.0
        
        threshold = 10000  # UK reporting threshold
        near_threshold_count = 0
        
        for transaction in transactions:
            amount = float(transaction["amount"])
            if threshold * 0.9 <= amount < threshold * 0.99:
                near_threshold_count += 1
        
        return near_threshold_count / len(transactions)
    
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
                "decision": result.get("final_decision", "investigation_required"),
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
    print(f"Risk Score: {result['risk_score']}")
    print(f"Task Status: {result['monitoring_supervisor_task_status']}")
    print(f"Reasoning: {result['reasoning']}")
    
    return result

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_monitoring_supervisor())