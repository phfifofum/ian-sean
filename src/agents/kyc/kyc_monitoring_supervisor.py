"""
KYC Monitoring Supervisor Agent - Swarm Coordinator

This supervisor coordinates a swarm of specialist worker agents for transaction monitoring:
- Routes work to specialist worker nodes (Transaction Analyzer, History Analyzer, Policy Checker, Risk Scorer)
- Coordinates swarm execution using LangGraph swarm functionality
- Makes final pass/investigation decisions based on swarm findings
- Integrates with PostgreSQL customer data, Elasticsearch and Neo4j policy retrieval
- Ensures transaction compliance against original KYC onboarding limits
"""

from typing import Dict, Any, List, Optional, Tuple, Annotated, TypedDict
from datetime import datetime, timedelta
import asyncio
import logging
from enum import Enum
from dataclasses import dataclass
from decimal import Decimal

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from operator import add

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, RequestType, AgentDecision,
    CustomerProfile, RiskLevel, AlertType, MonitoringTrigger
)

# Enhanced state for swarm coordination using TypedDict for LangGraph compatibility
class MonitoringSwarmState(TypedDict):
    """State shared across the monitoring swarm with proper annotations for LangGraph"""
    # Transaction context
    transaction_id: str
    customer_id: str
    transaction_data: Dict[str, Any]
    
    # Swarm worker results (annotated for proper state management)
    transaction_risk_analysis: Annotated[Dict[str, Any], add]
    customer_history_analysis: Annotated[Dict[str, Any], add] 
    policy_compliance_check: Annotated[Dict[str, Any], add]
    risk_scoring_results: Annotated[Dict[str, Any], add]
    
    # Final supervisor decision
    final_decision: str  # "pass" or "investigation_required" 
    decision_reasoning: Annotated[List[str], add]
    risk_score: float
    
    # Control flow
    next_worker: str
    workflow_status: str

# Mock services for now - will be replaced with actual implementations
class MockKYCDatabaseService:
    async def get_transaction_details(self, transaction_id: str):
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
    
    async def get_customer_profile(self, customer_id: str):
        return CustomerProfile(
            customer_id=customer_id,
            customer_type="individual",
            risk_level=RiskLevel.MEDIUM,
            country_code="GB",
            pep_status=False,
            risk_factors=["new_customer"]
        )
    
    async def get_customer_transactions(self, customer_id: str, start_time=None, end_time=None):
        # Return mock transaction history
        return [
            {"transaction_id": f"txn_{i}", "amount": 1000 + i*100, "timestamp": "2024-01-15T10:30:00", 
             "country_code": "GB", "counterparty_id": f"cp_{i}", "counterparty_name": f"Company {i}"}
            for i in range(10)
        ]
    
    async def get_customer_behavior_profile(self, customer_id: str):
        return None  # Will trigger creation of new profile
    
    async def update_customer_behavior_profile(self, customer_id: str, profile_data):
        print(f"Mock: Updated behavior profile for {customer_id}")
    
    async def create_monitoring_alert(self, alert_data):
        print(f"Mock: Created monitoring alert for customer {alert_data.get('customer_id')}")
    
    async def block_customer_account(self, customer_id: str, reason: str, block_type: str, duration_hours: int):
        return {"blocked": True, "block_id": "block_123", "expires_at": "2024-01-16T10:30:00"}

class MockKYCHITLService:
    async def create_approval_request(self, **kwargs):
        return {"request_id": "hitl_monitoring_001"}

logger = logging.getLogger(__name__)

class MonitoringAlertLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TransactionPattern(str, Enum):
    STRUCTURING = "structuring"
    VELOCITY_SPIKE = "velocity_spike"
    UNUSUAL_AMOUNT = "unusual_amount"
    CROSS_BORDER_RISK = "cross_border_risk"
    TIME_PATTERN_ANOMALY = "time_pattern_anomaly"
    COUNTERPARTY_RISK = "counterparty_risk"
    DORMANT_REACTIVATION = "dormant_reactivation"
    ROUND_AMOUNT_PATTERN = "round_amount_pattern"
    GEOGRAPHIC_ANOMALY = "geographic_anomaly"
    PAYMENT_METHOD_RISK = "payment_method_risk"

class MonitoringAction(str, Enum):
    CONTINUE_MONITORING = "continue_monitoring"
    GENERATE_ALERT = "generate_alert"
    BLOCK_ACCOUNT = "block_account"
    RESTRICT_TRANSACTIONS = "restrict_transactions"
    TRIGGER_INVESTIGATION = "trigger_investigation"
    CUSTOMER_INQUIRY = "customer_inquiry"
    ESCALATE_TO_HUMAN = "escalate_to_human"
    FILE_SAR = "file_sar"

@dataclass
class TransactionAnalysis:
    transaction_id: str
    customer_id: str
    amount: Decimal
    currency: str
    transaction_type: str
    timestamp: datetime
    risk_indicators: List[str]
    pattern_matches: List[TransactionPattern]
    risk_score: float
    velocity_analysis: Dict[str, Any]
    threshold_breaches: List[str]
    geographic_risk: Dict[str, Any]
    counterparty_analysis: Dict[str, Any]
    
class VelocityMetrics(BaseModel):
    """Velocity monitoring metrics for different time windows"""
    hourly_count: int = 0
    hourly_volume: Decimal = Decimal('0')
    daily_count: int = 0
    daily_volume: Decimal = Decimal('0')
    weekly_count: int = 0
    weekly_volume: Decimal = Decimal('0')
    monthly_count: int = 0
    monthly_volume: Decimal = Decimal('0')
    
    # Comparison with historical baselines
    hourly_deviation: float = 0.0
    daily_deviation: float = 0.0
    weekly_deviation: float = 0.0
    monthly_deviation: float = 0.0

class SuspiciousActivityAlert(BaseModel):
    """Suspicious activity alert details"""
    alert_id: str = Field(default_factory=lambda: f"ALERT_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    customer_id: str
    alert_level: MonitoringAlertLevel
    alert_type: AlertType
    patterns_detected: List[TransactionPattern] = Field(default_factory=list)
    risk_score: float
    transaction_ids: List[str] = Field(default_factory=list)
    evidence: Dict[str, Any] = Field(default_factory=dict)
    recommended_action: MonitoringAction
    reasoning: List[str] = Field(default_factory=list)
    requires_immediate_action: bool = False
    investigation_required: bool = False
    sar_recommended: bool = False
    customer_contact_required: bool = False
    
    created_at: datetime = Field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    resolution_status: str = "pending"

class CustomerBehaviorProfile(BaseModel):
    """Customer's behavioral baseline for anomaly detection"""
    customer_id: str
    average_transaction_amount: Decimal
    typical_transaction_frequency: float
    common_transaction_types: List[str] = Field(default_factory=list)
    typical_counterparties: List[str] = Field(default_factory=list)
    common_geographic_locations: List[str] = Field(default_factory=list)
    preferred_payment_methods: List[str] = Field(default_factory=list)
    active_hours_pattern: Dict[str, float] = Field(default_factory=dict)
    seasonal_patterns: Dict[str, Any] = Field(default_factory=dict)
    risk_tolerance: RiskLevel = RiskLevel.LOW
    
    # Updated with each analysis
    last_updated: datetime = Field(default_factory=datetime.now)
    confidence_score: float = 0.5
    sample_size: int = 0

class MonitoringSupervisorAgent:
    """
    KYC Monitoring Supervisor Agent - Swarm Coordinator
    
    Architecture: Supervisor + Swarm Pattern
    - Coordinates specialist worker agents for transaction monitoring
    - Routes work based on transaction characteristics and customer profile
    - Makes final pass/investigation decisions based on swarm analysis
    - Integrates with real PostgreSQL, Elasticsearch, and Neo4j services
    
    Worker Swarm:
    1. Transaction Risk Analyzer - Individual transaction risk flags
    2. Customer History Analyzer - Historical patterns and velocity analysis
    3. Policy Compliance Checker - KYC limits and regulatory compliance
    4. Risk Scoring Engine - Aggregated risk scoring and final assessment
    """
    
    def __init__(self):
        self.llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.1,
            max_tokens=4000
        )
        
        # Service integrations (using mocks for now)
        self.database_service = MockKYCDatabaseService()
        self.hitl_service = MockKYCHITLService()
        
        # Monitoring thresholds and rules
        self.monitoring_thresholds = {
            "velocity_multiplier": 3.0,  # Alert when velocity exceeds 3x normal
            "amount_deviation": 5.0,     # Alert when amount exceeds 5x normal
            "frequency_spike": 2.5,      # Alert when frequency exceeds 2.5x normal
            "risk_score_threshold": 70,  # Alert when risk score exceeds 70
            "critical_threshold": 90,    # Block account when risk exceeds 90
            "structuring_pattern": 0.1,  # Structuring detection threshold
            "cross_border_limit": 10000, # Enhanced monitoring for cross-border > £10k
        }
        
        # Suspicious patterns configuration
        self.pattern_definitions = {
            TransactionPattern.STRUCTURING: {
                "description": "Multiple transactions just below reporting thresholds",
                "detection_logic": "amounts_near_threshold",
                "risk_weight": 25
            },
            TransactionPattern.VELOCITY_SPIKE: {
                "description": "Unusual increase in transaction frequency",
                "detection_logic": "frequency_analysis", 
                "risk_weight": 15
            },
            TransactionPattern.UNUSUAL_AMOUNT: {
                "description": "Transaction amounts significantly different from baseline",
                "detection_logic": "amount_deviation",
                "risk_weight": 20
            },
            TransactionPattern.CROSS_BORDER_RISK: {
                "description": "High-risk international transactions",
                "detection_logic": "geographic_risk",
                "risk_weight": 30
            },
            TransactionPattern.ROUND_AMOUNT_PATTERN: {
                "description": "Suspicious round number patterns",
                "detection_logic": "round_amounts",
                "risk_weight": 10
            }
        }
        
        # Build LangGraph swarm workflow
        self.workflow = self._build_swarm_workflow()
    
    def _build_swarm_workflow(self) -> StateGraph:
        """Build the swarm coordination workflow using LangGraph"""
        workflow = StateGraph(MonitoringSwarmState)
        
        # Supervisor coordination nodes
        workflow.add_node("supervisor", self._supervisor_coordinator)
        
        # Specialist worker nodes
        workflow.add_node("transaction_risk_analyzer", self._transaction_risk_analyzer_worker)
        workflow.add_node("customer_history_analyzer", self._customer_history_analyzer_worker)
        workflow.add_node("policy_compliance_checker", self._policy_compliance_checker_worker)
        workflow.add_node("risk_scoring_engine", self._risk_scoring_engine_worker)
        
        # Final decision node
        workflow.add_node("final_decision_maker", self._final_decision_maker)
        
        # Set entry point
        workflow.set_entry_point("supervisor")
        
        # Supervisor routes to workers based on analysis needs
        workflow.add_conditional_edges(
            "supervisor",
            self._route_to_worker,
            {
                "transaction_risk_analyzer": "transaction_risk_analyzer",
                "customer_history_analyzer": "customer_history_analyzer", 
                "policy_compliance_checker": "policy_compliance_checker",
                "risk_scoring_engine": "risk_scoring_engine",
                "final_decision_maker": "final_decision_maker",
                "END": END
            }
        )
        
        # All workers route back to supervisor for coordination
        workflow.add_edge("transaction_risk_analyzer", "supervisor")
        workflow.add_edge("customer_history_analyzer", "supervisor")
        workflow.add_edge("policy_compliance_checker", "supervisor")
        workflow.add_edge("risk_scoring_engine", "supervisor")
        
        # Final decision ends the workflow
        workflow.add_edge("final_decision_maker", END)
        
        return workflow.compile(checkpointer=MemorySaver())
    
    async def process_transaction_monitoring(self, transaction_id: str) -> Dict[str, Any]:
        """Main entry point for transaction monitoring using swarm coordination"""
        logger.info(f"=== MONITORING SUPERVISOR SWARM: Processing Transaction {transaction_id} ===")
        
        # Initialize swarm state
        initial_state = {
            "transaction_id": transaction_id,
            "customer_id": "",
            "transaction_data": {},
            "transaction_risk_analysis": {},
            "customer_history_analysis": {},
            "policy_compliance_check": {},
            "risk_scoring_results": {},
            "final_decision": "pending",
            "decision_reasoning": [],
            "risk_score": 0.0,
            "next_worker": "",
            "workflow_status": "in_progress"
        }
        
        try:
            # Run through the swarm workflow
            result = await self.workflow.ainvoke(initial_state)
            
            logger.info(f"Transaction monitoring swarm completed: {result['final_decision']}")
            
            # Return structured result for integration
            return {
                "transaction_id": transaction_id,
                "decision": result["final_decision"],
                "risk_score": result["risk_score"],
                "reasoning": result["decision_reasoning"],
                "analysis_details": {
                    "transaction_risk": result["transaction_risk_analysis"],
                    "customer_history": result["customer_history_analysis"],
                    "policy_compliance": result["policy_compliance_check"],
                    "risk_scoring": result["risk_scoring_results"]
                }
            }
            
        except Exception as e:
            logger.error(f"Transaction monitoring swarm failed: {e}")
            return {
                "transaction_id": transaction_id,
                "decision": "investigation_required",
                "risk_score": 100.0,
                "reasoning": [f"System error during monitoring: {str(e)}"],
                "analysis_details": {}
            }
    
    # ========== SUPERVISOR COORDINATION METHODS ==========
    
    async def _supervisor_coordinator(self, state: MonitoringSwarmState) -> MonitoringSwarmState:
        """Central supervisor that coordinates work across the swarm"""
        logger.info(f"=== SUPERVISOR: Coordinating swarm for transaction {state.transaction_id} ===")
        
        # First time through - load transaction data
        if not state.transaction_data:
            try:
                transaction = await self.database_service.get_transaction_details(state.transaction_id)
                state.transaction_data = transaction
                state.customer_id = transaction["customer_id"]
                state.decision_reasoning.append("Supervisor initialized with transaction data")
                # Start with transaction risk analysis
                state.next_worker = "transaction_risk_analyzer"
            except Exception as e:
                logger.error(f"Failed to load transaction data: {e}")
                state.next_worker = "final_decision_maker"
                state.decision_reasoning.append(f"Error loading transaction: {e}")
            return state
        
        # Determine next worker based on completed work
        completed_workers = []
        if state.transaction_risk_analysis:
            completed_workers.append("transaction_risk_analyzer")
        if state.customer_history_analysis:
            completed_workers.append("customer_history_analyzer")
        if state.policy_compliance_check:
            completed_workers.append("policy_compliance_checker")
        if state.risk_scoring_results:
            completed_workers.append("risk_scoring_engine")
        
        # Route to next needed worker
        if "transaction_risk_analyzer" not in completed_workers:
            state.next_worker = "transaction_risk_analyzer"
        elif "customer_history_analyzer" not in completed_workers:
            state.next_worker = "customer_history_analyzer"
        elif "policy_compliance_checker" not in completed_workers:
            state.next_worker = "policy_compliance_checker"
        elif "risk_scoring_engine" not in completed_workers:
            state.next_worker = "risk_scoring_engine"
        else:
            # All workers completed - make final decision
            state.next_worker = "final_decision_maker"
        
        logger.info(f"Supervisor routing to: {state.next_worker}")
        return state
    
    def _route_to_worker(self, state: MonitoringSwarmState) -> str:
        """Route to the next worker or final decision"""
        return state.next_worker if state.next_worker else "END"
    
    # ========== WORKER NODE IMPLEMENTATIONS ==========
    
    async def _transaction_risk_analyzer_worker(self, state: MonitoringSwarmState) -> MonitoringSwarmState:
        """Worker: Analyze individual transaction for risk flags"""
        logger.info("=== WORKER: Transaction Risk Analyzer ===")
        
        try:
            transaction = state["transaction_data"]
            risk_indicators = []
            risk_score = 0
            
            # Amount-based risk analysis
            amount = float(transaction.get("amount", 0))
            if amount > 10000:  # Above CTR threshold
                risk_indicators.append("high_amount_transaction")
                risk_score += 30
            
            # Payment method risk
            payment_method = transaction.get("payment_method", "")
            if payment_method in ["cash", "cryptocurrency", "money_transfer"]:
                risk_indicators.append("high_risk_payment_method")
                risk_score += 20
            
            # Geographic risk
            country_code = transaction.get("country_code", "GB")
            if country_code in ["AF", "IR", "KP", "SY"]:
                risk_indicators.append("high_risk_jurisdiction")
                risk_score += 40
            
            # Time-based risk
            timestamp = datetime.fromisoformat(transaction.get("timestamp", datetime.now().isoformat()))
            if timestamp.hour < 6 or timestamp.hour > 23:
                risk_indicators.append("unusual_time")
                risk_score += 10
            
            state["transaction_risk_analysis"] = {
                "risk_indicators": risk_indicators,
                "risk_score": risk_score,
                "amount": amount,
                "payment_method": payment_method,
                "country_code": country_code,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            state["decision_reasoning"].append(
                f"Transaction risk analysis: {len(risk_indicators)} risk indicators, score: {risk_score}"
            )
            
        except Exception as e:
            logger.error(f"Transaction risk analysis failed: {e}")
            state["transaction_risk_analysis"] = {"error": str(e), "risk_score": 50}
            state["decision_reasoning"].append(f"Transaction risk analysis failed: {e}")
        
        return state
    
    async def _customer_history_analyzer_worker(self, state: MonitoringSwarmState) -> MonitoringSwarmState:
        """Worker: Analyze customer transaction history and patterns"""
        logger.info("=== WORKER: Customer History Analyzer ===")
        
        try:
            customer_id = state.customer_id
            
            # Get recent transaction history
            recent_transactions = await self.database_service.get_customer_transactions(
                customer_id,
                start_time=datetime.now() - timedelta(days=30),
                end_time=datetime.now()
            )
            
            # Calculate velocity metrics
            current_amount = float(state.transaction_data.get("amount", 0))
            if recent_transactions:
                avg_amount = sum(float(t["amount"]) for t in recent_transactions) / len(recent_transactions)
                transaction_count = len(recent_transactions)
            else:
                avg_amount = 1000.0
                transaction_count = 0
            
            # Velocity analysis
            velocity_risk = 0
            velocity_indicators = []
            
            if current_amount > avg_amount * 5:  # 5x average amount
                velocity_indicators.append("unusual_high_amount")
                velocity_risk += 25
            
            if transaction_count > 50:  # High frequency
                velocity_indicators.append("high_frequency_trading")
                velocity_risk += 20
            
            # Pattern detection
            structuring_score = await self._detect_structuring_pattern(recent_transactions)
            if structuring_score > 0.3:
                velocity_indicators.append("structuring_pattern")
                velocity_risk += 30
            
            state.customer_history_analysis = {
                "recent_transaction_count": transaction_count,
                "average_amount": avg_amount,
                "current_vs_average": current_amount / avg_amount if avg_amount > 0 else 0,
                "velocity_risk_score": velocity_risk,
                "velocity_indicators": velocity_indicators,
                "structuring_score": structuring_score,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            state.decision_reasoning.append(
                f"Customer history analysis: velocity risk {velocity_risk}, {len(velocity_indicators)} patterns"
            )
            
        except Exception as e:
            logger.error(f"Customer history analysis failed: {e}")
            state.customer_history_analysis = {"error": str(e), "velocity_risk_score": 50}
            state.decision_reasoning.append(f"Customer history analysis failed: {e}")
        
        return state
    
    async def _policy_compliance_checker_worker(self, state: MonitoringSwarmState) -> MonitoringSwarmState:
        """Worker: Check transaction against KYC policies and onboarding limits"""
        logger.info("=== WORKER: Policy Compliance Checker ===")
        
        try:
            customer_id = state.customer_id
            transaction_amount = float(state.transaction_data.get("amount", 0))
            
            # Get customer KYC profile (would query PostgreSQL in real implementation)
            customer_profile = await self.database_service.get_customer_profile(customer_id)
            
            compliance_violations = []
            compliance_risk = 0
            
            # Check against onboarding limits (mock - would query ES/Neo4j policies)
            approved_limit = 50000  # Would come from KYC onboarding data
            if transaction_amount > approved_limit:
                compliance_violations.append("exceeds_approved_limit")
                compliance_risk += 40
            
            # Risk level compliance
            if customer_profile.risk_level == RiskLevel.HIGH and transaction_amount > 25000:
                compliance_violations.append("high_risk_customer_large_transaction")
                compliance_risk += 30
            
            # PEP compliance
            if customer_profile.pep_status and transaction_amount > 10000:
                compliance_violations.append("pep_large_transaction")
                compliance_risk += 35
            
            # Cross-border compliance
            if (state.transaction_data.get("country_code", "GB") != "GB" and 
                transaction_amount > 15000):
                compliance_violations.append("cross_border_high_value")
                compliance_risk += 25
            
            state.policy_compliance_check = {
                "compliance_violations": compliance_violations,
                "compliance_risk_score": compliance_risk,
                "approved_limit": approved_limit,
                "customer_risk_level": customer_profile.risk_level.value,
                "pep_status": customer_profile.pep_status,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            state.decision_reasoning.append(
                f"Policy compliance check: {len(compliance_violations)} violations, risk: {compliance_risk}"
            )
            
        except Exception as e:
            logger.error(f"Policy compliance check failed: {e}")
            state.policy_compliance_check = {"error": str(e), "compliance_risk_score": 50}
            state.decision_reasoning.append(f"Policy compliance check failed: {e}")
        
        return state
    
    async def _risk_scoring_engine_worker(self, state: MonitoringSwarmState) -> MonitoringSwarmState:
        """Worker: Aggregate all risk scores and provide final risk assessment"""
        logger.info("=== WORKER: Risk Scoring Engine ===")
        
        try:
            # Aggregate risk scores from all workers
            transaction_risk = state.transaction_risk_analysis.get("risk_score", 0)
            velocity_risk = state.customer_history_analysis.get("velocity_risk_score", 0)
            compliance_risk = state.policy_compliance_check.get("compliance_risk_score", 0)
            
            # Weighted risk calculation
            final_risk_score = (
                transaction_risk * 0.3 +  # 30% weight to transaction risk
                velocity_risk * 0.35 +    # 35% weight to velocity/history
                compliance_risk * 0.35    # 35% weight to compliance
            )
            
            # Risk level determination
            if final_risk_score >= 80:
                risk_level = "critical"
            elif final_risk_score >= 60:
                risk_level = "high"
            elif final_risk_score >= 40:
                risk_level = "medium"
            else:
                risk_level = "low"
            
            # Recommendation based on risk level
            if final_risk_score >= 70:
                recommendation = "investigation_required"
            else:
                recommendation = "pass"
            
            state.risk_scoring_results = {
                "final_risk_score": final_risk_score,
                "risk_level": risk_level,
                "recommendation": recommendation,
                "component_scores": {
                    "transaction_risk": transaction_risk,
                    "velocity_risk": velocity_risk,
                    "compliance_risk": compliance_risk
                },
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            # Update main state risk score for final decision
            state.risk_score = final_risk_score
            
            state.decision_reasoning.append(
                f"Risk scoring: {risk_level} risk level (score: {final_risk_score:.1f}), recommendation: {recommendation}"
            )
            
        except Exception as e:
            logger.error(f"Risk scoring failed: {e}")
            state.risk_scoring_results = {"error": str(e), "final_risk_score": 100, "recommendation": "investigation_required"}
            state.risk_score = 100.0
            state.decision_reasoning.append(f"Risk scoring failed: {e}")
        
        return state
    
    async def _final_decision_maker(self, state: MonitoringSwarmState) -> MonitoringSwarmState:
        """Supervisor makes final pass/investigation decision based on swarm analysis"""
        logger.info("=== SUPERVISOR: Making Final Decision ===")
        
        try:
            # Get recommendation from risk scoring engine
            recommendation = state.risk_scoring_results.get("recommendation", "investigation_required")
            final_risk_score = state.risk_score
            
            # Supervisor decision logic with additional safeguards
            if final_risk_score >= 70 or recommendation == "investigation_required":
                final_decision = "investigation_required"
                decision_reason = f"High risk score ({final_risk_score:.1f}) requires investigation"
            elif any("error" in analysis for analysis in [
                state.transaction_risk_analysis,
                state.customer_history_analysis, 
                state.policy_compliance_check,
                state.risk_scoring_results
            ]):
                final_decision = "investigation_required"
                decision_reason = "System errors during analysis require manual review"
            else:
                final_decision = "pass"
                decision_reason = f"Low risk score ({final_risk_score:.1f}) allows transaction to proceed"
            
            state.final_decision = final_decision
            state.decision_reasoning.append(f"FINAL DECISION: {final_decision} - {decision_reason}")
            state.workflow_status = "completed"
            
            logger.info(f"Final decision for transaction {state.transaction_id}: {final_decision}")
            
        except Exception as e:
            logger.error(f"Final decision making failed: {e}")
            state.final_decision = "investigation_required"
            state.decision_reasoning.append(f"Decision making error: {e}")
            state.workflow_status = "completed"
        
        return state
    
    # ========== LEGACY METHODS (to be updated/removed) ==========
    
    async def _analyze_transaction_node_legacy(self, state: KYCAgentState) -> KYCAgentState:
        """LEGACY: Analyze individual transaction details"""
        logger.info("=== Analyzing Transaction Details ===")
        
        transaction_id = state.context_data.get("transaction_id")
        if not transaction_id:
            state.agent_reasoning.append("No transaction ID provided for analysis")
            return state
        
        try:
            # Get transaction details
            transaction = await self.database_service.get_transaction_details(transaction_id)
            if not transaction:
                raise ValueError(f"Transaction {transaction_id} not found")
            
            customer_id = transaction["customer_id"]
            state.customer_id = customer_id
            
            # Get customer profile and behavior baseline
            customer = await self.database_service.get_customer_profile(customer_id)
            behavior_profile = await self._get_customer_behavior_profile(customer_id)
            
            # Basic transaction risk indicators
            risk_indicators = []
            
            # Amount-based indicators
            amount = Decimal(str(transaction["amount"]))
            if amount > behavior_profile.average_transaction_amount * self.monitoring_thresholds["amount_deviation"]:
                risk_indicators.append("unusual_high_amount")
            
            # Geographic indicators
            if transaction.get("country_code") in ["AF", "IR", "KP", "SY"]:
                risk_indicators.append("high_risk_jurisdiction")
            
            # Payment method indicators
            if transaction.get("payment_method") in ["cash", "cryptocurrency", "money_transfer"]:
                risk_indicators.append("high_risk_payment_method")
            
            # Time-based indicators
            transaction_time = datetime.fromisoformat(transaction["timestamp"])
            if transaction_time.hour < 6 or transaction_time.hour > 23:
                risk_indicators.append("unusual_time")
            
            # Store transaction analysis
            analysis = TransactionAnalysis(
                transaction_id=transaction_id,
                customer_id=customer_id,
                amount=amount,
                currency=transaction.get("currency", "GBP"),
                transaction_type=transaction.get("transaction_type", "unknown"),
                timestamp=transaction_time,
                risk_indicators=risk_indicators,
                pattern_matches=[],  # Will be populated in pattern detection
                risk_score=len(risk_indicators) * 10,  # Initial risk score
                velocity_analysis={},  # Will be populated in velocity check
                threshold_breaches=[],
                geographic_risk={},
                counterparty_analysis={}
            )
            
            state.context_data["transaction_analysis"] = analysis.__dict__
            state.context_data["behavior_profile"] = behavior_profile.model_dump()
            
            reasoning = f"Transaction analysis complete: {len(risk_indicators)} risk indicators identified"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="transaction_analysis",
                decision_data=analysis.__dict__,
                reasoning=reasoning,
                confidence_score=0.85,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"LEGACY transaction analysis failed: {e}")
            state.agent_reasoning.append(f"LEGACY transaction analysis failed: {str(e)}")
            return state
    
    async def _check_velocity_node(self, state: KYCAgentState) -> KYCAgentState:
        """Check transaction velocity against baselines"""
        logger.info("=== Checking Transaction Velocity ===")
        
        try:
            customer_id = state.customer_id
            analysis = state.context_data["transaction_analysis"]
            behavior_profile = CustomerBehaviorProfile(**state.context_data["behavior_profile"])
            
            # Calculate velocity metrics for different time windows
            now = datetime.now()
            velocity_metrics = VelocityMetrics()
            
            # Hourly velocity
            hourly_transactions = await self.database_service.get_customer_transactions(
                customer_id, 
                start_time=now - timedelta(hours=1),
                end_time=now
            )
            velocity_metrics.hourly_count = len(hourly_transactions)
            velocity_metrics.hourly_volume = sum(Decimal(str(t["amount"])) for t in hourly_transactions)
            
            # Daily velocity
            daily_transactions = await self.database_service.get_customer_transactions(
                customer_id,
                start_time=now - timedelta(days=1),
                end_time=now
            )
            velocity_metrics.daily_count = len(daily_transactions)
            velocity_metrics.daily_volume = sum(Decimal(str(t["amount"])) for t in daily_transactions)
            
            # Weekly velocity
            weekly_transactions = await self.database_service.get_customer_transactions(
                customer_id,
                start_time=now - timedelta(weeks=1),
                end_time=now
            )
            velocity_metrics.weekly_count = len(weekly_transactions)
            velocity_metrics.weekly_volume = sum(Decimal(str(t["amount"])) for t in weekly_transactions)
            
            # Calculate deviations from baseline
            expected_hourly_freq = behavior_profile.typical_transaction_frequency / 24
            expected_daily_freq = behavior_profile.typical_transaction_frequency
            
            if expected_hourly_freq > 0:
                velocity_metrics.hourly_deviation = velocity_metrics.hourly_count / expected_hourly_freq
            if expected_daily_freq > 0:
                velocity_metrics.daily_deviation = velocity_metrics.daily_count / expected_daily_freq
            
            # Identify threshold breaches
            threshold_breaches = []
            velocity_risk_score = 0
            
            if velocity_metrics.hourly_deviation > self.monitoring_thresholds["velocity_multiplier"]:
                threshold_breaches.append("hourly_velocity_spike")
                velocity_risk_score += 20
            
            if velocity_metrics.daily_deviation > self.monitoring_thresholds["velocity_multiplier"]:
                threshold_breaches.append("daily_velocity_spike")
                velocity_risk_score += 15
            
            if velocity_metrics.daily_volume > behavior_profile.average_transaction_amount * 10:
                threshold_breaches.append("daily_volume_spike")
                velocity_risk_score += 25
            
            # Update analysis with velocity data
            analysis["velocity_analysis"] = velocity_metrics.model_dump()
            analysis["threshold_breaches"] = threshold_breaches
            analysis["risk_score"] += velocity_risk_score
            
            state.context_data["transaction_analysis"] = analysis
            
            reasoning = f"Velocity analysis complete: {len(threshold_breaches)} threshold breaches detected"
            if threshold_breaches:
                reasoning += f" ({', '.join(threshold_breaches)})"
            
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="velocity_analysis",
                decision_data={
                    "velocity_metrics": velocity_metrics.model_dump(),
                    "threshold_breaches": threshold_breaches,
                    "velocity_risk_score": velocity_risk_score
                },
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Velocity analysis failed: {e}")
            state.agent_reasoning.append(f"Velocity analysis failed: {str(e)}")
            return state
    
    async def _detect_patterns_node(self, state: KYCAgentState) -> KYCAgentState:
        """Detect suspicious transaction patterns"""
        logger.info("=== Detecting Transaction Patterns ===")
        
        try:
            customer_id = state.customer_id
            analysis = state.context_data["transaction_analysis"]
            
            detected_patterns = []
            pattern_risk_score = 0
            
            # Get recent transactions for pattern analysis
            recent_transactions = await self.database_service.get_customer_transactions(
                customer_id,
                start_time=datetime.now() - timedelta(days=30),
                end_time=datetime.now()
            )
            
            # Pattern 1: Structuring Detection
            structuring_score = await self._detect_structuring_pattern(recent_transactions)
            if structuring_score > self.monitoring_thresholds["structuring_pattern"]:
                detected_patterns.append(TransactionPattern.STRUCTURING)
                pattern_risk_score += self.pattern_definitions[TransactionPattern.STRUCTURING]["risk_weight"]
            
            # Pattern 2: Round Amount Pattern
            round_amount_score = self._detect_round_amount_pattern(recent_transactions)
            if round_amount_score > 0.3:
                detected_patterns.append(TransactionPattern.ROUND_AMOUNT_PATTERN)
                pattern_risk_score += self.pattern_definitions[TransactionPattern.ROUND_AMOUNT_PATTERN]["risk_weight"]
            
            # Pattern 3: Time Pattern Anomaly
            if self._detect_time_pattern_anomaly(recent_transactions):
                detected_patterns.append(TransactionPattern.TIME_PATTERN_ANOMALY)
                pattern_risk_score += 15
            
            # Pattern 4: Cross-Border Risk Pattern
            cross_border_risk = self._analyze_cross_border_risk(recent_transactions)
            if cross_border_risk["risk_score"] > 0.6:
                detected_patterns.append(TransactionPattern.CROSS_BORDER_RISK)
                pattern_risk_score += self.pattern_definitions[TransactionPattern.CROSS_BORDER_RISK]["risk_weight"]
                analysis["geographic_risk"] = cross_border_risk
            
            # Pattern 5: Dormant Account Reactivation
            if await self._detect_dormant_reactivation(customer_id, recent_transactions):
                detected_patterns.append(TransactionPattern.DORMANT_REACTIVATION)
                pattern_risk_score += 20
            
            # Pattern 6: Counterparty Risk Analysis
            counterparty_analysis = await self._analyze_counterparty_risk(recent_transactions)
            if counterparty_analysis["risk_score"] > 0.7:
                detected_patterns.append(TransactionPattern.COUNTERPARTY_RISK)
                pattern_risk_score += 25
                analysis["counterparty_analysis"] = counterparty_analysis
            
            # Update analysis with pattern data
            analysis["pattern_matches"] = [p.value for p in detected_patterns]
            analysis["risk_score"] += pattern_risk_score
            
            state.context_data["transaction_analysis"] = analysis
            state.context_data["detected_patterns"] = {
                "patterns": [p.value for p in detected_patterns],
                "pattern_risk_score": pattern_risk_score,
                "structuring_score": structuring_score,
                "round_amount_score": round_amount_score,
                "cross_border_risk": cross_border_risk,
                "counterparty_analysis": counterparty_analysis
            }
            
            reasoning = f"Pattern detection complete: {len(detected_patterns)} suspicious patterns identified"
            if detected_patterns:
                reasoning += f" ({', '.join([p.value for p in detected_patterns])})"
            
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="pattern_detection",
                decision_data=state.context_data["detected_patterns"],
                reasoning=reasoning,
                confidence_score=0.8,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Pattern detection failed: {e}")
            state.agent_reasoning.append(f"Pattern detection failed: {str(e)}")
            return state
    
    async def _assess_risk_node(self, state: KYCAgentState) -> KYCAgentState:
        """Comprehensive risk assessment for monitoring decision"""
        logger.info("=== Assessing Overall Transaction Risk ===")
        
        try:
            analysis = state.context_data["transaction_analysis"]
            customer_id = state.customer_id
            
            # Get customer risk profile
            customer = await self.database_service.get_customer_profile(customer_id)
            
            # Calculate comprehensive risk score
            base_risk = analysis["risk_score"]
            customer_risk_multiplier = 1.0
            
            # Customer-specific risk factors
            if customer.risk_level == RiskLevel.HIGH:
                customer_risk_multiplier = 1.5
            elif customer.risk_level == RiskLevel.MEDIUM:
                customer_risk_multiplier = 1.2
            
            if customer.pep_status:
                customer_risk_multiplier += 0.3
            
            # Calculate final risk score
            final_risk_score = base_risk * customer_risk_multiplier
            
            # Determine risk level
            if final_risk_score >= self.monitoring_thresholds["critical_threshold"]:
                risk_level = MonitoringAlertLevel.CRITICAL
                recommended_action = MonitoringAction.BLOCK_ACCOUNT
            elif final_risk_score >= self.monitoring_thresholds["risk_score_threshold"]:
                risk_level = MonitoringAlertLevel.HIGH
                recommended_action = MonitoringAction.TRIGGER_INVESTIGATION
            elif final_risk_score >= 40:
                risk_level = MonitoringAlertLevel.MEDIUM
                recommended_action = MonitoringAction.GENERATE_ALERT
            elif final_risk_score >= 20:
                risk_level = MonitoringAlertLevel.LOW
                recommended_action = MonitoringAction.CUSTOMER_INQUIRY
            else:
                risk_level = MonitoringAlertLevel.LOW
                recommended_action = MonitoringAction.CONTINUE_MONITORING
            
            # Compile risk assessment
            risk_assessment = {
                "final_risk_score": final_risk_score,
                "risk_level": risk_level.value,
                "recommended_action": recommended_action.value,
                "contributing_factors": {
                    "base_risk": base_risk,
                    "customer_multiplier": customer_risk_multiplier,
                    "patterns_detected": analysis["pattern_matches"],
                    "threshold_breaches": analysis["threshold_breaches"],
                    "risk_indicators": analysis["risk_indicators"]
                },
                "requires_immediate_action": risk_level in [MonitoringAlertLevel.CRITICAL, MonitoringAlertLevel.HIGH],
                "investigation_required": recommended_action in [MonitoringAction.TRIGGER_INVESTIGATION, MonitoringAction.FILE_SAR],
                "sar_recommended": final_risk_score >= 80,
                "customer_contact_required": recommended_action in [MonitoringAction.CUSTOMER_INQUIRY, MonitoringAction.ESCALATE_TO_HUMAN]
            }
            
            state.context_data["risk_assessment"] = risk_assessment
            
            reasoning = f"Risk assessment complete: {risk_level.value} risk ({final_risk_score:.0f}/100). Recommended action: {recommended_action.value}"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="risk_assessment",
                decision_data=risk_assessment,
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            state.agent_reasoning.append(f"Risk assessment failed: {str(e)}")
            return state
    
    def _determine_response_level(self, state: KYCAgentState) -> str:
        """Determine appropriate response based on risk assessment"""
        risk_assessment = state.context_data.get("risk_assessment", {})
        recommended_action = risk_assessment.get("recommended_action", "continue_monitoring")
        
        if recommended_action == MonitoringAction.BLOCK_ACCOUNT.value:
            return "immediate"
        elif recommended_action == MonitoringAction.TRIGGER_INVESTIGATION.value:
            return "investigate"
        elif recommended_action in [MonitoringAction.GENERATE_ALERT.value, MonitoringAction.CUSTOMER_INQUIRY.value]:
            return "alert"
        else:
            return "no_action"
    
    async def _generate_alert_node(self, state: KYCAgentState) -> KYCAgentState:
        """Generate suspicious activity alert"""
        logger.info("=== Generating Suspicious Activity Alert ===")
        
        try:
            analysis = state.context_data["transaction_analysis"]
            risk_assessment = state.context_data["risk_assessment"]
            
            # Create alert
            alert = SuspiciousActivityAlert(
                customer_id=state.customer_id,
                alert_level=MonitoringAlertLevel(risk_assessment["risk_level"]),
                alert_type=AlertType.SUSPICIOUS_TRANSACTION,
                patterns_detected=[TransactionPattern(p) for p in analysis["pattern_matches"]],
                risk_score=risk_assessment["final_risk_score"],
                transaction_ids=[analysis["transaction_id"]],
                evidence={
                    "transaction_analysis": analysis,
                    "risk_assessment": risk_assessment,
                    "detected_patterns": state.context_data.get("detected_patterns", {})
                },
                recommended_action=MonitoringAction(risk_assessment["recommended_action"]),
                reasoning=state.agent_reasoning.copy(),
                requires_immediate_action=risk_assessment["requires_immediate_action"],
                investigation_required=risk_assessment["investigation_required"],
                sar_recommended=risk_assessment["sar_recommended"],
                customer_contact_required=risk_assessment["customer_contact_required"]
            )
            
            # Store alert
            await self.database_service.create_monitoring_alert(alert.model_dump())
            state.context_data["generated_alert"] = alert.model_dump()
            
            reasoning = f"Alert generated: {alert.alert_level.value} level for {', '.join([p.value for p in alert.patterns_detected])}"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="alert_generation",
                decision_data=alert.model_dump(),
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Alert generation failed: {e}")
            state.agent_reasoning.append(f"Alert generation failed: {str(e)}")
            return state
    
    async def _take_immediate_action_node(self, state: KYCAgentState) -> KYCAgentState:
        """Take immediate protective action (account blocking)"""
        logger.info("=== Taking Immediate Protective Action ===")
        
        try:
            risk_assessment = state.context_data["risk_assessment"]
            customer_id = state.customer_id
            
            # Block account transactions
            block_result = await self.database_service.block_customer_account(
                customer_id, 
                reason="Suspicious activity detected - immediate risk mitigation",
                block_type="transactions",
                duration_hours=24  # Temporary block pending review
            )
            
            # Create critical alert
            critical_alert = SuspiciousActivityAlert(
                customer_id=customer_id,
                alert_level=MonitoringAlertLevel.CRITICAL,
                alert_type=AlertType.ACCOUNT_BLOCKED,
                risk_score=risk_assessment["final_risk_score"],
                recommended_action=MonitoringAction.ESCALATE_TO_HUMAN,
                reasoning=state.agent_reasoning + ["Immediate account blocking due to critical risk level"],
                requires_immediate_action=True,
                investigation_required=True,
                sar_recommended=True
            )
            
            await self.database_service.create_monitoring_alert(critical_alert.model_dump())
            
            # Set HITL flag for urgent human review
            state.hitl_required = True
            
            state.context_data["immediate_action"] = {
                "action_taken": "account_blocked",
                "block_result": block_result,
                "critical_alert": critical_alert.model_dump()
            }
            
            reasoning = f"IMMEDIATE ACTION: Account blocked due to critical risk level ({risk_assessment['final_risk_score']:.0f}/100)"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="immediate_action",
                decision_data=state.context_data["immediate_action"],
                reasoning=reasoning,
                confidence_score=0.95,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Immediate action failed: {e}")
            state.agent_reasoning.append(f"Immediate action failed: {str(e)}")
            return state
    
    async def _trigger_investigation_node(self, state: KYCAgentState) -> KYCAgentState:
        """Trigger formal investigation"""
        logger.info("=== Triggering Investigation ===")
        
        try:
            analysis = state.context_data["transaction_analysis"]
            risk_assessment = state.context_data["risk_assessment"]
            
            # Create investigation case
            investigation_case = {
                "customer_id": state.customer_id,
                "case_type": "transaction_monitoring",
                "priority": "high" if risk_assessment["final_risk_score"] >= 80 else "medium",
                "trigger_transaction": analysis["transaction_id"],
                "suspicious_patterns": analysis["pattern_matches"],
                "evidence_summary": {
                    "risk_score": risk_assessment["final_risk_score"],
                    "threshold_breaches": analysis["threshold_breaches"],
                    "patterns_detected": len(analysis["pattern_matches"]),
                    "velocity_anomalies": len(analysis["velocity_analysis"])
                },
                "recommended_actions": [
                    "Review transaction history for 90 days",
                    "Analyze customer communication patterns",
                    "Check for similar patterns in related accounts",
                    "Prepare preliminary SAR if warranted"
                ],
                "assigned_to": "investigation_supervisor",
                "created_by": "monitoring_supervisor",
                "sar_recommended": risk_assessment["sar_recommended"]
            }
            
            # Store investigation case (would integrate with case management)
            state.context_data["investigation_case"] = investigation_case
            
            reasoning = f"Investigation triggered for {', '.join(analysis['pattern_matches'])} with priority {investigation_case['priority']}"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="monitoring_supervisor",
                decision_type="investigation_trigger",
                decision_data=investigation_case,
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Investigation trigger failed: {e}")
            state.agent_reasoning.append(f"Investigation trigger failed: {str(e)}")
            return state
    
    async def _update_customer_profile_node(self, state: KYCAgentState) -> KYCAgentState:
        """Update customer behavioral profile with new data"""
        logger.info("=== Updating Customer Behavioral Profile ===")
        
        try:
            customer_id = state.customer_id
            analysis = state.context_data["transaction_analysis"]
            
            # Get current behavior profile
            current_profile = CustomerBehaviorProfile(**state.context_data["behavior_profile"])
            
            # Update profile with new transaction data
            transaction_amount = Decimal(str(analysis["amount"]))
            
            # Update running averages (simple exponential smoothing)
            alpha = 0.1  # Learning rate
            current_profile.average_transaction_amount = (
                (1 - alpha) * current_profile.average_transaction_amount + 
                alpha * transaction_amount
            )
            
            # Update transaction frequency
            current_profile.typical_transaction_frequency = (
                (1 - alpha) * current_profile.typical_transaction_frequency + 
                alpha * 1.0  # This transaction adds 1 to frequency
            )
            
            # Update confidence and sample size
            current_profile.sample_size += 1
            current_profile.confidence_score = min(0.95, current_profile.confidence_score + 0.01)
            current_profile.last_updated = datetime.now()
            
            # Save updated profile
            await self.database_service.update_customer_behavior_profile(
                customer_id, current_profile.model_dump()
            )
            
            # Mark workflow as completed
            state.workflow_status = WorkflowStatus.COMPLETED
            
            reasoning = f"Customer behavioral profile updated with new transaction data"
            state.agent_reasoning.append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Profile update failed: {e}")
            state.agent_reasoning.append(f"Profile update failed: {str(e)}")
            return state
    
    async def _escalate_to_human_node(self, state: KYCAgentState) -> KYCAgentState:
        """Escalate to human for urgent review"""
        logger.info("=== Escalating to Human Review ===")
        
        try:
            # Create HITL approval request for urgent monitoring case
            escalation_context = {
                "customer_id": state.customer_id,
                "transaction_analysis": state.context_data.get("transaction_analysis", {}),
                "risk_assessment": state.context_data.get("risk_assessment", {}),
                "detected_patterns": state.context_data.get("detected_patterns", {}),
                "immediate_action": state.context_data.get("immediate_action", {}),
                "investigation_case": state.context_data.get("investigation_case", {}),
                "agent_reasoning": state.agent_reasoning,
                "decisions_made": [d.model_dump() for d in state.decisions_made]
            }
            
            # Create urgent HITL request
            hitl_request = await self.hitl_service.create_approval_request(
                request_type="urgent_monitoring_review",
                customer_id=state.customer_id,
                context_data=escalation_context,
                priority="critical",
                reviewer_type="senior_compliance"
            )
            
            state.hitl_required = True
            state.context_data["hitl_request"] = hitl_request
            
            reasoning = f"URGENT: Escalated to human review due to critical risk level - {hitl_request.get('request_id', 'unknown')}"
            state.agent_reasoning.append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Human escalation failed: {e}")
            state.agent_reasoning.append(f"Human escalation failed: {str(e)}")
            return state
    
    # Pattern Detection Helper Methods
    
    async def _detect_structuring_pattern(self, transactions: List[Dict[str, Any]]) -> float:
        """Detect structuring patterns (transactions just below reporting thresholds)"""
        if len(transactions) < 3:
            return 0.0
        
        # UK reporting threshold is £10,000
        threshold = 10000
        near_threshold_count = 0
        
        for transaction in transactions:
            amount = float(transaction["amount"])
            # Check if transaction is between 90-99% of threshold
            if threshold * 0.9 <= amount < threshold * 0.99:
                near_threshold_count += 1
        
        # Return structuring score based on frequency of near-threshold transactions
        return near_threshold_count / len(transactions)
    
    def _detect_round_amount_pattern(self, transactions: List[Dict[str, Any]]) -> float:
        """Detect suspicious round number patterns"""
        if len(transactions) < 5:
            return 0.0
        
        round_count = 0
        for transaction in transactions:
            amount = float(transaction["amount"])
            # Check for round numbers (ending in 00 or 000)
            if amount % 100 == 0 or amount % 1000 == 0:
                round_count += 1
        
        return round_count / len(transactions)
    
    def _detect_time_pattern_anomaly(self, transactions: List[Dict[str, Any]]) -> bool:
        """Detect unusual timing patterns"""
        if len(transactions) < 10:
            return False
        
        unusual_time_count = 0
        for transaction in transactions:
            timestamp = datetime.fromisoformat(transaction["timestamp"])
            hour = timestamp.hour
            
            # Flag transactions during unusual hours (2-6 AM)
            if 2 <= hour <= 6:
                unusual_time_count += 1
        
        # Return True if more than 30% of transactions are at unusual times
        return unusual_time_count / len(transactions) > 0.3
    
    def _analyze_cross_border_risk(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze cross-border transaction risks"""
        cross_border_transactions = [
            t for t in transactions 
            if t.get("country_code") and t["country_code"] != "GB"
        ]
        
        if not cross_border_transactions:
            return {"risk_score": 0.0, "high_risk_countries": [], "total_amount": 0}
        
        high_risk_countries = ["AF", "IR", "KP", "SY", "MM"]  # Example high-risk countries
        high_risk_count = 0
        total_amount = 0
        
        for transaction in cross_border_transactions:
            if transaction.get("country_code") in high_risk_countries:
                high_risk_count += 1
            total_amount += float(transaction["amount"])
        
        risk_score = 0.0
        if cross_border_transactions:
            risk_score = high_risk_count / len(cross_border_transactions)
            if total_amount > 50000:  # Large cross-border volume
                risk_score += 0.3
        
        return {
            "risk_score": min(1.0, risk_score),
            "high_risk_countries": high_risk_countries,
            "cross_border_count": len(cross_border_transactions),
            "high_risk_count": high_risk_count,
            "total_amount": total_amount
        }
    
    async def _detect_dormant_reactivation(self, customer_id: str, recent_transactions: List[Dict[str, Any]]) -> bool:
        """Detect dormant account reactivation"""
        if len(recent_transactions) < 3:
            return False
        
        # Check for long periods of inactivity followed by sudden activity
        transactions_90_days_ago = await self.database_service.get_customer_transactions(
            customer_id,
            start_time=datetime.now() - timedelta(days=180),
            end_time=datetime.now() - timedelta(days=90)
        )
        
        # If very few transactions 90+ days ago but many recent ones
        if len(transactions_90_days_ago) < 2 and len(recent_transactions) > 10:
            return True
        
        return False
    
    async def _analyze_counterparty_risk(self, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze counterparty risks"""
        counterparties = {}
        
        for transaction in transactions:
            counterparty = transaction.get("counterparty_id", "unknown")
            if counterparty not in counterparties:
                counterparties[counterparty] = {
                    "transaction_count": 0,
                    "total_amount": 0,
                    "risk_indicators": []
                }
            
            counterparties[counterparty]["transaction_count"] += 1
            counterparties[counterparty]["total_amount"] += float(transaction["amount"])
            
            # Check for high-risk counterparties (would integrate with watchlists)
            if transaction.get("counterparty_name", "").lower() in ["shell company", "nominee"]:
                counterparties[counterparty]["risk_indicators"].append("high_risk_entity")
        
        # Calculate overall counterparty risk
        risk_score = 0.0
        high_risk_counterparties = 0
        
        for cp_data in counterparties.values():
            if cp_data["risk_indicators"]:
                high_risk_counterparties += 1
            if cp_data["total_amount"] > 100000:  # High-value counterparty
                risk_score += 0.2
        
        if counterparties:
            risk_score += high_risk_counterparties / len(counterparties)
        
        return {
            "risk_score": min(1.0, risk_score),
            "counterparty_count": len(counterparties),
            "high_risk_counterparties": high_risk_counterparties,
            "counterparty_details": counterparties
        }
    
    async def _get_customer_behavior_profile(self, customer_id: str) -> CustomerBehaviorProfile:
        """Get or create customer behavioral profile"""
        try:
            # Try to get existing profile
            profile_data = await self.database_service.get_customer_behavior_profile(customer_id)
            if profile_data:
                return CustomerBehaviorProfile(**profile_data)
        except:
            pass
        
        # Create new profile with defaults
        historical_transactions = await self.database_service.get_customer_transactions(
            customer_id,
            start_time=datetime.now() - timedelta(days=90),
            end_time=datetime.now()
        )
        
        if historical_transactions:
            avg_amount = sum(float(t["amount"]) for t in historical_transactions) / len(historical_transactions)
            frequency = len(historical_transactions) / 90  # Daily frequency
        else:
            avg_amount = 1000.0  # Default
            frequency = 0.1  # Default low frequency
        
        return CustomerBehaviorProfile(
            customer_id=customer_id,
            average_transaction_amount=Decimal(str(avg_amount)),
            typical_transaction_frequency=frequency,
            sample_size=len(historical_transactions)
        )

# Example usage and testing
# Legacy test function - replaced with swarm test
async def main_legacy():
    """LEGACY: Test the Monitoring Supervisor Agent"""
    print("Legacy test function - use test_monitoring_swarm() instead")

# ========== TESTING AND EXAMPLE USAGE ==========

async def test_monitoring_swarm():
    """Test the monitoring swarm with a sample transaction"""
    
    # Initialize supervisor
    supervisor = MonitoringSupervisorAgent()
    
    # Test transaction
    test_transaction_id = "txn_test_001"
    
    # Process through swarm
    result = await supervisor.process_transaction_monitoring(test_transaction_id)
    
    print("=== SWARM MONITORING RESULT ===")
    print(f"Transaction ID: {result['transaction_id']}")
    print(f"Decision: {result['decision']}")
    print(f"Risk Score: {result['risk_score']}")
    print(f"Reasoning: {result['reasoning']}")
    print("\n=== Analysis Details ===")
    for component, details in result['analysis_details'].items():
        print(f"{component}: {details}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_monitoring_swarm())