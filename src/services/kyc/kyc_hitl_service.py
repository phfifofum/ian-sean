"""
KYC Human-in-the-Loop (HITL) Service
Manages approval workflows, decision support, and query capabilities
"""

from typing import Dict, List, Any, Optional, Literal
from datetime import datetime, timedelta
from pydantic import BaseModel
from enum import Enum
import uuid

from agents.kyc.kyc_state_schemas import (
    HITLRequest, KYCAgentState, WorkflowStatus, RiskLevel, 
    AgentDecision, CustomerProfile
)

class ApprovalLevel(str, Enum):
    OPERATIONS_STAFF = "operations_staff"
    COMPLIANCE_OFFICER = "compliance_officer" 
    COMPLIANCE_MANAGER = "compliance_manager"
    SENIOR_COMPLIANCE_MANAGER = "senior_compliance_manager"
    HEAD_OF_COMPLIANCE = "head_of_compliance"
    SENIOR_MANAGEMENT = "senior_management"

class HITLDecision(BaseModel):
    """Human decision on HITL request"""
    request_id: str
    reviewer_id: str
    reviewer_level: ApprovalLevel
    decision: Literal["approved", "rejected", "escalated", "more_info_needed"]
    reasoning: str
    conditions: List[str] = []
    follow_up_actions: List[str] = []
    decision_timestamp: datetime
    expires_at: Optional[datetime] = None

class DecisionSupportData(BaseModel):
    """Data package for human decision support"""
    customer_summary: Dict[str, Any]
    risk_analysis: Dict[str, Any]
    regulatory_guidance: List[str]
    similar_cases: List[Dict[str, Any]]
    agent_recommendations: List[Dict[str, Any]]
    supporting_evidence: Dict[str, Any]
    potential_consequences: Dict[str, Any]

class QueryResponse(BaseModel):
    """Response to staff compliance/policy queries"""
    query_id: str
    response_text: str
    confidence_score: float
    source_documents: List[str]
    regulatory_citations: List[str]
    recommendations: List[str]
    follow_up_questions: List[str]
    requires_legal_review: bool = False

class KYCHITLService:
    """Service for managing human-in-the-loop workflows and decision support"""
    
    def __init__(self, knowledge_base_service, database_service):
        self.knowledge_base = knowledge_base_service
        self.database = database_service
        self.pending_requests: Dict[str, HITLRequest] = {}
        self.completed_decisions: Dict[str, HITLDecision] = {}
        
    async def create_hitl_request(
        self,
        state: KYCAgentState,
        request_type: str,
        case_description: str,
        recommended_action: str,
        priority: Literal["low", "medium", "high", "critical"] = "medium",
        required_approval_level: str = "compliance_officer"
    ) -> HITLRequest:
        """Create a new HITL approval request"""
        
        request = HITLRequest(
            request_id=f"HITL-{uuid.uuid4()}",
            request_type=request_type,
            priority=priority,
            customer_id=state.customer_profile.customer_id if state.customer_profile else None,
            transaction_id=state.transaction_data.transaction_id if state.transaction_data else None,
            case_description=case_description,
            recommended_action=recommended_action,
            agent_reasoning=state.reasoning_chain[-5:],  # Last 5 reasoning steps
            supporting_evidence=self._compile_supporting_evidence(state),
            confidence_score=state.confidence_score,
            required_approval_level=required_approval_level,
            review_deadline=self._calculate_review_deadline(priority)
        )
        
        # Store pending request
        self.pending_requests[request.request_id] = request
        
        # Update agent state
        state.hitl_requests.append(request)
        state.workflow_status = WorkflowStatus.PENDING_HITL
        state.hitl_required = True
        
        return request
    
    async def generate_decision_support_data(self, request: HITLRequest) -> DecisionSupportData:
        """Generate comprehensive decision support data for human reviewer"""
        
        # Get customer data
        customer_data = await self.database.get_customer_profile(request.customer_id) if request.customer_id else {}
        
        # Generate customer summary
        customer_summary = await self._generate_customer_summary(customer_data)
        
        # Perform risk analysis
        risk_analysis = await self._perform_risk_analysis(customer_data, request)
        
        # Get regulatory guidance
        regulatory_guidance = await self._get_regulatory_guidance(request.request_type, customer_data)
        
        # Find similar cases
        similar_cases = await self._find_similar_cases(request, customer_data)
        
        # Compile agent recommendations
        agent_recommendations = await self._compile_agent_recommendations(request)
        
        # Assess potential consequences
        consequences = await self._assess_potential_consequences(request, customer_data)
        
        return DecisionSupportData(
            customer_summary=customer_summary,
            risk_analysis=risk_analysis,
            regulatory_guidance=regulatory_guidance,
            similar_cases=similar_cases,
            agent_recommendations=agent_recommendations,
            supporting_evidence=request.supporting_evidence,
            potential_consequences=consequences
        )
    
    async def process_compliance_query(
        self,
        query_text: str,
        user_id: str,
        customer_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> QueryResponse:
        """Process staff compliance, policy, or legal query"""
        
        query_id = f"QUERY-{uuid.uuid4()}"
        
        # Determine query type and search strategy
        query_type = await self._classify_query(query_text)
        
        if query_type == "aml_regulation":
            # Search AML regulations
            search_results = await self.knowledge_base.search_knowledge_base(
                query=query_text,
                document_types=["aml_regulation"]
            )
            
        elif query_type == "internal_policy":
            # Search internal policies
            search_results = await self.knowledge_base.search_knowledge_base(
                query=query_text,
                document_types=["internal_policy"]
            )
            
        elif query_type == "customer_specific":
            # Generate customer report
            if not customer_id:
                return QueryResponse(
                    query_id=query_id,
                    response_text="Customer ID required for customer-specific queries",
                    confidence_score=0.0,
                    source_documents=[],
                    regulatory_citations=[],
                    recommendations=["Please provide customer ID"],
                    follow_up_questions=[]
                )
            
            return await self._generate_customer_report(query_id, customer_id, query_text)
            
        else:
            # General compliance search
            search_results = await self.knowledge_base.search_knowledge_base(
                query=query_text
            )
        
        # Generate comprehensive response
        response_text = await self._generate_query_response(query_text, search_results)
        
        # Extract regulatory citations
        regulatory_citations = await self._extract_regulatory_citations(search_results)
        
        # Generate recommendations
        recommendations = await self._generate_recommendations(query_text, search_results, context)
        
        # Generate follow-up questions
        follow_up_questions = await self._generate_follow_up_questions(query_text, search_results)
        
        # Determine if legal review needed
        requires_legal_review = await self._requires_legal_review(query_text, search_results)
        
        return QueryResponse(
            query_id=query_id,
            response_text=response_text,
            confidence_score=self._calculate_confidence_score(search_results),
            source_documents=[result["title"] for result in search_results],
            regulatory_citations=regulatory_citations,
            recommendations=recommendations,
            follow_up_questions=follow_up_questions,
            requires_legal_review=requires_legal_review
        )
    
    async def approve_hitl_request(
        self,
        request_id: str,
        reviewer_id: str,
        reviewer_level: ApprovalLevel,
        decision: Literal["approved", "rejected", "escalated", "more_info_needed"],
        reasoning: str,
        conditions: List[str] = [],
        follow_up_actions: List[str] = []
    ) -> HITLDecision:
        """Process human approval decision"""
        
        if request_id not in self.pending_requests:
            raise ValueError(f"HITL request {request_id} not found")
        
        request = self.pending_requests[request_id]
        
        # Create decision record
        hitl_decision = HITLDecision(
            request_id=request_id,
            reviewer_id=reviewer_id,
            reviewer_level=reviewer_level,
            decision=decision,
            reasoning=reasoning,
            conditions=conditions,
            follow_up_actions=follow_up_actions,
            decision_timestamp=datetime.now(),
            expires_at=datetime.now() + timedelta(days=30) if decision == "approved" else None
        )
        
        # Store decision
        self.completed_decisions[request_id] = hitl_decision
        
        # Remove from pending
        del self.pending_requests[request_id]
        
        # Update request status
        request.status = decision
        request.assigned_reviewer = reviewer_id
        
        return hitl_decision
    
    async def get_pending_requests_for_reviewer(
        self,
        reviewer_level: ApprovalLevel,
        priority_filter: Optional[str] = None
    ) -> List[HITLRequest]:
        """Get pending HITL requests for specific reviewer level"""
        
        level_hierarchy = {
            ApprovalLevel.OPERATIONS_STAFF: 1,
            ApprovalLevel.COMPLIANCE_OFFICER: 2,
            ApprovalLevel.COMPLIANCE_MANAGER: 3,
            ApprovalLevel.SENIOR_COMPLIANCE_MANAGER: 4,
            ApprovalLevel.HEAD_OF_COMPLIANCE: 5,
            ApprovalLevel.SENIOR_MANAGEMENT: 6
        }
        
        reviewer_authority = level_hierarchy.get(reviewer_level, 0)
        
        filtered_requests = []
        for request in self.pending_requests.values():
            required_level = ApprovalLevel(request.required_approval_level)
            required_authority = level_hierarchy.get(required_level, 6)
            
            # Can approve if reviewer has equal or higher authority
            if reviewer_authority >= required_authority:
                if priority_filter is None or request.priority == priority_filter:
                    filtered_requests.append(request)
        
        # Sort by priority and creation time
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        filtered_requests.sort(
            key=lambda x: (priority_order.get(x.priority, 4), x.request_id)
        )
        
        return filtered_requests
    
    # Private helper methods
    
    def _compile_supporting_evidence(self, state: KYCAgentState) -> Dict[str, Any]:
        """Compile supporting evidence for HITL request"""
        return {
            "agent_decisions": [decision.dict() for decision in state.decisions_made[-3:]],
            "actions_taken": [action.dict() for action in state.actions_taken[-5:]],
            "risk_level": state.risk_level.value,
            "compliance_flags": state.compliance_flags.dict(),
            "customer_risk_factors": self._extract_risk_factors(state.customer_profile) if state.customer_profile else {},
            "transaction_context": state.transaction_data.dict() if state.transaction_data else {}
        }
    
    def _extract_risk_factors(self, customer_profile: CustomerProfile) -> Dict[str, Any]:
        """Extract key risk factors from customer profile"""
        return {
            "pep_status": customer_profile.pep_status,
            "sanctions_matches": customer_profile.sanctions_matches,
            "adverse_media": customer_profile.adverse_media_matches,
            "high_risk_jurisdiction": customer_profile.high_risk_jurisdiction,
            "previous_sars": customer_profile.previous_sars,
            "risk_category": customer_profile.risk_category.value
        }
    
    def _calculate_review_deadline(self, priority: str) -> datetime:
        """Calculate review deadline based on priority"""
        deadlines = {
            "critical": timedelta(hours=2),
            "high": timedelta(hours=8),
            "medium": timedelta(days=1), 
            "low": timedelta(days=3)
        }
        
        return datetime.now() + deadlines.get(priority, timedelta(days=1))
    
    async def _classify_query(self, query_text: str) -> str:
        """Classify the type of query"""
        query_lower = query_text.lower()
        
        if any(keyword in query_lower for keyword in ["customer", "report", "profile", "kyc status"]):
            return "customer_specific"
        elif any(keyword in query_lower for keyword in ["regulation", "aml", "money laundering", "legal requirement"]):
            return "aml_regulation"
        elif any(keyword in query_lower for keyword in ["policy", "procedure", "internal", "how do we"]):
            return "internal_policy"
        else:
            return "general_compliance"
    
    async def _generate_customer_summary(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate customer summary for decision support"""
        if not customer_data:
            return {"status": "no_customer_data"}
        
        return {
            "customer_id": customer_data.get("id"),
            "name": f"{customer_data.get('first_name', '')} {customer_data.get('last_name', '')}".strip(),
            "customer_type": customer_data.get("customer_type"),
            "risk_category": customer_data.get("risk_category", "unknown"),
            "account_status": customer_data.get("account_status"),
            "relationship_duration": "calculated_from_start_date",  # Would calculate actual duration
            "transaction_summary": "last_30_days_activity",  # Would query transaction data
            "compliance_history": "clean_record_or_violations"  # Would check compliance history
        }
    
    async def _perform_risk_analysis(self, customer_data: Dict[str, Any], request: HITLRequest) -> Dict[str, Any]:
        """Perform risk analysis for decision support"""
        return {
            "current_risk_score": "calculated_risk_score",
            "risk_factors": ["factor1", "factor2"],
            "trend_analysis": "increasing/stable/decreasing",
            "peer_comparison": "comparison_with_similar_customers",
            "regulatory_risk": "assessment_of_regulatory_exposure"
        }
    
    async def _get_regulatory_guidance(self, request_type: str, customer_data: Dict[str, Any]) -> List[str]:
        """Get relevant regulatory guidance"""
        customer_type = customer_data.get("customer_type", "individual")
        
        guidance_query = f"{request_type} requirements for {customer_type} customers"
        results = await self.knowledge_base.search_knowledge_base(
            query=guidance_query,
            document_types=["aml_regulation"]
        )
        
        return [result["content"][:200] + "..." for result in results[:3]]
    
    async def _find_similar_cases(self, request: HITLRequest, customer_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find similar historical cases"""
        # Would implement similarity search based on customer profile, transaction patterns, etc.
        return [
            {
                "case_id": "similar_case_1",
                "similarity_score": 0.85,
                "outcome": "approved_with_conditions",
                "reasoning": "similar_risk_profile_approved_with_enhanced_monitoring"
            }
        ]
    
    async def _compile_agent_recommendations(self, request: HITLRequest) -> List[Dict[str, Any]]:
        """Compile agent recommendations with confidence scores"""
        return [
            {
                "agent": "risk_assessment_agent",
                "recommendation": request.recommended_action,
                "confidence": request.confidence_score,
                "reasoning": request.agent_reasoning
            }
        ]
    
    async def _assess_potential_consequences(self, request: HITLRequest, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess potential consequences of approval/rejection"""
        return {
            "approval_risks": ["potential_risk_1", "potential_risk_2"],
            "approval_benefits": ["benefit_1", "benefit_2"],
            "rejection_risks": ["customer_complaint", "business_loss"],
            "rejection_benefits": ["risk_mitigation", "compliance_safety"],
            "regulatory_implications": ["potential_regulatory_scrutiny"]
        }
    
    def _calculate_confidence_score(self, search_results: List[Dict[str, Any]]) -> float:
        """Calculate confidence score based on search results"""
        if not search_results:
            return 0.0
        
        # Simple confidence calculation based on number and quality of results
        max_score = max(result["score"] for result in search_results)
        result_count_factor = min(len(search_results) / 3, 1.0)  # Normalize to max 1.0
        
        return min(max_score * result_count_factor, 1.0)
    
    async def _generate_query_response(self, query: str, search_results: List[Dict[str, Any]]) -> str:
        """Generate comprehensive response to user query"""
        if not search_results:
            return f"No specific guidance found for: {query}. Please consult with legal team for complex regulatory questions."
        
        # Combine top search results
        response_parts = [
            f"Based on available regulatory guidance and internal policies, regarding '{query}':",
            ""
        ]
        
        for i, result in enumerate(search_results[:3], 1):
            response_parts.append(f"{i}. {result['title']}:")
            response_parts.append(result['content'][:300] + "...")
            response_parts.append("")
        
        return "\n".join(response_parts)
    
    async def _extract_regulatory_citations(self, search_results: List[Dict[str, Any]]) -> List[str]:
        """Extract regulatory citations from search results"""
        citations = []
        for result in search_results:
            if result["document_type"] == "aml_regulation":
                citations.append(f"UK Money Laundering Regulations 2017 - {result['title']}")
        return citations
    
    async def _generate_recommendations(self, query: str, search_results: List[Dict[str, Any]], context: Optional[Dict] = None) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if search_results:
            recommendations.append("Review the regulatory guidance provided above")
            recommendations.append("Document all decisions and reasoning for audit purposes")
            recommendations.append("Consider escalating complex cases to senior management")
        else:
            recommendations.append("Consult legal team for guidance on this specific question")
            recommendations.append("Check for recent regulatory updates that may apply")
        
        return recommendations
    
    async def _generate_follow_up_questions(self, query: str, search_results: List[Dict[str, Any]]) -> List[str]:
        """Generate relevant follow-up questions"""
        return [
            "Do you need customer-specific guidance for this scenario?",
            "Are there any specific jurisdictions or customer types involved?",
            "Would you like me to search for recent regulatory updates on this topic?"
        ]
    
    async def _requires_legal_review(self, query: str, search_results: List[Dict[str, Any]]) -> bool:
        """Determine if query requires legal team review"""
        legal_keywords = ["legal", "lawsuit", "enforcement", "penalty", "violation", "court", "regulatory action"]
        
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in legal_keywords)
    
    async def _generate_customer_report(self, query_id: str, customer_id: str, query_text: str) -> QueryResponse:
        """Generate comprehensive customer report"""
        
        # Get customer data
        customer_data = await self.database.get_customer_profile(customer_id)
        kyc_data = await self.database.get_kyc_status(customer_id)
        transaction_history = await self.database.get_transaction_history(customer_id, limit=10)
        
        # Generate comprehensive report
        report_sections = [
            f"CUSTOMER REPORT FOR {customer_id}",
            "=" * 40,
            "",
            "CUSTOMER PROFILE:",
            f"Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}",
            f"Type: {customer_data.get('customer_type', 'Unknown')}",
            f"Risk Category: {customer_data.get('risk_category', 'Unknown')}",
            f"Account Status: {customer_data.get('account_status', 'Unknown')}",
            "",
            "KYC STATUS:",
            f"Overall Status: {kyc_data.get('kyc_status', 'Unknown')}",
            f"Verification Level: {kyc_data.get('verification_level', 'Unknown')}",
            f"Risk Score: {kyc_data.get('overall_risk_score', 'Unknown')}",
            f"Last Review: {kyc_data.get('last_review_date', 'Unknown')}",
            "",
            "RECENT TRANSACTION ACTIVITY:",
            f"Total Transactions (Last 30 days): {len(transaction_history)}",
            "Recent transactions would be listed here with amounts and dates",
            "",
            "COMPLIANCE SUMMARY:",
            f"PEP Status: {kyc_data.get('pep_screening_result', 'Unknown')}",
            f"Sanctions Status: {kyc_data.get('sanctions_screening_result', 'Unknown')}",
            f"EDD Required: {kyc_data.get('edd_required', 'Unknown')}",
            "",
            "RECOMMENDATIONS:",
            "- All compliance checks up to date" if kyc_data.get('kyc_status') == 'approved' else "- Compliance review may be required",
            "- Monitor for any changes in risk profile",
            "- Ensure annual review is scheduled appropriately"
        ]
        
        report_text = "\n".join(report_sections)
        
        return QueryResponse(
            query_id=query_id,
            response_text=report_text,
            confidence_score=0.95,  # High confidence for customer reports
            source_documents=["Customer Database", "KYC Records", "Transaction History"],
            regulatory_citations=[],
            recommendations=[
                "Review customer risk profile regularly",
                "Ensure all documentation is current",
                "Monitor transaction patterns for changes"
            ],
            follow_up_questions=[
                "Do you need analysis of specific transaction patterns?",
                "Would you like me to check for any recent alerts on this customer?",
                "Do you need comparison with similar customer profiles?"
            ]
        )