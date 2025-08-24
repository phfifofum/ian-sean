"""
KYC Agent State Schemas for High Agency Scenarios
Comprehensive Pydantic models for all agent states and data flows
"""

from typing import Dict, List, Any, Optional, Literal, Union
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import uuid

# Enums for type safety
class RequestType(str, Enum):
    ONBOARDING = "onboarding"
    TRANSACTION = "transaction"
    QUERY = "query"
    INVESTIGATION = "investigation"
    ANNUAL_REVIEW = "annual_review"
    ALERT = "alert"
    EDD = "enhanced_due_diligence"
    SAR = "suspicious_activity_report"

class WorkflowStatus(str, Enum):
    INITIATED = "initiated"
    IN_PROGRESS = "in_progress"
    PENDING_HITL = "pending_hitl"
    HITL_APPROVED = "hitl_approved"
    HITL_REJECTED = "hitl_rejected"
    COMPLETED = "completed"
    ESCALATED = "escalated"
    BLOCKED = "blocked"

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class CustomerType(str, Enum):
    INDIVIDUAL = "individual"
    CORPORATE = "corporate"
    PEP = "pep"
    HIGH_RISK = "high_risk"

class EDDTrigger(str, Enum):
    """Enhanced Due Diligence triggers"""
    PEP_STATUS = "pep_status"
    HIGH_RISK_JURISDICTION = "high_risk_jurisdiction"
    SANCTIONS_MATCH = "sanctions_match"
    COMPLEX_OWNERSHIP = "complex_ownership"
    LARGE_TRANSACTION = "large_transaction"
    UNUSUAL_ACTIVITY = "unusual_activity"
    SOURCE_OF_FUNDS = "source_of_funds"
    ADVERSE_MEDIA = "adverse_media"

class OnboardingStatus(str, Enum):
    """Customer onboarding status"""
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    PENDING_DOCUMENTS = "pending_documents"
    EDD_REQUIRED = "edd_required"
    APPROVED = "approved"
    APPROVED_RESTRICTED = "approved_restricted"
    REJECTED = "rejected"
    SUSPENDED = "suspended"

class AlertType(str, Enum):
    """Alert types for monitoring"""
    TRANSACTION_LIMIT = "transaction_limit"
    VELOCITY_THRESHOLD = "velocity_threshold"
    UNUSUAL_PATTERN = "unusual_pattern"
    SANCTIONS_HIT = "sanctions_hit"
    PEP_ACTIVITY = "pep_activity"
    GEOGRAPHIC_RISK = "geographic_risk"
    STRUCTURING = "structuring"

class MonitoringTrigger(str, Enum):
    """Monitoring triggers"""
    AMOUNT_THRESHOLD = "amount_threshold"
    FREQUENCY_PATTERN = "frequency_pattern"
    CROSS_BORDER = "cross_border"
    UNUSUAL_TIMING = "unusual_timing"
    CASH_INTENSIVE = "cash_intensive"
    HIGH_RISK_COUNTERPARTY = "high_risk_counterparty"

class InvestigationType(str, Enum):
    """Investigation types"""
    EDD = "enhanced_due_diligence"
    SAR = "suspicious_activity_report"
    SANCTIONS_REVIEW = "sanctions_review"
    NETWORK_ANALYSIS = "network_analysis"
    BEHAVIORAL_ANALYSIS = "behavioral_analysis"
    COMPLIANCE_REVIEW = "compliance_review"

# Todo Management Schemas
class KYCTodoItem(BaseModel):
    """Individual todo item for KYC workflow tracking"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str = Field(description="Clear, actionable task description")
    active_form: str = Field(description="Present continuous form for in-progress display")
    status: Literal["pending", "in_progress", "completed"] = "pending"
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    assigned_supervisor: Optional[str] = None
    created_timestamp: datetime = Field(default_factory=datetime.now)
    completed_timestamp: Optional[datetime] = None
    dependencies: List[str] = Field(default_factory=list)
    findings: List[str] = Field(default_factory=list)

class KYCTodoManagement(BaseModel):
    """Master Supervisor todo list management"""
    original_inquiry: str
    inquiry_complexity: Literal["simple", "moderate", "complex", "critical"]
    todos: List[KYCTodoItem] = Field(default_factory=list)
    completion_criteria: List[str] = Field(default_factory=list)
    inquiry_status: Literal["planning", "executing", "reviewing", "completed"] = "planning"
    overall_progress_percentage: float = 0.0

class AgentDecision(BaseModel):
    """Individual agent decision with reasoning"""
    agent_name: str
    decision_type: str
    decision_outcome: str
    reasoning: List[str]
    confidence_score: float = Field(ge=0.0, le=1.0)
    timestamp: datetime
    supporting_evidence: Optional[Dict[str, Any]] = None
    human_review_required: bool = False

class AgentAction(BaseModel):
    """Action taken by an agent"""
    agent_name: str
    action_type: str
    action_description: str
    parameters: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    timestamp: datetime
    success: bool = True
    error_message: Optional[str] = None

class CustomerProfile(BaseModel):
    """Enhanced customer profile for agent analysis"""
    customer_id: str
    customer_type: CustomerType
    risk_category: RiskLevel
    kyc_status: str
    
    # Personal/Corporate Information
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[Dict[str, str]] = None
    company_info: Optional[Dict[str, Any]] = None
    
    # Risk Factors
    pep_status: bool = False
    sanctions_matches: List[str] = Field(default_factory=list)
    adverse_media_matches: List[str] = Field(default_factory=list)
    high_risk_jurisdiction: bool = False
    
    # Financial Information
    declared_source_of_wealth: Optional[str] = None
    declared_source_of_funds: Optional[str] = None
    annual_income_range: Optional[str] = None
    investment_objectives: Optional[str] = None
    
    # Trading Profile
    preferred_metals: List[str] = Field(default_factory=list)
    trading_experience: Optional[str] = None
    annual_trading_limit: Optional[float] = None
    
    # Compliance History
    previous_sars: int = 0
    compliance_violations: List[str] = Field(default_factory=list)
    last_review_date: Optional[datetime] = None
    next_review_due: Optional[datetime] = None

class TransactionData(BaseModel):
    """Transaction information for monitoring and analysis"""
    transaction_id: str
    customer_id: str
    transaction_type: str  # buy, sell, storage, delivery
    
    # Financial Details
    amount: float
    currency: str = "USD"
    payment_method: str
    
    # Precious Metals Details
    metal_type: str  # gold, silver, platinum, palladium
    quantity: float
    product_description: str
    
    # Geographic and Delivery
    transaction_location: Optional[str] = None
    delivery_address: Optional[str] = None
    cross_border: bool = False
    
    # Timing
    transaction_date: datetime
    settlement_date: Optional[datetime] = None
    
    # Risk Indicators
    cash_equivalent: bool = False
    unusual_patterns: List[str] = Field(default_factory=list)
    velocity_flags: List[str] = Field(default_factory=list)

class KYCVerificationResult(BaseModel):
    """Results from third-party KYC verification"""
    provider: str  # "onfido", "sumsub"
    verification_id: str
    status: str
    overall_result: str
    
    # Verification Components
    identity_verification: Dict[str, Any]
    address_verification: Dict[str, Any] 
    document_verification: Dict[str, Any]
    biometric_verification: Optional[Dict[str, Any]] = None
    
    # Screening Results
    pep_screening: Dict[str, Any]
    sanctions_screening: Dict[str, Any]
    adverse_media_screening: Dict[str, Any]
    
    # Risk Assessment
    risk_score: Optional[float] = None
    risk_flags: List[str] = Field(default_factory=list)
    
    # Processing Info
    verification_date: datetime
    confidence_score: float
    manual_review_required: bool = False

class ComplianceFlags(BaseModel):
    """Compliance flags and alerts"""
    transaction_flags: List[str] = Field(default_factory=list)
    customer_flags: List[str] = Field(default_factory=list)
    regulatory_flags: List[str] = Field(default_factory=list)
    system_flags: List[str] = Field(default_factory=list)

class HITLRequest(BaseModel):
    """Human-in-the-Loop approval request"""
    request_id: str
    request_type: str
    priority: Literal["low", "medium", "high", "critical"]
    
    # Context
    customer_id: Optional[str] = None
    transaction_id: Optional[str] = None
    case_description: str
    
    # Agent Recommendation
    recommended_action: str
    agent_reasoning: List[str]
    supporting_evidence: Dict[str, Any]
    confidence_score: float
    
    # Approval Requirements
    required_approval_level: str
    estimated_review_time: Optional[str] = None
    
    # Status
    status: Literal["pending", "approved", "rejected", "escalated"] = "pending"
    assigned_reviewer: Optional[str] = None
    review_deadline: Optional[datetime] = None

class InvestigationContext(BaseModel):
    """Context for investigation agents"""
    case_id: str
    investigation_type: str
    priority: RiskLevel
    
    # Subjects
    primary_customer_id: str
    related_customers: List[str] = Field(default_factory=list)
    related_transactions: List[str] = Field(default_factory=list)
    
    # Evidence
    suspicious_indicators: List[str] = Field(default_factory=list)
    evidence_collected: List[Dict[str, Any]] = Field(default_factory=list)
    timeline_events: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Analysis
    pattern_analysis: Optional[Dict[str, Any]] = None
    risk_assessment: Optional[Dict[str, Any]] = None
    regulatory_implications: List[str] = Field(default_factory=list)
    
    # Outcomes
    sar_recommended: bool = False
    account_restrictions_recommended: bool = False
    relationship_termination_recommended: bool = False

class UserQuery(BaseModel):
    """User query for compliance/policy questions"""
    query_id: str
    user_id: str
    query_text: str
    query_type: Literal["compliance", "policy", "legal", "customer_report", "general"]
    
    # Context
    customer_id: Optional[str] = None
    transaction_id: Optional[str] = None
    case_id: Optional[str] = None
    
    # Processing
    processed_query: Optional[str] = None
    search_terms: List[str] = Field(default_factory=list)
    knowledge_domains: List[str] = Field(default_factory=list)
    
    # Response
    response_generated: bool = False
    response_text: Optional[str] = None
    source_documents: List[str] = Field(default_factory=list)
    confidence_score: Optional[float] = None

class KYCAgentState(BaseModel):
    """Comprehensive state for all KYC agent workflows"""
    
    # Request Identification
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request_type: RequestType
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Workflow Management
    current_supervisor: str = ""
    current_agent: str = ""
    workflow_status: WorkflowStatus = WorkflowStatus.INITIATED
    workflow_path: List[str] = Field(default_factory=list)
    
    # Todo Management
    todo_management: Optional[KYCTodoManagement] = None
    current_todos: List[KYCTodoItem] = Field(default_factory=list)
    
    # Risk and Decision Context
    risk_level: RiskLevel = RiskLevel.MEDIUM
    hitl_required: bool = False
    account_blocked: bool = False
    processing_priority: Literal["low", "medium", "high", "critical"] = "medium"
    
    # Core Data
    customer_profile: Optional[CustomerProfile] = None
    transaction_data: Optional[TransactionData] = None
    kyc_results: Optional[KYCVerificationResult] = None
    
    # Agent Intelligence
    decisions_made: List[AgentDecision] = Field(default_factory=list)
    actions_taken: List[AgentAction] = Field(default_factory=list)
    next_actions: List[str] = Field(default_factory=list)
    reasoning_chain: List[str] = Field(default_factory=list)
    
    # Communication and Queries
    user_query: Optional[UserQuery] = None
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    communications_sent: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Compliance and Investigation
    compliance_flags: ComplianceFlags = Field(default_factory=ComplianceFlags)
    investigation_context: Optional[InvestigationContext] = None
    hitl_requests: List[HITLRequest] = Field(default_factory=list)
    
    # Enhanced Due Diligence
    edd_required: bool = False
    edd_triggers: List[str] = Field(default_factory=list)
    edd_completion_status: Optional[str] = None
    
    # Reporting
    sar_recommended: bool = False
    sar_reasoning: List[str] = Field(default_factory=list)
    reports_generated: List[str] = Field(default_factory=list)
    
    # System Metadata
    processing_time_ms: Optional[int] = None
    confidence_score: float = 0.0
    error_messages: List[str] = Field(default_factory=list)
    debug_info: Dict[str, Any] = Field(default_factory=dict)
    
    def add_decision(self, agent_name: str, decision_type: str, outcome: str, 
                    reasoning: List[str], confidence: float = 0.8, 
                    human_review_required: bool = False):
        """Add an agent decision to the state"""
        decision = AgentDecision(
            agent_name=agent_name,
            decision_type=decision_type,
            decision_outcome=outcome,
            reasoning=reasoning,
            confidence_score=confidence,
            timestamp=datetime.now(),
            human_review_required=human_review_required
        )
        self.decisions_made.append(decision)
        
    def add_action(self, agent_name: str, action_type: str, description: str,
                  parameters: Dict[str, Any], result: Optional[Dict[str, Any]] = None,
                  success: bool = True, error_message: Optional[str] = None):
        """Add an agent action to the state"""
        action = AgentAction(
            agent_name=agent_name,
            action_type=action_type,
            action_description=description,
            parameters=parameters,
            result=result,
            timestamp=datetime.now(),
            success=success,
            error_message=error_message
        )
        self.actions_taken.append(action)
        
    def add_reasoning(self, reasoning: str):
        """Add reasoning step to the chain"""
        self.reasoning_chain.append(f"[{datetime.now().isoformat()}] {reasoning}")
    
    def add_todo(self, content: str, active_form: str, priority: str = "medium", 
                assigned_supervisor: Optional[str] = None, dependencies: List[str] = None) -> str:
        """Add a new todo item to the workflow"""
        todo = KYCTodoItem(
            content=content,
            active_form=active_form,
            priority=priority,
            assigned_supervisor=assigned_supervisor,
            dependencies=dependencies or []
        )
        self.current_todos.append(todo)
        return todo.id
    
    def update_todo_status(self, todo_id: str, status: str, findings: List[str] = None):
        """Update the status of a specific todo item"""
        for todo in self.current_todos:
            if todo.id == todo_id:
                todo.status = status
                if status == "completed":
                    todo.completed_timestamp = datetime.now()
                if findings:
                    todo.findings.extend(findings)
                break
    
    def get_pending_todos(self) -> List[KYCTodoItem]:
        """Get all pending todo items"""
        return [todo for todo in self.current_todos if todo.status == "pending"]
    
    def get_in_progress_todos(self) -> List[KYCTodoItem]:
        """Get all in-progress todo items"""
        return [todo for todo in self.current_todos if todo.status == "in_progress"]
    
    def calculate_progress_percentage(self) -> float:
        """Calculate overall progress based on completed todos"""
        if not self.current_todos:
            return 0.0
        completed_count = len([todo for todo in self.current_todos if todo.status == "completed"])
        return (completed_count / len(self.current_todos)) * 100.0
        
    def requires_hitl_approval(self) -> bool:
        """Check if current state requires human approval"""
        return (
            self.hitl_required or 
            self.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL] or
            self.account_blocked or
            self.sar_recommended or
            any(decision.human_review_required for decision in self.decisions_made)
        )
        
    def escalate_to_human(self, reason: str, approval_level: str = "compliance_manager"):
        """Escalate workflow to human review"""
        self.workflow_status = WorkflowStatus.PENDING_HITL
        self.hitl_required = True
        self.add_reasoning(f"Escalating to human review: {reason}")
        
        # Create HITL request
        hitl_request = HITLRequest(
            request_id=f"HITL-{self.request_id}",
            request_type=self.request_type.value,
            priority=self.processing_priority,
            customer_id=self.customer_profile.customer_id if self.customer_profile else None,
            case_description=reason,
            recommended_action="review_required",
            agent_reasoning=self.reasoning_chain[-5:],  # Last 5 reasoning steps
            supporting_evidence={"decisions": [d.dict() for d in self.decisions_made[-3:]]},
            confidence_score=self.confidence_score,
            required_approval_level=approval_level
        )
        
        self.hitl_requests.append(hitl_request)

# Specialized state models for specific agent types

class OnboardingAgentState(KYCAgentState):
    """Extended state for onboarding agents"""
    documents_collected: List[str] = Field(default_factory=list)
    verification_sessions: List[str] = Field(default_factory=list)
    onboarding_stage: str = "initiated"
    approval_status: Optional[str] = None

class MonitoringAgentState(KYCAgentState):
    """Extended state for monitoring agents"""
    monitoring_alerts: List[str] = Field(default_factory=list)
    pattern_matches: List[Dict[str, Any]] = Field(default_factory=list)
    threshold_breaches: List[Dict[str, Any]] = Field(default_factory=list)
    monitoring_period: Optional[str] = None

class InvestigationAgentState(KYCAgentState):
    """Extended state for investigation agents"""
    evidence_score: float = 0.0
    investigation_timeline: List[Dict[str, Any]] = Field(default_factory=list)
    witness_statements: List[str] = Field(default_factory=list)
    regulatory_citations: List[str] = Field(default_factory=list)

class CommunicationAgentState(KYCAgentState):
    """Extended state for communication agents"""
    message_templates_used: List[str] = Field(default_factory=list)
    customer_responses: List[Dict[str, Any]] = Field(default_factory=list)
    follow_up_scheduled: List[Dict[str, Any]] = Field(default_factory=list)
    approval_status: str = "pending"

# Factory functions for creating specific state instances

def create_onboarding_state(customer_profile: CustomerProfile) -> OnboardingAgentState:
    """Create initial state for customer onboarding"""
    return OnboardingAgentState(
        request_type=RequestType.ONBOARDING,
        customer_profile=customer_profile,
        current_supervisor="onboarding_supervisor",
        onboarding_stage="document_collection"
    )

def create_transaction_monitoring_state(
    customer_profile: CustomerProfile, 
    transaction_data: TransactionData
) -> MonitoringAgentState:
    """Create state for transaction monitoring"""
    return MonitoringAgentState(
        request_type=RequestType.TRANSACTION,
        customer_profile=customer_profile,
        transaction_data=transaction_data,
        current_supervisor="monitoring_supervisor"
    )

def create_query_state(user_query: UserQuery, customer_profile: Optional[CustomerProfile] = None) -> CommunicationAgentState:
    """Create state for user query processing"""
    return CommunicationAgentState(
        request_type=RequestType.QUERY,
        user_query=user_query,
        customer_profile=customer_profile,
        current_supervisor="communication_supervisor"
    )

def create_investigation_state(
    customer_profile: CustomerProfile,
    investigation_context: InvestigationContext
) -> InvestigationAgentState:
    """Create state for investigation workflows"""
    return InvestigationAgentState(
        request_type=RequestType.INVESTIGATION,
        customer_profile=customer_profile,
        investigation_context=investigation_context,
        current_supervisor="investigation_supervisor",
        risk_level=RiskLevel.HIGH,
        hitl_required=True
    )