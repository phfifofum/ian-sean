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

from pydantic import BaseModel, Field
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from .kyc_state_schemas import (
    KYCAgentState, WorkflowStatus, RequestType, AgentDecision,
    CustomerProfile, RiskLevel, EDDTrigger, OnboardingStatus
)
# Mock services for now - will be replaced with actual implementations
class MockKYCDatabaseService:
    async def get_customer_profile(self, customer_id: str):
        # Return realistic mock customer profile
        return CustomerProfile(
            customer_id=customer_id,
            customer_type="individual" if "business" not in customer_id else "business",
            risk_level=RiskLevel.MEDIUM,
            country_code="GB",
            pep_status=False,
            risk_factors=["new_customer"],
            beneficial_ownership_verified=True if "business" not in customer_id else False
        )
    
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
    
    async def update_onboarding_status(self, customer_id: str, status, reasoning):
        print(f"Mock: Updated {customer_id} to status {status}")
    
    async def create_customer_account(self, config):
        print(f"Mock: Created account for {config['customer_id']}")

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
    Onboarding Supervisor Agent - Coordinates customer onboarding process
    
    Responsibilities:
    - Document collection workflow management
    - KYC provider integration and result interpretation
    - Risk assessment based on multiple data points
    - EDD triggering for high-risk customers
    - Approval/rejection decision making with human oversight
    - Customer communication throughout onboarding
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
        self.gmail_service = MockKYCGmailService()
        self.onfido_service = MockOnfidoService()
        self.sumsub_service = MockSumsubService()
        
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
        workflow.add_edge("communicate_decision", "setup_account")
        workflow.add_edge("setup_account", END)
        
        return workflow.compile(checkpointer=MemorySaver())
    
    async def process_onboarding_request(self, state: KYCAgentState) -> KYCAgentState:
        """Main entry point for onboarding requests"""
        logger.info(f"=== ONBOARDING SUPERVISOR: Processing Request {state.get('request_id', 'unknown')} ===")
        
        # Update workflow status
        state.workflow_status = WorkflowStatus.IN_PROGRESS
        state.current_agent = "onboarding_supervisor"
        
        # Add initial reasoning
        state.agent_reasoning.append(
            "Onboarding Supervisor activated for customer verification and approval process"
        )
        
        try:
            # Run through the onboarding workflow
            result = await self.workflow.ainvoke(state)
            
            logger.info("Onboarding workflow completed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Onboarding workflow failed: {e}")
            state.workflow_status = WorkflowStatus.FAILED
            state.agent_reasoning.append(f"Onboarding process failed: {str(e)}")
            state.hitl_required = True
            
            return state
    
    async def _assess_documents_node(self, state: KYCAgentState) -> KYCAgentState:
        """Assess document completeness and quality"""
        logger.info("=== Assessing Document Requirements ===")
        
        customer_id = state.customer_id
        if not customer_id:
            state.agent_reasoning.append("No customer ID provided for document assessment")
            return state
        
        try:
            # Get customer profile
            customer = await self.database_service.get_customer_profile(customer_id)
            if not customer:
                raise ValueError(f"Customer {customer_id} not found")
            
            # Determine document requirements based on customer type
            customer_type = customer.customer_type.lower()
            requirements = self.document_requirements.get(customer_type, self.document_requirements["individual"])
            
            # Check document completeness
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
            
            state.context_data.update(assessment_data)
            
            # Add reasoning
            reasoning = f"Document assessment complete: {completeness_score:.1%} complete, {average_quality:.1%} average quality"
            if missing_documents:
                reasoning += f". Missing: {', '.join(missing_documents)}"
            
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="onboarding_supervisor",
                decision_type="document_assessment",
                decision_data={
                    "completeness_score": completeness_score,
                    "quality_score": average_quality,
                    "missing_documents": missing_documents
                },
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Document assessment failed: {e}")
            state.agent_reasoning.append(f"Document assessment failed: {str(e)}")
            return state
    
    async def _coordinate_kyc_verification_node(self, state: KYCAgentState) -> KYCAgentState:
        """Coordinate verification with KYC providers (Onfido/Sumsub)"""
        logger.info("=== Coordinating KYC Provider Verification ===")
        
        customer_id = state.customer_id
        if not customer_id:
            return state
        
        try:
            # Get customer details
            customer = await self.database_service.get_customer_profile(customer_id)
            
            # Choose KYC provider based on customer type and risk factors
            provider = "onfido"  # Default to Onfido
            if customer.risk_level == RiskLevel.HIGH or customer.customer_type == "business":
                provider = "sumsub"  # Use Sumsub for higher risk
            
            # Create verification request
            verification_data = {
                "customer_id": customer_id,
                "customer_type": customer.customer_type,
                "documents": state.context_data.get("quality_scores", {}),
                "risk_indicators": customer.risk_factors
            }
            
            # Submit to appropriate provider
            if provider == "onfido":
                result = await self.onfido_service.create_verification_session(verification_data)
            else:
                result = await self.sumsub_service.create_verification_session(verification_data)
            
            # Process provider response
            kyc_result = KYCProviderResult(
                provider=provider,
                verification_id=result.get("verification_id", "mock_id"),
                status=result.get("status", "pending"),
                confidence_score=result.get("confidence_score", 0.7),
                checks_passed=result.get("checks_passed", []),
                checks_failed=result.get("checks_failed", []),
                risk_indicators=result.get("risk_indicators", []),
                documents_verified=result.get("documents_verified", []),
                biometric_match=result.get("biometric_match"),
                raw_response=result
            )
            
            # Store KYC provider result
            state.context_data["kyc_provider_result"] = kyc_result.model_dump()
            
            # Add reasoning
            reasoning = f"KYC verification via {provider}: {kyc_result.status} (confidence: {kyc_result.confidence_score:.1%})"
            if kyc_result.checks_failed:
                reasoning += f". Failed checks: {', '.join(kyc_result.checks_failed)}"
            
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="onboarding_supervisor",
                decision_type="kyc_verification",
                decision_data=kyc_result.model_dump(),
                reasoning=reasoning,
                confidence_score=kyc_result.confidence_score,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"KYC verification failed: {e}")
            state.agent_reasoning.append(f"KYC verification failed: {str(e)}")
            return state
    
    async def _evaluate_risk_node(self, state: KYCAgentState) -> KYCAgentState:
        """Comprehensive risk evaluation for onboarding decision"""
        logger.info("=== Evaluating Customer Risk Profile ===")
        
        customer_id = state.customer_id
        if not customer_id:
            return state
        
        try:
            # Get all data sources
            customer = await self.database_service.get_customer_profile(customer_id)
            kyc_result = state.context_data.get("kyc_provider_result", {})
            document_assessment = state.context_data
            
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
            
            # KYC provider risk assessment
            kyc_confidence = kyc_result.get("confidence_score", 0.0)
            failed_checks = kyc_result.get("checks_failed", [])
            
            if kyc_confidence < 0.7:
                risk_factors.append("Low KYC verification confidence")
                risk_score += 20
            
            if failed_checks:
                risk_factors.append(f"Failed KYC checks: {', '.join(failed_checks)}")
                risk_score += len(failed_checks) * 5
            
            # Customer profile risk factors
            if customer.risk_level == RiskLevel.HIGH:
                risk_factors.append("High-risk customer profile")
                risk_score += 25
            
            if customer.pep_status:
                risk_factors.append("Politically Exposed Person (PEP)")
                risk_score += 30
                edd_triggers.append(EDDTrigger.PEP_STATUS)
            
            # Geographic risk
            high_risk_countries = ["AF", "IR", "KP", "SY"]  # Example high-risk countries
            if customer.country_code in high_risk_countries:
                risk_factors.append(f"High-risk jurisdiction: {customer.country_code}")
                risk_score += 25
                edd_triggers.append(EDDTrigger.HIGH_RISK_JURISDICTION)
            
            # Business-specific risks
            if customer.customer_type == "business":
                if not customer.beneficial_ownership_verified:
                    risk_factors.append("Beneficial ownership not verified")
                    risk_score += 20
                    edd_triggers.append(EDDTrigger.COMPLEX_OWNERSHIP)
            
            # Sanctions and watchlist checks
            sanctions_hit = await self.database_service.check_sanctions_list(customer_id)
            if sanctions_hit:
                risk_factors.append("Potential sanctions match")
                risk_score += 50
                edd_triggers.append(EDDTrigger.SANCTIONS_MATCH)
            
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
            
            # Create comprehensive assessment
            assessment = OnboardingAssessment(
                customer_id=customer_id,
                overall_risk_score=risk_score,
                risk_level=overall_risk,
                document_completeness=doc_completeness,
                verification_confidence=kyc_confidence,
                edd_triggers=edd_triggers,
                pep_status=customer.pep_status,
                sanctions_check=not sanctions_hit,
                recommendation=recommendation,
                reasoning=risk_factors,
                required_actions=[]
            )
            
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
            state.context_data["risk_assessment"] = assessment.model_dump()
            
            # Add reasoning
            reasoning = f"Risk assessment complete: {overall_risk.value} risk ({risk_score:.0f}/100). Recommendation: {recommendation.value}"
            if edd_triggers:
                reasoning += f". EDD triggers: {', '.join([t.value for t in edd_triggers])}"
            
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="onboarding_supervisor",
                decision_type="risk_assessment",
                decision_data=assessment.model_dump(),
                reasoning=reasoning,
                confidence_score=0.85,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Risk evaluation failed: {e}")
            state.agent_reasoning.append(f"Risk evaluation failed: {str(e)}")
            return state
    
    def _should_trigger_edd(self, state: KYCAgentState) -> str:
        """Determine if EDD should be triggered"""
        assessment = state.context_data.get("risk_assessment", {})
        recommendation = assessment.get("recommendation")
        
        if recommendation == OnboardingDecisionType.EDD_REQUIRED.value:
            return "edd"
        return "decision"
    
    def _requires_human_approval(self, state: KYCAgentState) -> str:
        """Determine if human approval is required"""
        assessment = state.context_data.get("risk_assessment", {})
        recommendation = assessment.get("recommendation")
        risk_score = assessment.get("overall_risk_score", 0)
        
        # Always require human approval for high-risk decisions
        high_risk_decisions = [
            OnboardingDecisionType.REJECT.value,
            OnboardingDecisionType.EDD_REQUIRED.value,
            OnboardingDecisionType.MANUAL_REVIEW.value
        ]
        
        if recommendation in high_risk_decisions or risk_score >= 40:
            return "human"
        return "automated"
    
    async def _trigger_edd_node(self, state: KYCAgentState) -> KYCAgentState:
        """Trigger Enhanced Due Diligence process"""
        logger.info("=== Triggering Enhanced Due Diligence ===")
        
        try:
            assessment = state.context_data.get("risk_assessment", {})
            edd_triggers = assessment.get("edd_triggers", [])
            
            # Create EDD case
            edd_case = {
                "customer_id": state.customer_id,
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
            state.context_data["edd_case"] = edd_case
            
            # Set HITL flag for human review
            state.hitl_required = True
            
            reasoning = f"EDD triggered due to: {', '.join(edd_triggers)}. Case created for investigation team."
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="onboarding_supervisor",
                decision_type="edd_trigger",
                decision_data=edd_case,
                reasoning=reasoning,
                confidence_score=0.95,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"EDD trigger failed: {e}")
            state.agent_reasoning.append(f"EDD trigger failed: {str(e)}")
            return state
    
    async def _make_decision_node(self, state: KYCAgentState) -> KYCAgentState:
        """Make final onboarding decision"""
        logger.info("=== Making Onboarding Decision ===")
        
        try:
            assessment = state.context_data.get("risk_assessment", {})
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
                state.customer_id, 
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
            
            state.context_data["final_decision"] = decision_data
            
            reasoning = f"Onboarding decision: {final_status.value} based on risk assessment"
            state.agent_reasoning.append(reasoning)
            
            # Record decision
            state.decisions_made.append(AgentDecision(
                agent_type="onboarding_supervisor",
                decision_type="final_onboarding_decision",
                decision_data=decision_data,
                reasoning=reasoning,
                confidence_score=0.9,
                timestamp=datetime.now()
            ))
            
            return state
            
        except Exception as e:
            logger.error(f"Onboarding decision failed: {e}")
            state.agent_reasoning.append(f"Onboarding decision failed: {str(e)}")
            return state
    
    async def _communicate_decision_node(self, state: KYCAgentState) -> KYCAgentState:
        """Communicate onboarding decision to customer"""
        logger.info("=== Communicating Onboarding Decision ===")
        
        try:
            customer_id = state.customer_id
            customer = await self.database_service.get_customer_profile(customer_id)
            decision_data = state.context_data.get("final_decision", {})
            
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
            state.context_data["customer_communication"] = communication.model_dump()
            
            reasoning = f"Customer communication sent: {template_id} for status {status}"
            state.agent_reasoning.append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Customer communication failed: {e}")
            state.agent_reasoning.append(f"Customer communication failed: {str(e)}")
            return state
    
    async def _setup_account_node(self, state: KYCAgentState) -> KYCAgentState:
        """Setup customer account based on onboarding decision"""
        logger.info("=== Setting Up Customer Account ===")
        
        try:
            decision_data = state.context_data.get("final_decision", {})
            status = decision_data.get("onboarding_status")
            
            if status in ["approved", "approved_restricted"]:
                # Create account setup configuration
                account_config = {
                    "customer_id": state.customer_id,
                    "account_type": "standard",
                    "restrictions": decision_data.get("restrictions", []),
                    "monitoring_level": "enhanced" if status == "approved_restricted" else "standard",
                    "transaction_limits": self._determine_transaction_limits(decision_data),
                    "required_approvals": self._determine_approval_requirements(decision_data)
                }
                
                # Setup account (integration with account management system)
                await self.database_service.create_customer_account(account_config)
                
                state.context_data["account_setup"] = account_config
                
                reasoning = f"Account setup completed for {status} customer with appropriate restrictions"
                state.agent_reasoning.append(reasoning)
                
            else:
                reasoning = f"No account setup required for status: {status}"
                state.agent_reasoning.append(reasoning)
            
            # Mark workflow as completed
            state.workflow_status = WorkflowStatus.COMPLETED
            
            return state
            
        except Exception as e:
            logger.error(f"Account setup failed: {e}")
            state.agent_reasoning.append(f"Account setup failed: {str(e)}")
            state.workflow_status = WorkflowStatus.FAILED
            return state
    
    async def _escalate_to_human_node(self, state: KYCAgentState) -> KYCAgentState:
        """Escalate to human for approval"""
        logger.info("=== Escalating to Human Review ===")
        
        try:
            # Create HITL approval request
            approval_context = {
                "customer_id": state.customer_id,
                "risk_assessment": state.context_data.get("risk_assessment", {}),
                "kyc_verification": state.context_data.get("kyc_provider_result", {}),
                "document_assessment": {
                    k: v for k, v in state.context_data.items() 
                    if k in ["document_completeness", "average_document_quality", "missing_documents"]
                },
                "edd_case": state.context_data.get("edd_case", {}),
                "agent_reasoning": state.agent_reasoning,
                "decisions_made": [d.model_dump() for d in state.decisions_made]
            }
            
            # Create HITL request
            hitl_request = await self.hitl_service.create_approval_request(
                request_type="onboarding_approval",
                customer_id=state.customer_id,
                context_data=approval_context,
                priority="high",
                reviewer_type="senior_compliance"
            )
            
            state.hitl_required = True
            state.context_data["hitl_request"] = hitl_request
            
            reasoning = f"Escalated to human review: {hitl_request.get('request_id', 'unknown')}"
            state.agent_reasoning.append(reasoning)
            
            return state
            
        except Exception as e:
            logger.error(f"Human escalation failed: {e}")
            state.agent_reasoning.append(f"Human escalation failed: {str(e)}")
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