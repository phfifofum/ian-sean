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

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import logging
from enum import Enum

# Import workflow logging from main
from src.main import add_workflow_log

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, RequestType, AgentDecision,
    CustomerProfile, RiskLevel, EDDTrigger, OnboardingStatus,
    create_customer_profile_from_db, create_db_update_from_profile,
    create_kyc_result_from_verification, sync_kyc_results_to_profile,
    update_customer_profile_in_state, mark_customer_for_db_update
)
from .email_response_handler import EmailResponseHandler
from .kyc_email_composer import KYCEmailComposer

# Import actual services
try:
    from ...services.customer_database import CustomerDatabaseService
    from ...services.mock_kyc_providers import MockSumsubService as ActualSumsubService
    from ...utils.gmail_service import GmailService
    from ...utils.elastic_and_neo_search import SearchUtil
except ImportError:
    # Fallback for testing
    CustomerDatabaseService = None
    ActualSumsubService = None
    GmailService = None
    SearchUtil = None

# Enhanced services with unified schema integration
class MockKYCDatabaseService:
    async def get_customer_profile(self, customer_id: str):
        # Return realistic mock customer profile with unified schema
        mock_db_record = {
            'id': customer_id,
            'customer_number': f'CU{customer_id[-8:].zfill(8)}',
            'customer_type': 'individual' if 'business' not in customer_id else 'corporate',
            'first_name': 'John' if 'business' not in customer_id else None,
            'last_name': 'Smith' if 'business' not in customer_id else None,
            'company_name': 'Test Corp' if 'business' in customer_id else None,
            'email': f'{customer_id}@example.com',
            'phone': '+44123456789',
            'country': 'GB',
            'nationality': 'GBR',
            'kyc_status': 'pending',
            'risk_level': 'medium',
            'is_pep': False,
            'sanctions_match_found': 'sanctions' in customer_id.lower(),
            'edd_required': False,
            'preferred_metals': ['gold', 'silver'],
            'risk_factors': ['new_customer'],
            'identity_verified': False,
            'address_verified': False,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        return create_customer_profile_from_db(mock_db_record)
    
    async def get_customer_documents(self, customer_id: str):
        # Return mock documents with quality scores
        return {
            "passport": {"quality_score": 0.85, "verified": True},
            "proof_of_address": {"quality_score": 0.75, "verified": False},
            "selfie": {"quality_score": 0.90, "verified": True}
        }
    
    async def check_sanctions_list(self, customer_id: str):
        # Return False unless specifically testing sanctions
        return "sanctions" in customer_id.lower()
    
    async def update_customer_kyc_status(self, customer_id: str, kyc_status: str, notes: str = None) -> bool:
        print(f"Mock: Updated customer {customer_id} KYC status to {kyc_status}")
        if notes:
            print(f"Mock: Notes: {notes}")
        return True
        
    async def update_customer_profile(self, customer_id: str, updates: dict) -> bool:
        print(f"Mock: Updated customer {customer_id} profile: {updates}")
        return True
    
    async def create_customer_account(self, config):
        print(f"Mock: Created account for {config['customer_id']}")
        
    async def update_onboarding_status(self, customer_id: str, status, reasoning: list = None) -> bool:
        print(f"Mock: Updated customer {customer_id} onboarding status to {status}")
        if reasoning:
            print(f"Mock: Reasoning: {reasoning}")
        return True

class MockKYCHITLService:
    async def create_approval_request(self, **kwargs): return {"request_id": "mock_hitl_001"}

class MockKYCGmailService:
    async def generate_intelligent_communication(self, **kwargs): 
        from pydantic import BaseModel
        class MockComm(BaseModel):
            template_id: str = "mock"
            content: str = "Mock communication"
            recipient: str = "customer@example.com"
        return MockComm()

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
        self.llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            temperature=0.1,
            max_tokens=4000
        )
        
        # Service integrations - use actual services if available
        if CustomerDatabaseService:
            self.database_service = CustomerDatabaseService(database_url)
        else:
            self.database_service = MockKYCDatabaseService()
            
        self.hitl_service = MockKYCHITLService()
        
        if GmailService:
            self.gmail_service = GmailService()
        else:
            self.gmail_service = MockKYCGmailService()
            
        if ActualSumsubService:
            self.sumsub_service = ActualSumsubService()
        else:
            self.sumsub_service = MockSumsubService()
            
        if SearchUtil:
            self.search_util = SearchUtil()
        else:
            self.search_util = None
            
        self.onfido_service = MockOnfidoService()  # Keep as mock for now
        
        # Email response handler for customer communications
        self.email_handler = EmailResponseHandler()
        
        # KYC email composer for outbound emails
        self.email_composer = KYCEmailComposer()
        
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
        
        # Build LangGraph workflow
        self.workflow = self._build_onboarding_workflow()
    
    def _build_onboarding_workflow(self) -> StateGraph:
        """Build the onboarding workflow using LangGraph"""
        workflow = StateGraph(KYCAgentState)
        
        # Add nodes for each onboarding stage
        workflow.add_node("assess_documents", self._assess_documents_node)
        workflow.add_node("coordinate_kyc_verification", self._coordinate_kyc_verification_node)
        workflow.add_node("evaluate_risk", self._evaluate_risk_node)
        workflow.add_node("make_decision", self._make_decision_node)
        workflow.add_node("trigger_edd", self._trigger_edd_node)
        workflow.add_node("communicate_decision", self._communicate_decision_node)
        workflow.add_node("handle_customer_response", self._handle_customer_response_node)
        workflow.add_node("setup_account", self._setup_account_node)
        workflow.add_node("escalate_to_human", self._escalate_to_human_node)
        
        # Define workflow edges
        workflow.set_entry_point("assess_documents")
        
        workflow.add_edge("assess_documents", "coordinate_kyc_verification")
        workflow.add_edge("coordinate_kyc_verification", "evaluate_risk")
        
        # Conditional routing from risk evaluation
        workflow.add_conditional_edges(
            "evaluate_risk",
            self._should_trigger_edd,
            {
                "edd": "trigger_edd",
                "decision": "make_decision"
            }
        )
        
        workflow.add_edge("trigger_edd", "escalate_to_human")
        
        # Conditional routing from decision making
        workflow.add_conditional_edges(
            "make_decision",
            self._requires_human_approval,
            {
                "human": "escalate_to_human",
                "automated": "communicate_decision"
            }
        )
        
        workflow.add_edge("escalate_to_human", "communicate_decision")
        
        # Conditional routing from communication decision
        workflow.add_conditional_edges(
            "communicate_decision",
            self._check_for_customer_response,
            {
                "wait_for_response": "handle_customer_response",
                "proceed": "setup_account"
            }
        )
        
        workflow.add_edge("handle_customer_response", "setup_account")
        workflow.add_edge("setup_account", END)
        
        return workflow.compile(checkpointer=MemorySaver())
    
    async def initialize_services(self) -> bool:
        """Initialize database connections and services"""
        try:
            if hasattr(self.database_service, 'initialize'):
                await self.database_service.initialize()
            return True
        except Exception as e:
            logger.error(f"Failed to initialize services: {e}")
            return False
    
    async def process_onboarding_request(self, state: KYCAgentState) -> KYCAgentState:
        """Main entry point for onboarding requests with unified schema support"""
        logger.info(f"=== ONBOARDING SUPERVISOR: Processing Request {state.get('request_id', 'unknown')} ===")
        
        # Initialize services
        await self.initialize_services()
        
        # Update workflow status
        state["workflow_status"] = WorkflowStatus.IN_PROGRESS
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
            state["workflow_status"] = WorkflowStatus.BLOCKED
            add_reasoning_to_state(state, f"Onboarding process failed: {str(e)}")
            state["hitl_required"] = True
            
            return state
    
    async def _load_customer_profile_from_db(self, state: KYCAgentState) -> bool:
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
    
    async def _sync_profile_to_database(self, state: KYCAgentState) -> bool:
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
    
    async def _assess_documents_node(self, state: KYCAgentState) -> KYCAgentState:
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
            
            return state
            
        except Exception as e:
            logger.error(f"Document assessment failed: {e}")
            add_workflow_log(f"📄 Document assessment failed: {e}", "error")
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, f"Document assessment failed: {str(e)}")
            return state
    
    async def _coordinate_kyc_verification_node(self, state: KYCAgentState) -> KYCAgentState:
        """Coordinate verification with KYC providers using dynamic SumSub integration"""
        logger.info("=== Coordinating KYC Provider Verification ===")
        
        customer_profile = state.get("customer_profile")
        if not customer_profile:
            return state
        
        try:
            # Use customer profile from state
            customer = customer_profile
            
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
            
            # Submit to SumSub for dynamic processing
            if hasattr(self.sumsub_service, 'create_verification'):
                result = await self.sumsub_service.create_verification(verification_data)
            else:
                result = await self.sumsub_service.create_verification_session(verification_data)
            
            # Process provider response using enhanced schema
            kyc_result = create_kyc_result_from_verification(result, provider)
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
            
            return state
            
        except Exception as e:
            logger.error(f"KYC verification failed: {e}")
            add_workflow_log(f"🔍 KYC verification failed: {e}", "error")
            from .kyc_state_schemas import add_reasoning_to_state
            add_reasoning_to_state(state, f"KYC verification failed: {str(e)}")
            return state
    
    async def _evaluate_risk_node(self, state: KYCAgentState) -> KYCAgentState:
        """Comprehensive risk evaluation with policy search integration"""
        logger.info("=== Evaluating Customer Risk Profile ===")
        
        customer_profile = state.get("customer_profile")
        if not customer_profile:
            return state
        
        try:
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
    
    def _should_trigger_edd(self, state: KYCAgentState) -> str:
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
    
    def _requires_human_approval(self, state: KYCAgentState) -> str:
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
    
    async def _trigger_edd_node(self, state: KYCAgentState) -> KYCAgentState:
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
    
    async def _make_decision_node(self, state: KYCAgentState) -> KYCAgentState:
        """Make final onboarding decision"""
        logger.info("=== Making Onboarding Decision ===")
        
        try:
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
            
            return state
            
        except Exception as e:
            logger.error(f"Onboarding decision failed: {e}")
            add_workflow_log(f"✋ Onboarding decision failed: {e}", "error")
            state["reasoning_chain"].append(f"Onboarding decision failed: {str(e)}")
            return state
    
    async def _communicate_decision_node(self, state: KYCAgentState) -> KYCAgentState:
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
            
            # Generate and send communication
            communication = await self.gmail_service.generate_intelligent_communication(
                customer_profile=customer,
                trigger_scenario=f"onboarding_{status}",
                context_data=decision_data,
                template_id=template_id
            )
            
            # Store communication record
            state["context_data"]["customer_communication"] = communication.model_dump()
            
            reasoning = f"Customer communication sent: {template_id} for status {status}"
            state["reasoning_chain"].append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Customer communication failed: {e}")
            state["reasoning_chain"].append(f"Customer communication failed: {str(e)}")
            return state
    
    async def _setup_account_node(self, state: KYCAgentState) -> KYCAgentState:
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
            state["workflow_status"] = WorkflowStatus.COMPLETED
            
            return state
            
        except Exception as e:
            logger.error(f"Account setup failed: {e}")
            state["reasoning_chain"].append(f"Account setup failed: {str(e)}")
            state["workflow_status"] = WorkflowStatus.FAILED
            return state
    
    async def _escalate_to_human_node(self, state: KYCAgentState) -> KYCAgentState:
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
    
    def _check_for_customer_response(self, state: KYCAgentState) -> str:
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
    
    async def _handle_customer_response_node(self, state: KYCAgentState) -> KYCAgentState:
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
    
    def _apply_workflow_updates(self, state: KYCAgentState, updates: Dict[str, Any]):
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
    test_state = KYCAgentState(
        request_type=RequestType.CUSTOMER_ONBOARDING,
        customer_id="test_customer_001",
        context_data={
            "onboarding_type": "individual",
            "source": "web_application"
        }
    )
    
    # Initialize agent
    agent = OnboardingSupervisorAgent()
    
    # Process onboarding
    result = await agent.process_onboarding_request(test_state)
    
    print("=== Onboarding Result ===")
    print(f"Status: {result.workflow_status}")
    print(f"HITL Required: {result.hitl_required}")
    print(f"Decisions Made: {len(result.decisions_made)}")
    print(f"Final Status: {result.context_data.get('final_decision', {}).get('onboarding_status', 'unknown')}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())