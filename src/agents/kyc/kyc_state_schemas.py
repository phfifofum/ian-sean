"""
KYC Agent State Schemas for High Agency Scenarios
Comprehensive Pydantic models for all agent states and data flows
"""

from typing import Dict, List, Any, Optional, Literal, Union, Annotated
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import uuid
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
import operator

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

class ComplianceFlags(TypedDict):
    """Compliance flags and alerts"""
    transaction_flags: List[str]
    customer_flags: List[str]
    regulatory_flags: List[str]
    system_flags: List[str]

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

class UserQuery(TypedDict):
    """User query for compliance/policy questions"""
    query_id: str
    user_id: str
    query_text: str
    query_type: Literal["compliance", "policy", "legal", "customer_report", "general"]
    
    # Context
    customer_id: Optional[str]
    transaction_id: Optional[str]
    case_id: Optional[str]
    
    # Processing
    processed_query: Optional[str]
    search_terms: List[str]
    knowledge_domains: List[str]
    
    # Response
    response_generated: bool
    response_text: Optional[str]
    source_documents: List[str]
    confidence_score: Optional[float]

class KYCAgentState(TypedDict):
    """LangGraph recommended TypedDict state for all KYC agent workflows"""
    
    # LangGraph Messages State (Recommended Pattern)
    messages: Annotated[List[AnyMessage], add_messages]
    
    # Request Identification - single values, only set once
    request_id: str
    request_type: RequestType
    timestamp: datetime
    
    # Workflow Management - may be updated by multiple nodes
    current_supervisor: str
    current_agent: str
    workflow_status: WorkflowStatus
    workflow_path: Annotated[List[str], operator.add]  # Multiple nodes can add to path
    workflow_stage: str
    
    # Master Supervisor Orchestration
    master_plan: str
    todos: Annotated[List[str], operator.add]  # Multiple nodes can add todos
    delegation_targets: Annotated[List[str], operator.add]
    delegated_results: Dict[str, Any]
    assimilated_output: str
    all_decisions: Annotated[List[Any], operator.add]
    final_output: str
    final_decisions: Annotated[List[Any], operator.add]
    explanation: str
    
    # Todo Management
    todo_management: Optional[KYCTodoManagement]
    current_todos: Annotated[List[KYCTodoItem], operator.add]  # Multiple nodes can add todos
    todo_status: str
    additional_delegation_targets: Annotated[List[str], operator.add]
    
    # Risk and Decision Context
    risk_level: RiskLevel
    hitl_required: bool
    account_blocked: bool
    processing_priority: Literal["low", "medium", "high", "critical"]
    
    # Core Data
    customer_profile: Optional[CustomerProfile]
    transaction_data: Optional[TransactionData]
    kyc_results: Optional[KYCVerificationResult]
    
    # Agent Intelligence - multiple nodes add to these lists
    decisions_made: Annotated[List[AgentDecision], operator.add]
    actions_taken: Annotated[List[AgentAction], operator.add]
    next_actions: Annotated[List[str], operator.add]
    reasoning_chain: Annotated[List[str], operator.add]  # This was the key causing the error
    
    # Communication and Queries
    user_query: Optional[UserQuery]
    communications_sent: Annotated[List[Dict[str, Any]], operator.add]
    
    # Search and Knowledge Management
    search_references: Annotated[List[Dict[str, Any]], operator.add]  # Search results from Elasticsearch/Neo4j
    search_results: Dict[str, Any]  # Unified search results structure for UI display
    
    # Compliance and Investigation
    compliance_flags: ComplianceFlags
    investigation_context: Optional[Dict[str, Any]]  # Will convert InvestigationContext later
    hitl_requests: Annotated[List[Dict[str, Any]], operator.add]  # Multiple nodes can add requests
    
    # Enhanced Due Diligence
    edd_required: bool
    edd_triggers: Annotated[List[str], operator.add]  # Multiple nodes can add triggers
    edd_completion_status: Optional[str]
    
    # Output and Results
    output: str
    
    # Reporting
    sar_recommended: bool
    sar_reasoning: Annotated[List[str], operator.add]
    reports_generated: Annotated[List[str], operator.add]
    
    # System Metadata
    processing_time_ms: Optional[int]
    confidence_score: float
    error_messages: Annotated[List[str], operator.add]
    debug_info: Dict[str, Any]


# Helper functions for KYC state management (TypedDict can't have methods)
def add_decision_to_state(state: KYCAgentState, agent_name: str, decision_type: str, outcome: str, 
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
    state["decisions_made"].append(decision)

def add_action_to_state(state: KYCAgentState, agent_name: str, action_type: str, description: str,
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
    state["actions_taken"].append(action)

def add_reasoning_to_state(state: KYCAgentState, reasoning: str):
    """Add reasoning step to the chain - works with Annotated[List[str], operator.add]"""
    formatted_reasoning = f"[{datetime.now().isoformat()}] {reasoning}"
    # For Annotated lists with operator.add, we still append to the existing list
    # The reducer will handle concurrent updates
    if "reasoning_chain" not in state:
        state["reasoning_chain"] = []
    state["reasoning_chain"].append(formatted_reasoning)

def add_todo_to_state(state: KYCAgentState, content: str, active_form: str, priority: str = "medium", 
                     assigned_supervisor: Optional[str] = None, dependencies: List[str] = None) -> str:
    """Add a new todo item to the workflow"""
    todo = KYCTodoItem(
        content=content,
        active_form=active_form,
        priority=priority,
        assigned_supervisor=assigned_supervisor,
        dependencies=dependencies or []
    )
    state["current_todos"].append(todo)
    return todo.id

def get_pending_todos_from_state(state: KYCAgentState) -> List[KYCTodoItem]:
    """Get all pending todos from state"""
    return [todo for todo in state.get("current_todos", []) if todo.status == "pending"]

def update_workflow_status(state: KYCAgentState, status: WorkflowStatus):
    """Update workflow status in state"""
    state["workflow_status"] = status

# Note: TypedDict doesn't support inheritance like Pydantic BaseModel
# All specialized fields are included in the main KYCAgentState

# Factory function for creating initial KYC state
def create_kyc_state(
    request_type: RequestType,
    user_query: Optional[UserQuery] = None,
    customer_profile: Optional[CustomerProfile] = None,
    transaction_data: Optional[TransactionData] = None
) -> KYCAgentState:
    """Create initial KYC state with proper defaults for LangGraph"""
    return {
        # LangGraph Messages State
        "messages": [],
        
        # Request Identification
        "request_id": str(uuid.uuid4()),
        "request_type": request_type,
        "timestamp": datetime.now(),
        
        # Workflow Management
        "current_supervisor": "",
        "current_agent": "",
        "workflow_status": WorkflowStatus.INITIATED,
        "workflow_path": [],
        "workflow_stage": "initial",
        
        # Master Supervisor Orchestration
        "master_plan": "",
        "todos": [],
        "delegation_targets": [],
        "delegated_results": {},
        "assimilated_output": "",
        "all_decisions": [],
        "final_output": "",
        "final_decisions": [],
        "explanation": "",
        
        # Todo Management
        "todo_management": None,
        "current_todos": [],
        "todo_status": "",
        "additional_delegation_targets": [],
        
        # Risk and Decision Context
        "risk_level": RiskLevel.MEDIUM,
        "hitl_required": False,
        "account_blocked": False,
        "processing_priority": "medium",
        
        # Core Data
        "customer_profile": customer_profile,
        "transaction_data": transaction_data,
        "kyc_results": None,
        
        # Agent Intelligence
        "decisions_made": [],
        "actions_taken": [],
        "next_actions": [],
        "reasoning_chain": [],
        
        # Communication and Queries
        "user_query": user_query,
        "communications_sent": [],
        
        # Search and Knowledge Management
        "search_references": [],
        "search_results": {},
        
        # Compliance and Investigation
        "compliance_flags": {
            "transaction_flags": [],
            "customer_flags": [],
            "regulatory_flags": [],
            "system_flags": []
        },
        "investigation_context": None,
        "hitl_requests": [],
        
        # Enhanced Due Diligence
        "edd_required": False,
        "edd_triggers": [],
        "edd_completion_status": None,
        
        # Output and Results
        "output": "",
        
        # Reporting
        "sar_recommended": False,
        "sar_reasoning": [],
        "reports_generated": [],
        
        # System Metadata
        "processing_time_ms": None,
        "confidence_score": 0.0,
        "error_messages": [],
        "debug_info": {},
    }

