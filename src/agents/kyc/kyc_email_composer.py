"""
KYC Email Composer

This service composes KYC-specific emails based on workflow state and compliance requirements.
It generates email content and uses the generic Gmail service to send them.

Usage:
    composer = KYCEmailComposer()
    await composer.send_document_request(customer_profile, missing_docs)
    await composer.send_compliance_question(customer_profile, pep_context)
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

from .kyc_state_schemas import CustomerProfile
from utils.gmail_service import GmailService, EmailType
from utils.elastic_and_neo_search import ElasticAndNeoSearch

logger = logging.getLogger(__name__)

class KYCEmailTemplate(str, Enum):
    """KYC-specific email template types"""
    WELCOME = "welcome"
    DOCUMENT_REQUEST = "document_request"
    PEP_VERIFICATION = "pep_verification"
    ENHANCED_DUE_DILIGENCE = "enhanced_due_diligence"
    RISK_ASSESSMENT_FOLLOWUP = "risk_assessment_followup"
    COMPLIANCE_CLARIFICATION = "compliance_clarification"
    APPROVAL_NOTIFICATION = "approval_notification"
    REJECTION_NOTIFICATION = "rejection_notification"
    STATUS_UPDATE = "status_update"

class KYCEmailComposer:
    """Composes KYC-specific emails with compliance awareness"""
    
    def __init__(self):
        self.gmail_service = GmailService()
        
        try:
            self.search_util = ElasticAndNeoSearch(content_storage=None, intelligence_service=None)
        except ImportError:
            self.search_util = None
            
        # KYC email templates
        self.templates = {
            KYCEmailTemplate.WELCOME: {
                "subject": "Welcome to Bullion Trading - Account Setup Required",
                "body": """Dear {customer_name},

Welcome to our precious metals trading platform. To complete your account setup, we need to verify your identity and collect some additional information as required by regulatory guidelines.

Please provide the following:
{requirements_list}

You can reply to this email with the requested information or upload documents through our secure portal.

If you have any questions, please don't hesitate to contact us.

Best regards,
KYC Compliance Team
Bullion Trading Platform"""
            },
            
            KYCEmailTemplate.DOCUMENT_REQUEST: {
                "subject": "Additional Documentation Required - {customer_name}",
                "body": """Dear {customer_name},

Thank you for your interest in our precious metals trading services. To comply with anti-money laundering regulations, we require additional documentation:

{missing_documents}

Please provide these documents within 7 business days. You can:
1. Reply to this email with secure attachments
2. Upload through our customer portal
3. Mail certified copies to our compliance department

{additional_instructions}

Thank you for your cooperation.

Best regards,
KYC Compliance Team"""
            },
            
            KYCEmailTemplate.PEP_VERIFICATION: {
                "subject": "Enhanced Verification Required - Politically Exposed Person Status",
                "body": """Dear {customer_name},

As part of our compliance procedures, we have identified that you may be classified as a Politically Exposed Person (PEP) or have connections to PEPs.

Under regulatory requirements, we must collect additional information:

{pep_requirements}

This enhanced due diligence is standard procedure and does not affect your eligibility for our services.

Please provide the requested information within 10 business days.

{specific_instructions}

Best regards,
Enhanced Due Diligence Team"""
            },
            
            KYCEmailTemplate.COMPLIANCE_CLARIFICATION: {
                "subject": "Clarification Required - {topic}",
                "body": """Dear {customer_name},

We need clarification on the following information provided in your application:

{clarification_points}

Please provide additional details or documentation to help us complete your verification.

{next_steps}

Thank you for your prompt attention to this matter.

Best regards,
KYC Compliance Team"""
            },
            
            KYCEmailTemplate.APPROVAL_NOTIFICATION: {
                "subject": "Account Approved - Welcome to Bullion Trading",
                "body": """Dear {customer_name},

Congratulations! Your account has been approved and you can now begin trading precious metals on our platform.

Your account details:
- Account ID: {account_id}
- Risk Level: {risk_level}
- Trading Limits: {trading_limits}

{welcome_instructions}

Welcome aboard!

Best regards,
Account Management Team"""
            },
            
            KYCEmailTemplate.REJECTION_NOTIFICATION: {
                "subject": "Account Application Status",
                "body": """Dear {customer_name},

After careful review of your application, we are unable to approve your account at this time.

Reason: {rejection_reason}

{appeal_process}

If you have any questions about this decision, please contact our compliance team.

Best regards,
KYC Compliance Team"""
            }
        }
    
    async def send_document_request(
        self,
        customer_profile: CustomerProfile,
        missing_documents: List[str],
        additional_context: Dict[str, Any] = None
    ) -> bool:
        """Send document request email with KYC-specific formatting"""
        
        try:
            # Format missing documents list
            doc_list = self._format_document_list(missing_documents, customer_profile.customer_type)
            
            # Get additional instructions based on customer risk level
            instructions = await self._get_document_instructions(customer_profile, additional_context)
            
            # Compose email content
            email_content = self._compose_email(
                KYCEmailTemplate.DOCUMENT_REQUEST,
                customer_name=customer_profile.get_full_name(),
                missing_documents=doc_list,
                additional_instructions=instructions
            )
            
            # Send via Gmail service
            success = await self.gmail_service.send_email(
                to_email=customer_profile.email,
                subject=email_content["subject"],
                body=email_content["body"],
                email_type=EmailType.REQUEST,
                metadata={
                    "customer_id": customer_profile.id,
                    "template": KYCEmailTemplate.DOCUMENT_REQUEST.value,
                    "workflow_context": additional_context
                }
            )
            
            if success:
                logger.info(f"Document request sent to {customer_profile.email}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to send document request: {e}")
            return False
    
    async def send_pep_verification_request(
        self,
        customer_profile: CustomerProfile,
        pep_context: Dict[str, Any]
    ) -> bool:
        """Send PEP verification request with regulation-specific requirements"""
        
        try:
            # Search for PEP-specific requirements
            pep_requirements = await self._get_pep_requirements(customer_profile, pep_context)
            
            # Get specific instructions
            instructions = await self._get_pep_instructions(customer_profile, pep_context)
            
            # Compose email content
            email_content = self._compose_email(
                KYCEmailTemplate.PEP_VERIFICATION,
                customer_name=customer_profile.get_full_name(),
                pep_requirements=pep_requirements,
                specific_instructions=instructions
            )
            
            # Send via Gmail service
            success = await self.gmail_service.send_email(
                to_email=customer_profile.email,
                subject=email_content["subject"],
                body=email_content["body"],
                email_type=EmailType.REQUEST,
                metadata={
                    "customer_id": customer_profile.id,
                    "template": KYCEmailTemplate.PEP_VERIFICATION.value,
                    "pep_context": pep_context
                }
            )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to send PEP verification request: {e}")
            return False
    
    async def send_compliance_clarification(
        self,
        customer_profile: CustomerProfile,
        clarification_topic: str,
        clarification_points: List[str],
        workflow_context: Dict[str, Any] = None
    ) -> bool:
        """Send compliance clarification request based on policy search results"""
        
        try:
            # Search for relevant compliance guidance
            policy_guidance = await self._search_compliance_guidance(
                clarification_topic, 
                customer_profile, 
                workflow_context
            )
            
            # Format clarification points
            points_text = self._format_clarification_points(clarification_points, policy_guidance)
            
            # Get next steps based on compliance requirements
            next_steps = self._get_clarification_next_steps(clarification_points, policy_guidance)
            
            # Compose email content
            email_content = self._compose_email(
                KYCEmailTemplate.COMPLIANCE_CLARIFICATION,
                customer_name=customer_profile.get_full_name(),
                topic=clarification_topic,
                clarification_points=points_text,
                next_steps=next_steps
            )
            
            # Send via Gmail service
            success = await self.gmail_service.send_email(
                to_email=customer_profile.email,
                subject=email_content["subject"],
                body=email_content["body"],
                email_type=EmailType.CLARIFICATION,
                metadata={
                    "customer_id": customer_profile.id,
                    "template": KYCEmailTemplate.COMPLIANCE_CLARIFICATION.value,
                    "clarification_topic": clarification_topic,
                    "policy_guidance": policy_guidance
                }
            )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to send compliance clarification: {e}")
            return False
    
    async def send_status_update(
        self,
        customer_profile: CustomerProfile,
        status_message: str,
        next_actions: List[str] = None,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """Send generic status update email"""
        
        try:
            # Simple status update email
            subject = f"Account Status Update - {customer_profile.get_full_name()}"
            
            body = f"""Dear {customer_profile.get_full_name()},

{status_message}

"""
            
            if next_actions:
                body += "Next steps:\n"
                for i, action in enumerate(next_actions, 1):
                    body += f"{i}. {action}\n"
                body += "\n"
            
            body += """If you have any questions, please contact our team.

Best regards,
KYC Compliance Team"""
            
            # Send via Gmail service
            success = await self.gmail_service.send_email(
                to_email=customer_profile.email,
                subject=subject,
                body=body,
                email_type=EmailType.UPDATE,
                metadata={
                    "customer_id": customer_profile.id,
                    "template": KYCEmailTemplate.STATUS_UPDATE.value,
                    "custom_metadata": metadata
                }
            )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to send status update: {e}")
            return False
    
    def _compose_email(self, template_type: KYCEmailTemplate, **kwargs) -> Dict[str, str]:
        """Compose email using template and provided context"""
        
        template = self.templates.get(template_type)
        if not template:
            raise ValueError(f"Template not found: {template_type}")
        
        try:
            subject = template["subject"].format(**kwargs)
            body = template["body"].format(**kwargs)
            
            return {
                "subject": subject,
                "body": body
            }
            
        except KeyError as e:
            logger.error(f"Missing template variable: {e}")
            raise
    
    def _format_document_list(self, missing_docs: List[str], customer_type: str) -> str:
        """Format missing documents list based on customer type"""
        
        doc_descriptions = {
            "passport": "Valid passport (photo page)",
            "driving_license": "Valid driving license (both sides)",
            "proof_of_address": "Utility bill or bank statement (dated within 3 months)",
            "bank_statement": "Bank statement (last 3 months)",
            "selfie": "Selfie photo holding your ID document",
            "incorporation_cert": "Certificate of incorporation",
            "directors_details": "Details of all directors and beneficial owners",
            "beneficial_ownership": "Beneficial ownership declaration",
            "business_address_proof": "Proof of business address"
        }
        
        formatted_list = []
        for doc in missing_docs:
            description = doc_descriptions.get(doc, doc.replace("_", " ").title())
            formatted_list.append(f"• {description}")
        
        return "\n".join(formatted_list)
    
    async def _get_document_instructions(
        self,
        customer_profile: CustomerProfile,
        context: Dict[str, Any] = None
    ) -> str:
        """Get additional instructions based on customer profile and context"""
        
        instructions = []
        
        if customer_profile.is_pep:
            instructions.append("As a Politically Exposed Person, enhanced verification is required.")
        
        if customer_profile.customer_type.lower() == "corporate":
            instructions.append("Corporate customers require certified copies of all business documents.")
        
        if customer_profile.country and customer_profile.country not in ["GB", "US", "EU"]:
            instructions.append("Documents in foreign languages must be accompanied by certified translations.")
        
        if not instructions:
            instructions.append("Please ensure all documents are clear and legible.")
        
        return "\n".join(instructions)
    
    async def _get_pep_requirements(
        self,
        customer_profile: CustomerProfile,
        pep_context: Dict[str, Any]
    ) -> str:
        """Get PEP-specific requirements based on search results"""
        
        requirements = [
            "• Source of wealth declaration with supporting documentation",
            "• Details of political positions held (current and previous 12 months)",
            "• Family member political connections disclosure",
            "• Enhanced identity verification documentation"
        ]
        
        # Add context-specific requirements
        if pep_context.get("high_profile"):
            requirements.append("• Media coverage or public records verification")
        
        if pep_context.get("sanctions_check_required"):
            requirements.append("• Additional sanctions screening documentation")
        
        return "\n".join(requirements)
    
    async def _get_pep_instructions(
        self,
        customer_profile: CustomerProfile,
        pep_context: Dict[str, Any]
    ) -> str:
        """Get PEP-specific instructions"""
        
        instructions = [
            "Please provide all requested documentation via secure email or our encrypted portal.",
            "All documents should be certified copies or notarized originals.",
            "This process is confidential and handled by our senior compliance team."
        ]
        
        if pep_context.get("expedited"):
            instructions.insert(0, "This case has been marked for expedited review.")
        
        return "\n".join(instructions)
    
    async def _search_compliance_guidance(
        self,
        topic: str,
        customer_profile: CustomerProfile,
        workflow_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Search for compliance guidance using unified search"""
        
        if not self.search_util:
            return {}
        
        try:
            # Build search query
            search_terms = [topic, "compliance requirements"]
            
            if customer_profile.is_pep:
                search_terms.append("PEP politically exposed person")
            if customer_profile.customer_type.lower() == "corporate":
                search_terms.append("corporate business entity")
            if customer_profile.country:
                search_terms.append(f"{customer_profile.country} jurisdiction")
            
            search_query = " ".join(search_terms)
            
            # Perform search
            results = await self.search_util.unified_search(
                query=search_query,
                max_results=5,
                search_type="compliance_guidance"
            )
            
            return {
                "sources": results.get("articles", [])[:3] if results else [],
                "guidance_found": bool(results and results.get("articles"))
            }
            
        except Exception as e:
            logger.error(f"Compliance guidance search failed: {e}")
            return {}
    
    def _format_clarification_points(
        self,
        points: List[str],
        policy_guidance: Dict[str, Any]
    ) -> str:
        """Format clarification points with policy context"""
        
        formatted_points = []
        
        for i, point in enumerate(points, 1):
            formatted_points.append(f"{i}. {point}")
        
        # Add policy context if available
        if policy_guidance.get("guidance_found"):
            formatted_points.append("\nThis request is based on regulatory compliance requirements.")
        
        return "\n".join(formatted_points)
    
    def _get_clarification_next_steps(
        self,
        clarification_points: List[str],
        policy_guidance: Dict[str, Any]
    ) -> str:
        """Get next steps for clarification request"""
        
        steps = [
            "Please reply to this email with the requested clarifications.",
            "If you need assistance, our compliance team is available to help.",
            "We aim to complete the review within 3 business days of receiving your response."
        ]
        
        if policy_guidance.get("guidance_found"):
            steps.append("Additional documentation may be required based on regulatory guidelines.")
        
        return "\n".join(steps)

# Factory function for easy import
def create_kyc_email_composer() -> KYCEmailComposer:
    """Factory function to create KYC email composer"""
    return KYCEmailComposer()