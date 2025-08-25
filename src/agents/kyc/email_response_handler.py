"""
Intelligent Email Response Handler for KYC Agent

This agent handles incoming customer email responses during the KYC process.
It searches the knowledge base to provide compliance-aware responses and 
determines appropriate next steps based on customer communications.

Usage:
    handler = EmailResponseHandler()
    response = await handler.process_customer_email(
        customer_email_content="I can't provide my passport because...",
        customer_profile=customer_profile,
        workflow_context=context
    )
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
from pydantic import BaseModel, Field

try:
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import SystemMessage, HumanMessage
    from langchain.schema import BaseMessage
except ImportError:
    ChatAnthropic = None
    SystemMessage = HumanMessage = BaseMessage = None

from .kyc_state_schemas import CustomerProfile, KYCAgentState
from ...utils.gmail_service import GmailService, EmailType
from ...utils.elastic_and_neo_search import SearchUtil

logger = logging.getLogger(__name__)

class EmailClassification(str, Enum):
    """Classification of customer email responses"""
    DOCUMENT_PROVIDED = "document_provided"
    DOCUMENT_QUESTION = "document_question" 
    CLARIFICATION_REQUEST = "clarification_request"
    COMPLAINT = "complaint"
    COMPLIANCE_OBJECTION = "compliance_objection"
    ADDITIONAL_INFO = "additional_info"
    READY_TO_PROCEED = "ready_to_proceed"
    DELAY_REQUEST = "delay_request"
    WITHDRAWAL_REQUEST = "withdrawal_request"

class ResponseSentiment(str, Enum):
    """Sentiment analysis of customer response"""
    COOPERATIVE = "cooperative"
    CONFUSED = "confused"
    FRUSTRATED = "frustrated"
    SUSPICIOUS = "suspicious"
    COMPLIANT = "compliant"
    EVASIVE = "evasive"

class ResponseUrgency(str, Enum):
    """Urgency level for agent response"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class EmailAnalysis:
    """Analysis of customer email content"""
    classification: EmailClassification
    sentiment: ResponseSentiment
    urgency: ResponseUrgency
    key_points: List[str]
    compliance_concerns: List[str]
    document_mentions: List[str]
    questions_asked: List[str]
    next_actions_required: List[str]
    confidence_score: float

@dataclass
class AgentResponse:
    """Agent's response to customer email"""
    response_text: str
    email_type: EmailType
    follow_up_required: bool
    escalate_to_human: bool
    workflow_updates: Dict[str, Any]
    policy_references: List[Dict[str, str]]
    compliance_requirements: List[str]
    next_steps: List[str]

class EmailResponseHandler:
    """Intelligent email response handler with knowledge base integration"""
    
    def __init__(self):
        # Initialize LLM
        if ChatAnthropic:
            self.llm = ChatAnthropic(
                model="claude-sonnet-4-20250514",
                temperature=0.3,
                max_tokens=2000
            )
        else:
            self.llm = None
            
        # Initialize services
        self.gmail_service = GmailService()
        
        try:
            from ...utils.elastic_and_neo_search import SearchUtil
            self.search_util = SearchUtil()
        except ImportError:
            self.search_util = None
            
    async def process_customer_email(
        self,
        customer_email_content: str,
        customer_profile: CustomerProfile,
        workflow_context: Dict[str, Any],
        previous_agent_emails: List[str] = None
    ) -> AgentResponse:
        """
        Main entry point for processing customer email responses
        
        1. Analyze the customer email content
        2. Search knowledge base for relevant policies
        3. Generate appropriate response
        4. Determine workflow updates needed
        """
        
        try:
            logger.info(f"Processing customer email for {customer_profile.get_full_name()}")
            
            # Step 1: Analyze the customer email
            email_analysis = await self._analyze_customer_email(
                customer_email_content, 
                customer_profile, 
                workflow_context
            )
            
            # Step 2: Search knowledge base for relevant guidance
            policy_context = await self._search_compliance_policies(
                email_analysis, 
                customer_profile
            )
            
            # Step 3: Generate agent response
            agent_response = await self._generate_agent_response(
                customer_email_content,
                email_analysis,
                policy_context,
                customer_profile,
                workflow_context,
                previous_agent_emails or []
            )
            
            # Step 4: Log the interaction
            await self._log_email_interaction(
                customer_profile.id,
                customer_email_content,
                email_analysis,
                agent_response
            )
            
            logger.info(f"Email response generated: {email_analysis.classification.value}, urgency: {email_analysis.urgency.value}")
            
            return agent_response
            
        except Exception as e:
            logger.error(f"Failed to process customer email: {e}")
            # Return fallback response
            return self._generate_fallback_response(customer_profile)
    
    async def _analyze_customer_email(
        self,
        email_content: str,
        customer_profile: CustomerProfile,
        workflow_context: Dict[str, Any]
    ) -> EmailAnalysis:
        """Analyze customer email using LLM to understand intent and sentiment"""
        
        if not self.llm:
            # Fallback analysis without LLM
            return EmailAnalysis(
                classification=EmailClassification.ADDITIONAL_INFO,
                sentiment=ResponseSentiment.COOPERATIVE,
                urgency=ResponseUrgency.MEDIUM,
                key_points=["Customer response received"],
                compliance_concerns=[],
                document_mentions=[],
                questions_asked=[],
                next_actions_required=["Review response"],
                confidence_score=0.5
            )
        
        # Create analysis prompt
        system_prompt = f"""You are a KYC compliance analyst reviewing a customer email response.

Customer Profile:
- Name: {customer_profile.get_full_name()}
- Country: {customer_profile.country}
- PEP Status: {customer_profile.is_pep}
- KYC Status: {customer_profile.kyc_status}
- Risk Level: {customer_profile.risk_category}

Workflow Context:
- Current Step: {workflow_context.get('current_step', 'unknown')}
- Previous Actions: {workflow_context.get('previous_actions', [])}

Analyze the customer's email and provide a structured assessment."""

        human_prompt = f"""Customer Email Content:
{email_content}

Please analyze this email and classify it according to:

1. PRIMARY CLASSIFICATION (choose one):
   - document_provided: Customer has provided requested documents
   - document_question: Customer has questions about document requirements
   - clarification_request: Customer needs clarification on process
   - complaint: Customer is complaining about the process
   - compliance_objection: Customer objects to compliance requirements
   - additional_info: Customer providing additional information
   - ready_to_proceed: Customer confirms they're ready for next steps
   - delay_request: Customer requests more time
   - withdrawal_request: Customer wants to withdraw application

2. SENTIMENT (choose one):
   - cooperative: Willing to comply and work with process
   - confused: Unclear about requirements or process
   - frustrated: Showing signs of frustration or impatience
   - suspicious: Potentially trying to circumvent requirements
   - compliant: Fully compliant and professional
   - evasive: Avoiding direct answers or requirements

3. URGENCY (choose one):
   - low: Standard response time acceptable
   - medium: Should respond within business day
   - high: Needs prompt attention
   - critical: Immediate attention required

4. Extract key information:
   - Key points mentioned by customer
   - Any compliance concerns identified
   - Documents mentioned (if any)
   - Questions asked by customer
   - Next actions required

Respond in JSON format only."""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            
            # Parse LLM response (simplified - in production would use structured output)
            import json
            analysis_data = self._parse_analysis_response(response.content)
            
            return EmailAnalysis(
                classification=EmailClassification(analysis_data.get('classification', 'additional_info')),
                sentiment=ResponseSentiment(analysis_data.get('sentiment', 'cooperative')),
                urgency=ResponseUrgency(analysis_data.get('urgency', 'medium')),
                key_points=analysis_data.get('key_points', []),
                compliance_concerns=analysis_data.get('compliance_concerns', []),
                document_mentions=analysis_data.get('document_mentions', []),
                questions_asked=analysis_data.get('questions_asked', []),
                next_actions_required=analysis_data.get('next_actions', []),
                confidence_score=analysis_data.get('confidence_score', 0.8)
            )
            
        except Exception as e:
            logger.error(f"LLM email analysis failed: {e}")
            # Return default analysis
            return EmailAnalysis(
                classification=EmailClassification.ADDITIONAL_INFO,
                sentiment=ResponseSentiment.COOPERATIVE,
                urgency=ResponseUrgency.MEDIUM,
                key_points=["Unable to analyze email content"],
                compliance_concerns=[],
                document_mentions=[],
                questions_asked=[],
                next_actions_required=["Manual review required"],
                confidence_score=0.3
            )
    
    def _parse_analysis_response(self, llm_response: str) -> Dict[str, Any]:
        """Parse LLM response into structured data"""
        try:
            # Try to extract JSON from response
            import json
            import re
            
            # Look for JSON block in response
            json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            
            # Fallback parsing logic
            return {
                'classification': 'additional_info',
                'sentiment': 'cooperative',
                'urgency': 'medium',
                'key_points': [],
                'compliance_concerns': [],
                'document_mentions': [],
                'questions_asked': [],
                'next_actions': [],
                'confidence_score': 0.5
            }
            
        except Exception as e:
            logger.error(f"Failed to parse analysis response: {e}")
            return {}
    
    async def _search_compliance_policies(
        self,
        email_analysis: EmailAnalysis,
        customer_profile: CustomerProfile
    ) -> Dict[str, Any]:
        """Search knowledge base for relevant compliance policies and guidance"""
        
        if not self.search_util:
            return {"sources": [], "guidance": [], "requirements": []}
        
        try:
            # Build search query based on email classification and customer profile
            search_terms = []
            
            # Add classification-specific terms
            classification_terms = {
                EmailClassification.DOCUMENT_PROVIDED: ["document verification", "document acceptance criteria"],
                EmailClassification.DOCUMENT_QUESTION: ["document requirements", "acceptable documents", "document alternatives"],
                EmailClassification.CLARIFICATION_REQUEST: ["KYC process explanation", "customer communication guidelines"],
                EmailClassification.COMPLAINT: ["customer complaints", "complaint handling procedures"],
                EmailClassification.COMPLIANCE_OBJECTION: ["compliance requirements", "regulatory obligations", "customer education"],
                EmailClassification.DELAY_REQUEST: ["timeline extensions", "deadline management"],
                EmailClassification.WITHDRAWAL_REQUEST: ["account closure", "withdrawal procedures"]
            }
            
            search_terms.extend(classification_terms.get(email_analysis.classification, ["KYC process"]))
            
            # Add customer-specific terms
            if customer_profile.is_pep:
                search_terms.append("PEP politically exposed person")
            if customer_profile.country:
                search_terms.append(f"{customer_profile.country} jurisdiction requirements")
            if customer_profile.customer_type.lower() == "corporate":
                search_terms.append("corporate customer requirements")
            
            # Add compliance concern terms
            search_terms.extend(email_analysis.compliance_concerns)
            
            # Perform search
            search_query = " ".join(search_terms)
            results = await self.search_util.unified_search(
                query=search_query,
                max_results=5,
                search_type="compliance_guidance"
            )
            
            if results and results.get("articles"):
                policy_context = {
                    "sources": [
                        {
                            "title": article.get("title", "Unknown"),
                            "content": article.get("content", "")[:500],
                            "url": article.get("url", "")
                        }
                        for article in results["articles"][:3]
                    ],
                    "guidance": self._extract_policy_guidance(results["articles"], email_analysis),
                    "requirements": self._extract_compliance_requirements(results["articles"], customer_profile)
                }
                
                logger.info(f"Found {len(policy_context['sources'])} relevant policy sources")
                return policy_context
            
        except Exception as e:
            logger.error(f"Policy search failed: {e}")
        
        return {"sources": [], "guidance": [], "requirements": []}
    
    def _extract_policy_guidance(self, articles: List[Dict], email_analysis: EmailAnalysis) -> List[str]:
        """Extract specific guidance from policy articles"""
        guidance = []
        
        # Extract relevant guidance based on classification
        for article in articles[:3]:
            content = article.get("content", "").lower()
            
            if email_analysis.classification == EmailClassification.DOCUMENT_QUESTION:
                if "acceptable documents" in content:
                    guidance.append("Refer to acceptable document list in policy")
                if "alternative documents" in content:
                    guidance.append("Alternative documents may be acceptable")
            
            elif email_analysis.classification == EmailClassification.COMPLIANCE_OBJECTION:
                if "regulatory requirement" in content:
                    guidance.append("Emphasize regulatory obligations")
                if "customer education" in content:
                    guidance.append("Provide educational materials")
            
            elif email_analysis.classification == EmailClassification.COMPLAINT:
                if "complaint handling" in content:
                    guidance.append("Follow formal complaint procedures")
                if "escalation" in content:
                    guidance.append("Consider escalation if appropriate")
        
        return guidance or ["Standard KYC process guidance applies"]
    
    def _extract_compliance_requirements(self, articles: List[Dict], customer_profile: CustomerProfile) -> List[str]:
        """Extract specific compliance requirements"""
        requirements = []
        
        # Basic requirements
        requirements.append("Identity verification required")
        requirements.append("Address verification required")
        
        # Risk-based requirements
        if customer_profile.is_pep:
            requirements.append("Enhanced Due Diligence required for PEP")
        
        if customer_profile.expected_monthly_volume and customer_profile.expected_monthly_volume > 100000:
            requirements.append("Source of wealth verification required for high-value customers")
        
        return requirements
    
    async def _generate_agent_response(
        self,
        customer_email: str,
        email_analysis: EmailAnalysis,
        policy_context: Dict[str, Any],
        customer_profile: CustomerProfile,
        workflow_context: Dict[str, Any],
        previous_agent_emails: List[str]
    ) -> AgentResponse:
        """Generate appropriate agent response using LLM and policy context"""
        
        if not self.llm:
            return self._generate_fallback_response(customer_profile)
        
        # Determine email type based on classification
        email_type_mapping = {
            EmailClassification.DOCUMENT_PROVIDED: EmailType.STATUS_UPDATE,
            EmailClassification.DOCUMENT_QUESTION: EmailType.CLARIFICATION,
            EmailClassification.CLARIFICATION_REQUEST: EmailType.CLARIFICATION,
            EmailClassification.COMPLAINT: EmailType.STATUS_UPDATE,
            EmailClassification.COMPLIANCE_OBJECTION: EmailType.CLARIFICATION,
            EmailClassification.ADDITIONAL_INFO: EmailType.STATUS_UPDATE,
            EmailClassification.READY_TO_PROCEED: EmailType.STATUS_UPDATE,
            EmailClassification.DELAY_REQUEST: EmailType.STATUS_UPDATE,
            EmailClassification.WITHDRAWAL_REQUEST: EmailType.STATUS_UPDATE
        }
        
        email_type = email_type_mapping.get(email_analysis.classification, EmailType.STATUS_UPDATE)
        
        # Generate response using LLM
        system_prompt = f"""You are a professional KYC compliance agent responding to a customer email.

Customer Profile:
- Name: {customer_profile.get_full_name()}
- Classification: {email_analysis.classification.value}
- Sentiment: {email_analysis.sentiment.value}
- Urgency: {email_analysis.urgency.value}

Policy Context:
- Guidance: {policy_context.get('guidance', [])}
- Requirements: {policy_context.get('requirements', [])}

Write a professional, helpful response that addresses the customer's concerns while maintaining compliance requirements."""

        human_prompt = f"""Customer Email:
{customer_email}

Customer's Key Points:
{', '.join(email_analysis.key_points)}

Questions Asked:
{', '.join(email_analysis.questions_asked)}

Generate a professional email response that:
1. Acknowledges their email and concerns
2. Addresses their specific questions
3. Provides clear next steps
4. Maintains compliance requirements
5. Uses appropriate tone for their sentiment level

Keep the response concise but comprehensive."""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            response_text = response.content
            
            # Determine follow-up and escalation needs
            follow_up_required = email_analysis.urgency in [ResponseUrgency.HIGH, ResponseUrgency.CRITICAL]
            escalate_to_human = (
                email_analysis.classification == EmailClassification.COMPLAINT or
                email_analysis.sentiment == ResponseSentiment.SUSPICIOUS or
                email_analysis.urgency == ResponseUrgency.CRITICAL
            )
            
            # Determine workflow updates
            workflow_updates = self._determine_workflow_updates(email_analysis, customer_profile)
            
            return AgentResponse(
                response_text=response_text,
                email_type=email_type,
                follow_up_required=follow_up_required,
                escalate_to_human=escalate_to_human,
                workflow_updates=workflow_updates,
                policy_references=[
                    {"title": source["title"], "url": source["url"]}
                    for source in policy_context.get("sources", [])
                ],
                compliance_requirements=policy_context.get("requirements", []),
                next_steps=email_analysis.next_actions_required
            )
            
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return self._generate_fallback_response(customer_profile)
    
    def _determine_workflow_updates(
        self,
        email_analysis: EmailAnalysis,
        customer_profile: CustomerProfile
    ) -> Dict[str, Any]:
        """Determine what workflow updates are needed based on email analysis"""
        
        updates = {
            "last_contact_date": datetime.now(),
            "communication_history": {
                "timestamp": datetime.now().isoformat(),
                "type": "email_response",
                "classification": email_analysis.classification.value,
                "sentiment": email_analysis.sentiment.value,
                "urgency": email_analysis.urgency.value
            }
        }
        
        # Classification-specific updates
        if email_analysis.classification == EmailClassification.DOCUMENT_PROVIDED:
            updates["current_workflow_step"] = "document_verification"
            updates["workflow_notes"] = "Customer provided documents - verification required"
        
        elif email_analysis.classification == EmailClassification.DELAY_REQUEST:
            updates["customer_response_deadline"] = None  # Clear deadline
            updates["workflow_notes"] = "Customer requested deadline extension"
        
        elif email_analysis.classification == EmailClassification.WITHDRAWAL_REQUEST:
            updates["account_status"] = "withdrawal_requested"
            updates["workflow_state"] = "pending_closure"
        
        # Sentiment-based updates
        if email_analysis.sentiment == ResponseSentiment.SUSPICIOUS:
            updates["workflow_notes"] = "Customer showing evasive behavior - additional scrutiny required"
            updates["edd_required"] = True
        
        return updates
    
    def _generate_fallback_response(self, customer_profile: CustomerProfile) -> AgentResponse:
        """Generate fallback response when LLM is unavailable"""
        
        return AgentResponse(
            response_text=f"Dear {customer_profile.get_full_name()},\n\nThank you for your email. We have received your response and will review it promptly. A member of our compliance team will follow up with you within 2 business days.\n\nBest regards,\nKYC Compliance Team",
            email_type=EmailType.STATUS_UPDATE,
            follow_up_required=True,
            escalate_to_human=True,
            workflow_updates={"workflow_notes": "Email received - manual review required"},
            policy_references=[],
            compliance_requirements=[],
            next_steps=["Manual review of customer email"]
        )
    
    async def _log_email_interaction(
        self,
        customer_id: str,
        customer_email: str,
        email_analysis: EmailAnalysis,
        agent_response: AgentResponse
    ):
        """Log the email interaction for audit trail"""
        
        interaction_log = {
            "timestamp": datetime.now().isoformat(),
            "customer_id": customer_id,
            "interaction_type": "email_response_handling",
            "customer_email_length": len(customer_email),
            "classification": email_analysis.classification.value,
            "sentiment": email_analysis.sentiment.value,
            "urgency": email_analysis.urgency.value,
            "agent_response_length": len(agent_response.response_text),
            "escalated_to_human": agent_response.escalate_to_human,
            "follow_up_required": agent_response.follow_up_required
        }
        
        logger.info(f"Email interaction logged: {interaction_log}")
    
    async def send_agent_response(
        self,
        customer_profile: CustomerProfile,
        agent_response: AgentResponse
    ) -> bool:
        """Send the generated response via Gmail service"""
        
        try:
            # Prepare context for Gmail service
            context = {
                "customer_name": customer_profile.get_full_name(),
                "response_content": agent_response.response_text,
                "policy_references": agent_response.policy_references,
                "compliance_requirements": agent_response.compliance_requirements,
                "next_steps": agent_response.next_steps
            }
            
            # Send email using Gmail service
            success = await self.gmail_service.send_email(
                to_email=customer_profile.email,
                subject=f"Re: {context.get('original_subject', 'Account Application')}",
                body=agent_response.response_text,
                email_type=agent_response.email_type,
                metadata={
                    "customer_id": customer_profile.id,
                    "workflow_context": context
                }
            )
            
            if success:
                logger.info(f"Agent response sent to {customer_profile.email}")
            else:
                logger.error(f"Failed to send agent response to {customer_profile.email}")
                
            return success
            
        except Exception as e:
            logger.error(f"Failed to send agent response: {e}")
            return False

# Factory function for easy import
def create_email_response_handler() -> EmailResponseHandler:
    """Factory function to create email response handler"""
    return EmailResponseHandler()