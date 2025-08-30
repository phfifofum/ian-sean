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
import json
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
    """Comprehensive customer profile matching unified PostgreSQL schema"""
    # Primary identification
    id: Optional[str] = None
    customer_number: Optional[str] = None
    customer_id: Optional[str] = None  # For backward compatibility
    customer_type: CustomerType
    
    # Personal Information
    first_name: Optional[str] = None
    middle_name: Optional[str] = None
    last_name: Optional[str] = None
    name: Optional[str] = None  # Computed field for backward compatibility
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    place_of_birth: Optional[str] = None
    
    # Corporate Information
    company_name: Optional[str] = None
    incorporation_date: Optional[datetime] = None
    jurisdiction_of_incorporation: Optional[str] = None
    company_registration_number: Optional[str] = None
    company_info: Optional[Dict[str, Any]] = None  # Backward compatibility
    
    # Contact Information
    email: Optional[str] = None
    phone: Optional[str] = None
    phone_secondary: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    address: Optional[Dict[str, str]] = None  # Backward compatibility
    
    # Mailing Address (if different)
    mailing_same_as_primary: bool = True
    mailing_address_line1: Optional[str] = None
    mailing_address_line2: Optional[str] = None
    mailing_city: Optional[str] = None
    mailing_postal_code: Optional[str] = None
    mailing_country: Optional[str] = None
    
    # Employment & Financial Information
    occupation: Optional[str] = None
    employer_name: Optional[str] = None
    employer_address: Optional[str] = None
    employment_status: Optional[str] = None
    annual_income_range: Optional[str] = None
    net_worth_range: Optional[str] = None
    declared_source_of_wealth: Optional[str] = None
    source_of_wealth: Optional[str] = None
    declared_source_of_funds: Optional[str] = None
    source_of_funds: Optional[str] = None
    
    # Trading Profile
    trading_experience: Optional[str] = None
    investment_objectives: Optional[str] = None
    preferred_metals: List[str] = Field(default_factory=list)
    storage_preferences: Optional[str] = None
    risk_tolerance: Optional[str] = None
    expected_trading_frequency: Optional[str] = None
    expected_monthly_volume: Optional[float] = None
    annual_trading_limit: Optional[float] = None
    single_transaction_limit: Optional[float] = None
    
    # Account Status
    account_status: Optional[str] = None
    account_tier: Optional[str] = None
    relationship_start_date: Optional[datetime] = None
    relationship_end_date: Optional[datetime] = None
    
    # KYC Process Status
    kyc_status: str
    kyc_started_at: Optional[datetime] = None
    kyc_completed_at: Optional[datetime] = None
    kyc_approved_by: Optional[str] = None
    kyc_rejected_by: Optional[str] = None
    kyc_rejection_reason: Optional[str] = None
    kyc_notes: Optional[str] = None
    verification_level: Optional[str] = None
    
    # Risk Assessment
    risk_category: RiskLevel
    risk_level: Optional[str] = None
    risk_score: Optional[int] = None
    risk_factors: List[str] = Field(default_factory=list)
    risk_assessment_date: Optional[datetime] = None
    risk_assessment_notes: Optional[str] = None
    
    # Identity Verification
    identity_verified: bool = False
    identity_verification_status: Optional[str] = None
    identity_verification_method: Optional[str] = None
    identity_documents: List[Dict[str, Any]] = Field(default_factory=list)
    identity_verification_date: Optional[datetime] = None
    identity_verified_by: Optional[str] = None
    identity_verification_score: Optional[int] = None
    
    # Address Verification
    address_verified: bool = False
    address_verification_status: Optional[str] = None
    address_verification_method: Optional[str] = None
    address_documents: List[Dict[str, Any]] = Field(default_factory=list)
    address_verification_date: Optional[datetime] = None
    
    # Source of Wealth/Funds Verification
    source_verification_status: Optional[str] = None
    source_documentation_received: List[Dict[str, Any]] = Field(default_factory=list)
    source_verification_date: Optional[datetime] = None
    
    # PEP (Politically Exposed Person) Status
    is_pep: bool = False
    pep_status: bool = False  # Backward compatibility
    pep_category: Optional[str] = None
    pep_position: Optional[str] = None
    pep_country: Optional[str] = None
    pep_screening_status: Optional[str] = None
    pep_screening_result: Optional[str] = None
    pep_matches: List[Dict[str, Any]] = Field(default_factory=list)
    pep_screening_date: Optional[datetime] = None
    pep_verification_date: Optional[datetime] = None
    pep_notes: Optional[str] = None
    
    # Sanctions & Watchlist Screening
    sanctions_screened: bool = False
    sanctions_screening_status: Optional[str] = None
    sanctions_screening_result: Optional[str] = None
    sanctions_screening_date: Optional[datetime] = None
    sanctions_match_found: bool = False
    sanctions_matches: List[str] = Field(default_factory=list)  # Backward compatibility
    sanctions_match_details: List[Dict[str, Any]] = Field(default_factory=list)
    
    watchlist_screened: bool = False
    adverse_media_screening_status: Optional[str] = None
    adverse_media_screening_result: Optional[str] = None
    adverse_media_matches: List[str] = Field(default_factory=list)
    adverse_media_match_details: List[Dict[str, Any]] = Field(default_factory=list)
    adverse_media_screening_date: Optional[datetime] = None
    high_risk_jurisdiction: bool = False
    
    # Enhanced Due Diligence (EDD)
    edd_required: bool = False
    edd_completed: bool = False
    edd_reason: Optional[str] = None
    edd_status: Optional[str] = None
    edd_completion_date: Optional[datetime] = None
    edd_triggers: List[str] = Field(default_factory=list)
    edd_documents: List[Dict[str, Any]] = Field(default_factory=list)
    edd_findings: Optional[str] = None
    edd_notes: Optional[str] = None
    
    # Third-Party Verification Services
    sumsub_applicant_id: Optional[str] = None
    sumsub_check_ids: List[str] = Field(default_factory=list)
    sumsub_status: Optional[str] = None
    sumsub_result: Optional[str] = None
    sumsub_review_status: Optional[str] = None
    sumsub_rejection_labels: List[str] = Field(default_factory=list)
    sumsub_verification_level: Optional[str] = None
    sumsub_webhook_received: Optional[datetime] = None
    sumsub_last_sync: Optional[datetime] = None
    sumsub_webhook_data: Dict[str, Any] = Field(default_factory=dict)
    
    # Trading Limits and Restrictions
    trading_limits_applied: bool = False
    credit_limit: Optional[float] = None
    restricted_products: List[str] = Field(default_factory=list)
    restricted_countries: List[str] = Field(default_factory=list)
    
    # Monitoring and Review
    periodic_review_required: bool = True
    next_review_date: Optional[datetime] = None
    next_review_due: Optional[datetime] = None  # Backward compatibility
    last_review_date: Optional[datetime] = None
    review_frequency_months: Optional[int] = None
    
    # Document Management
    document_folder_path: Optional[str] = None
    encrypted_document_refs: List[Dict[str, Any]] = Field(default_factory=list)
    document_retention_date: Optional[datetime] = None
    uploaded_documents: List[Dict[str, Any]] = Field(default_factory=list)
    document_verification_status: Dict[str, str] = Field(default_factory=dict)
    missing_documents: List[str] = Field(default_factory=list)
    
    # Communication Preferences & History
    communication_method: Optional[str] = None
    marketing_consent: bool = False
    price_alert_consent: bool = True
    communication_history: List[Dict[str, Any]] = Field(default_factory=list)
    last_contact_date: Optional[datetime] = None
    
    # Customer Response Management
    customer_notified: bool = False
    notification_date: Optional[datetime] = None
    customer_response_required: bool = False
    customer_response_deadline: Optional[datetime] = None
    customer_response_received: bool = False
    
    # Compliance & Regulatory
    compliance_status: Optional[str] = None
    compliance_notes: Optional[str] = None
    aml_status: Optional[str] = None
    cdd_completed: bool = False
    cdd_completion_date: Optional[datetime] = None
    regulatory_requirements: List[str] = Field(default_factory=list)
    internal_risk_notes: Optional[str] = None
    special_handling_instructions: Optional[str] = None
    compliance_violations: List[str] = Field(default_factory=list)  # Backward compatibility
    
    # Regulatory Reporting
    regulatory_reporting_required: bool = False
    sar_filed: bool = False
    sar_filing_date: Optional[datetime] = None
    other_regulatory_filings: List[Dict[str, Any]] = Field(default_factory=list)
    previous_sars: int = 0  # Backward compatibility
    
    # Agent & Workflow Information
    assigned_agent_id: Optional[str] = None
    workflow_state: Optional[str] = None
    workflow_history: List[Dict[str, Any]] = Field(default_factory=list)
    current_workflow_step: Optional[str] = None
    workflow_notes: Optional[str] = None
    pending_approval_by: Optional[str] = None
    approved_by: Optional[str] = None
    approval_date: Optional[datetime] = None
    approval_notes: Optional[str] = None
    rejection_date: Optional[datetime] = None
    
    # System Integration
    external_kyc_reference: Optional[str] = None
    third_party_risk_scores: Dict[str, float] = Field(default_factory=dict)
    status_change_history: List[Dict[str, Any]] = Field(default_factory=list)
    
    # System & Metadata
    data_source: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    referral_source: Optional[str] = None
    utm_parameters: Dict[str, str] = Field(default_factory=dict)
    
    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    last_modified_by: Optional[str] = None
    version: int = 1
    
    # Soft Delete
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[str] = None
    
    def get_full_name(self) -> str:
        """Get customer's full name"""
        if self.name:
            return self.name
        
        name_parts = []
        if self.first_name:
            name_parts.append(self.first_name)
        if self.middle_name:
            name_parts.append(self.middle_name)
        if self.last_name:
            name_parts.append(self.last_name)
        
        return " ".join(name_parts) if name_parts else self.company_name or "Unknown"
    
    def get_primary_address(self) -> Dict[str, str]:
        """Get primary address as dictionary"""
        return {
            "line1": self.address_line1 or "",
            "line2": self.address_line2 or "",
            "city": self.city or "",
            "postal_code": self.postal_code or "",
            "country": self.country or ""
        }
    
    def is_high_risk(self) -> bool:
        """Check if customer is considered high risk"""
        return (
            self.risk_category in [RiskLevel.HIGH, RiskLevel.CRITICAL] or
            self.is_pep or
            self.sanctions_match_found or
            self.edd_required or
            self.high_risk_jurisdiction
        )
    
    def needs_review(self) -> bool:
        """Check if customer needs periodic review"""
        if not self.next_review_date:
            return False
        return datetime.now().date() >= self.next_review_date.date()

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
    """Enhanced results from third-party KYC verification with unified schema support"""
    provider: str  # "sumsub", "onfido" (no mock allowed)
    verification_id: str
    applicant_id: Optional[str] = None  # Provider-specific applicant ID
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
    
    # Enhanced Screening Details
    pep_matches: List[Dict[str, Any]] = Field(default_factory=list)
    sanctions_matches: List[Dict[str, Any]] = Field(default_factory=list)
    adverse_media_matches: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Risk Assessment
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    risk_flags: List[str] = Field(default_factory=list)
    risk_factors: List[str] = Field(default_factory=list)
    
    # Document Analysis
    documents_analyzed: List[Dict[str, Any]] = Field(default_factory=list)
    document_quality_scores: Dict[str, float] = Field(default_factory=dict)
    document_verification_status: Dict[str, str] = Field(default_factory=dict)
    
    # Rejection and Review Details
    rejection_labels: List[str] = Field(default_factory=list)
    rejection_reasons: List[str] = Field(default_factory=list)
    manual_review_required: bool = False
    review_triggers: List[str] = Field(default_factory=list)
    
    # Processing Info
    verification_date: datetime
    confidence_score: float
    processing_time_seconds: Optional[float] = None
    webhook_data: Optional[Dict[str, Any]] = None
    
    # Integration with Customer Profile
    customer_id: Optional[str] = None
    customer_profile_updated: bool = False
    database_sync_status: Optional[str] = None
    
    # Compliance Implications
    compliance_status: Optional[str] = None
    edd_triggered: bool = False
    edd_triggers: List[str] = Field(default_factory=list)
    regulatory_flags: List[str] = Field(default_factory=list)
    
    def get_overall_risk_level(self) -> str:
        """Determine overall risk level based on verification results"""
        if self.risk_level:
            return self.risk_level
            
        # Determine from screening results
        if self.sanctions_matches or any("high" in flag.lower() for flag in self.risk_flags):
            return "high"
        elif self.pep_matches or self.manual_review_required:
            return "medium"
        elif self.overall_result.lower() == "approved":
            return "low"
        else:
            return "medium"
    
    def requires_edd(self) -> bool:
        """Check if Enhanced Due Diligence is required"""
        return (
            self.edd_triggered or
            bool(self.sanctions_matches) or
            bool(self.pep_matches) or
            self.get_overall_risk_level() in ["high", "critical"] or
            self.manual_review_required
        )
    
    def get_compliance_summary(self) -> Dict[str, Any]:
        """Get compliance summary for customer profile update"""
        return {
            "verification_status": self.status,
            "overall_result": self.overall_result,
            "risk_level": self.get_overall_risk_level(),
            "risk_score": self.risk_score,
            "pep_status": bool(self.pep_matches),
            "sanctions_match": bool(self.sanctions_matches),
            "adverse_media_match": bool(self.adverse_media_matches),
            "edd_required": self.requires_edd(),
            "manual_review_required": self.manual_review_required,
            "verification_date": self.verification_date,
            "confidence_score": self.confidence_score
        }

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
    
    # Core Data - Enhanced with unified schema support
    customer_profile: Optional[CustomerProfile]
    transaction_data: Optional[TransactionData]
    kyc_results: Optional[KYCVerificationResult]
    
    # Database Integration
    customer_database_id: Optional[str]  # PostgreSQL customer table ID
    customer_database_sync_status: str  # "pending", "synced", "failed"
    database_update_required: bool  # Flag for pending database updates
    database_update_fields: Annotated[List[str], operator.add]  # Fields requiring updates
    
    # Context Data - Workflow execution context and intermediate results
    context_data: Dict[str, Any]  # Stores workflow-specific data like assessments, decisions, etc.
    
    # Agent Intelligence - multiple nodes add to these lists
    decisions_made: Annotated[List[AgentDecision], operator.add]
    actions_taken: Annotated[List[AgentAction], operator.add]
    next_actions: Annotated[List[str], operator.add]
    reasoning_chain: Annotated[List[str], operator.add]  # This was the key causing the error
    
    # Communication and Queries
    user_query: Optional[UserQuery]
    communications_sent: Annotated[List[Dict[str, Any]], operator.add]
    
    # Correspondence tracking - shared key for all supervisor levels
    correspondence_log: Annotated[List[Dict[str, Any]], operator.add]
    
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

def add_correspondence_to_state(state: KYCAgentState, direction: str, email_type: str, 
                               from_addr: str, to_addr: str, subject: str, content: str,
                               customer_id: str, workflow_stage: str, agent_name: str,
                               template: Optional[str] = None, status: str = "sent"):
    """Add correspondence entry to the state log"""
    correspondence_entry = {
        "timestamp": datetime.now().isoformat(),
        "direction": direction,  # "inbound", "outbound"
        "type": email_type,      # "email", "sms", "phone", "letter"
        "from": from_addr,
        "to": to_addr,
        "subject": subject,
        "content": content,
        "template": template,
        "status": status,        # "sent", "delivered", "failed", "pending"
        "customer_id": customer_id,
        "workflow_stage": workflow_stage,
        "agent": agent_name
    }
    
    if "correspondence_log" not in state:
        state["correspondence_log"] = []
    state["correspondence_log"].append(correspondence_entry)
    
    # Also add to communications_sent for backward compatibility
    if "communications_sent" not in state:
        state["communications_sent"] = []
    state["communications_sent"].append(correspondence_entry)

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

# Enhanced factory functions for unified schema integration
def create_customer_profile_from_db(db_record: Dict[str, Any]) -> CustomerProfile:
    """Create CustomerProfile from PostgreSQL database record"""
    # Handle JSONB fields
    jsonb_fields = ['preferred_metals', 'risk_factors', 'identity_documents', 
                   'address_documents', 'communication_history', 'workflow_history']
    
    for field in jsonb_fields:
        if field in db_record and isinstance(db_record[field], str):
            try:
                db_record[field] = json.loads(db_record[field])
            except:
                db_record[field] = []
    
    # Map database fields to CustomerProfile
    profile_data = {
        'id': db_record.get('id'),
        'customer_number': db_record.get('customer_number'),
        'customer_id': db_record.get('id'),  # Backward compatibility
        'customer_type': CustomerType(db_record.get('customer_type', 'individual')),
        'first_name': db_record.get('first_name'),
        'middle_name': db_record.get('middle_name'),
        'last_name': db_record.get('last_name'),
        'email': db_record.get('email'),
        'phone': db_record.get('phone'),
        'date_of_birth': db_record.get('date_of_birth'),
        'nationality': db_record.get('nationality'),
        'place_of_birth': db_record.get('place_of_birth'),
        'address_line1': db_record.get('address_line1'),
        'address_line2': db_record.get('address_line2'),
        'city': db_record.get('city'),
        'postal_code': db_record.get('postal_code'),
        'country': db_record.get('country'),
        'occupation': db_record.get('occupation'),
        'employer_name': db_record.get('employer_name'),
        'employment_status': db_record.get('employment_status'),
        'annual_income_range': db_record.get('annual_income_range'),
        'source_of_wealth': db_record.get('source_of_wealth'),
        'source_of_funds': db_record.get('source_of_funds'),
        'trading_experience': db_record.get('trading_experience'),
        'investment_objectives': db_record.get('investment_objectives'),
        'preferred_metals': db_record.get('preferred_metals', []),
        'risk_tolerance': db_record.get('risk_tolerance'),
        'expected_monthly_volume': db_record.get('expected_monthly_volume'),
        'account_status': db_record.get('account_status'),
        'account_tier': db_record.get('account_tier'),
        'kyc_status': db_record.get('kyc_status', 'pending'),
        'risk_category': RiskLevel(db_record.get('risk_level', 'medium')),
        'risk_score': db_record.get('risk_score'),
        'risk_factors': db_record.get('risk_factors', []),
        'identity_verified': db_record.get('identity_verified', False),
        'address_verified': db_record.get('address_verified', False),
        'is_pep': db_record.get('is_pep', False),
        'sanctions_match_found': db_record.get('sanctions_match_found', False),
        'edd_required': db_record.get('edd_required', False),
        'sumsub_applicant_id': db_record.get('sumsub_applicant_id'),
        'created_at': db_record.get('created_at'),
        'updated_at': db_record.get('updated_at')
    }
    
    # Remove None values and create profile
    clean_data = {k: v for k, v in profile_data.items() if v is not None}
    return CustomerProfile(**clean_data)

def create_db_update_from_profile(customer_profile: CustomerProfile) -> Dict[str, Any]:
    """Create database update dict from CustomerProfile"""
    update_data = {}
    
    # Map profile fields to database columns
    field_mappings = {
        'first_name': 'first_name',
        'middle_name': 'middle_name', 
        'last_name': 'last_name',
        'email': 'email',
        'phone': 'phone',
        'kyc_status': 'kyc_status',
        'risk_level': 'risk_level',
        'risk_score': 'risk_score',
        'identity_verified': 'identity_verified',
        'address_verified': 'address_verified',
        'is_pep': 'is_pep',
        'edd_required': 'edd_required',
        'sumsub_applicant_id': 'sumsub_applicant_id',
        'account_status': 'account_status'
    }
    
    for profile_field, db_field in field_mappings.items():
        value = getattr(customer_profile, profile_field, None)
        if value is not None:
            update_data[db_field] = value
    
    # Handle list fields that need JSON serialization
    list_fields = ['preferred_metals', 'risk_factors']
    for field in list_fields:
        value = getattr(customer_profile, field, None)
        if value is not None:
            update_data[field] = value  # Service will handle JSON conversion
    
    return update_data

def create_kyc_result_from_verification(verification_data: Dict[str, Any], provider: str) -> KYCVerificationResult:
    """Create KYCVerificationResult from provider verification data"""
    return KYCVerificationResult(
        provider=provider,
        verification_id=verification_data.get('verification_id', str(uuid.uuid4())),
        applicant_id=verification_data.get('applicant_id'),
        status=verification_data.get('status', 'pending'),
        overall_result=verification_data.get('overall_result', 'pending'),
        identity_verification=verification_data.get('identity_verification', {}),
        address_verification=verification_data.get('address_verification', {}),
        document_verification=verification_data.get('document_verification', {}),
        pep_screening=verification_data.get('pep_screening', {}),
        sanctions_screening=verification_data.get('sanctions_screening', {}),
        adverse_media_screening=verification_data.get('adverse_media_screening', {}),
        risk_score=verification_data.get('risk_score'),
        verification_date=verification_data.get('verification_date', datetime.now()),
        confidence_score=verification_data.get('confidence_score', 0.0),
        webhook_data=verification_data
    )

# Factory function for creating initial KYC state
def create_kyc_state(
    request_type: RequestType,
    user_query: Optional[UserQuery] = None,
    customer_profile: Optional[CustomerProfile] = None,
    transaction_data: Optional[TransactionData] = None,
    customer_database_id: Optional[str] = None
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
        "correspondence_log": [],
        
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
        
        # Database Integration
        "customer_database_id": customer_database_id,
        "customer_database_sync_status": "pending",
        "database_update_required": False,
        "database_update_fields": [],
        
        # Context Data - Initialize empty for workflow execution
        "context_data": {},
        
        # System Metadata
        "processing_time_ms": None,
        "confidence_score": 0.0,
        "error_messages": [],
        "debug_info": {},
    }

# Database integration helper functions
def mark_customer_for_db_update(state: KYCAgentState, fields: List[str]):
    """Mark customer profile for database update"""
    state["database_update_required"] = True
    state["database_update_fields"].extend(fields)
    state["customer_database_sync_status"] = "pending"

def update_customer_profile_in_state(state: KYCAgentState, field_updates: Dict[str, Any]):
    """Update customer profile fields in state and mark for database sync"""
    if not state.get("customer_profile"):
        return
    
    updated_fields = []
    for field, value in field_updates.items():
        if hasattr(state["customer_profile"], field):
            setattr(state["customer_profile"], field, value)
            updated_fields.append(field)
    
    if updated_fields:
        mark_customer_for_db_update(state, updated_fields)
        
    # Log the update
    add_reasoning_to_state(state, f"Updated customer profile fields: {', '.join(updated_fields)}")

def sync_kyc_results_to_profile(state: KYCAgentState) -> bool:
    """Sync KYC verification results to customer profile"""
    if not state.get("kyc_results") or not state.get("customer_profile"):
        return False
    
    kyc_results = state["kyc_results"]
    customer_profile = state["customer_profile"]
    
    # Update profile with verification results
    updates = {
        "identity_verified": kyc_results.overall_result.lower() == "approved",
        "risk_score": kyc_results.risk_score,
        "risk_level": kyc_results.get_overall_risk_level(),
        "is_pep": bool(kyc_results.pep_matches),
        "sanctions_match_found": bool(kyc_results.sanctions_matches),
        "edd_required": kyc_results.requires_edd(),
        "sumsub_applicant_id": kyc_results.applicant_id,
        "verification_level": "enhanced" if kyc_results.requires_edd() else "standard"
    }
    
    # Update KYC status based on results
    if kyc_results.overall_result.lower() == "approved":
        if kyc_results.requires_edd():
            updates["kyc_status"] = "additional_info_required"
        else:
            updates["kyc_status"] = "approved"
    elif kyc_results.overall_result.lower() == "rejected":
        updates["kyc_status"] = "rejected"
    else:
        updates["kyc_status"] = "under_review"
    
    update_customer_profile_in_state(state, updates)
    return True

