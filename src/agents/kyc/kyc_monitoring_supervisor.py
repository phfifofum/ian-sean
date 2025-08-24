"""
KYC Monitoring Supervisor Agent

This agent manages ongoing customer monitoring including:
- Real-time transaction pattern analysis
- Velocity monitoring and threshold breach detection  
- Suspicious activity detection and alert generation
- Account blocking decisions for high-risk activities
- Cross-border delivery monitoring
- Customer profile change detection
- Automated investigation triggers
"""

from typing import Dict, Any, List, Optional, Tuple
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

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, RequestType, AgentDecision,
    CustomerProfile, RiskLevel, AlertType, MonitoringTrigger
)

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
    Monitoring Supervisor Agent - Continuous customer transaction monitoring
    
    Responsibilities:
    - Real-time transaction pattern analysis
    - Velocity monitoring and threshold management
    - Suspicious activity detection using ML-like pattern recognition
    - Account blocking decisions for immediate risk mitigation
    - Cross-border delivery risk assessment
    - Customer profile change detection and response
    - Automated investigation triggers
    - SAR preparation and filing recommendations
    """
    
    def __init__(self):
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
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
        
        # Build LangGraph workflow
        self.workflow = self._build_monitoring_workflow()
    
    def _build_monitoring_workflow(self) -> StateGraph:
        """Build the monitoring workflow using LangGraph"""
        workflow = StateGraph(KYCAgentState)
        
        # Add nodes for monitoring pipeline
        workflow.add_node("analyze_transaction", self._analyze_transaction_node)
        workflow.add_node("check_velocity", self._check_velocity_node)
        workflow.add_node("detect_patterns", self._detect_patterns_node)
        workflow.add_node("assess_risk", self._assess_risk_node)
        workflow.add_node("generate_alert", self._generate_alert_node)
        workflow.add_node("take_immediate_action", self._take_immediate_action_node)
        workflow.add_node("trigger_investigation", self._trigger_investigation_node)
        workflow.add_node("update_profile", self._update_customer_profile_node)
        workflow.add_node("escalate_to_human", self._escalate_to_human_node)
        
        # Define workflow edges
        workflow.set_entry_point("analyze_transaction")
        
        workflow.add_edge("analyze_transaction", "check_velocity")
        workflow.add_edge("check_velocity", "detect_patterns")
        workflow.add_edge("detect_patterns", "assess_risk")
        
        # Conditional routing based on risk level
        workflow.add_conditional_edges(
            "assess_risk",
            self._determine_response_level,
            {
                "no_action": "update_profile",
                "alert": "generate_alert",
                "immediate": "take_immediate_action",
                "investigate": "trigger_investigation"
            }
        )
        
        workflow.add_edge("generate_alert", "update_profile")
        workflow.add_edge("take_immediate_action", "escalate_to_human")
        workflow.add_edge("trigger_investigation", "update_profile")
        workflow.add_edge("escalate_to_human", "update_profile")
        workflow.add_edge("update_profile", END)
        
        return workflow.compile(checkpointer=MemorySaver())
    
    async def process_transaction_monitoring(self, state: KYCAgentState) -> KYCAgentState:
        """Main entry point for transaction monitoring"""
        logger.info(f"=== MONITORING SUPERVISOR: Processing Transaction {state.request_id} ===")
        
        # Update workflow status
        state.workflow_status = WorkflowStatus.IN_PROGRESS
        state.current_agent = "monitoring_supervisor"
        
        # Add initial reasoning
        state.agent_reasoning.append(
            "Monitoring Supervisor activated for transaction pattern analysis and risk assessment"
        )
        
        try:
            # Run through the monitoring workflow
            result = await self.workflow.ainvoke(state)
            
            logger.info("Transaction monitoring workflow completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Transaction monitoring workflow failed: {e}")
            state.workflow_status = WorkflowStatus.FAILED
            state.agent_reasoning.append(f"Monitoring process failed: {str(e)}")
            state.hitl_required = True
            
            return state
    
    async def _analyze_transaction_node(self, state: KYCAgentState) -> KYCAgentState:
        """Analyze individual transaction details"""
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
            logger.error(f"Transaction analysis failed: {e}")
            state.agent_reasoning.append(f"Transaction analysis failed: {str(e)}")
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
async def main():
    """Test the Monitoring Supervisor Agent"""
    
    # Create test monitoring state
    test_state = KYCAgentState(
        request_type=RequestType.TRANSACTION_MONITORING,
        customer_id="test_customer_001",
        context_data={
            "transaction_id": "txn_123456",
            "monitoring_trigger": "velocity_alert"
        }
    )
    
    # Initialize agent
    agent = MonitoringSupervisorAgent()
    
    # Process transaction monitoring
    result = await agent.process_transaction_monitoring(test_state)
    
    print("=== Monitoring Result ===")
    print(f"Status: {result.workflow_status}")
    print(f"HITL Required: {result.hitl_required}")
    print(f"Decisions Made: {len(result.decisions_made)}")
    risk_assessment = result.context_data.get("risk_assessment", {})
    print(f"Risk Level: {risk_assessment.get('risk_level', 'unknown')}")
    print(f"Risk Score: {risk_assessment.get('final_risk_score', 0)}")
    print(f"Recommended Action: {risk_assessment.get('recommended_action', 'unknown')}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())