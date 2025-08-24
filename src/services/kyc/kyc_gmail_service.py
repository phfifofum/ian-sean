"""
KYC Gmail Integration Service with Intelligent Communication Generation
Manages automated customer communications for EDD, annual reviews, and follow-ups
"""

import base64
import json
from typing import Dict, List, Any, Optional, Literal
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
import logging
from pydantic import BaseModel, Field

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from agents.kyc.kyc_state_schemas import CustomerProfile, CustomerType, RiskLevel

logger = logging.getLogger(__name__)

class EmailTemplate(BaseModel):
    """Email template with intelligent content generation"""
    template_id: str
    template_name: str
    subject_template: str
    body_template: str
    required_variables: List[str]
    customer_types: List[str]  # Which customer types this template applies to
    trigger_scenarios: List[str]  # When to use this template
    approval_required: bool = True
    urgency_level: Literal["low", "medium", "high", "critical"] = "medium"

class GmailCommunication(BaseModel):
    """Gmail communication record"""
    communication_id: str
    customer_id: str
    email_address: str
    subject: str
    body: str
    template_used: str
    trigger_reason: str
    status: Literal["draft", "pending_approval", "approved", "sent", "delivered", "failed"]
    message_id: Optional[str] = None
    sent_timestamp: Optional[datetime] = None
    delivered_timestamp: Optional[datetime] = None
    response_expected: bool = False
    response_deadline: Optional[datetime] = None
    follow_up_scheduled: Optional[datetime] = None
    created_at: datetime = datetime.now()

class KYCGmailService:
    """Gmail service for KYC customer communications with intelligent content generation"""
    
    # Gmail API scopes
    SCOPES = [
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.readonly'
    ]
    
    def __init__(self, credentials_path: str, token_path: str):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.service = None
        self.email_templates = self._initialize_email_templates()
        self.pending_communications: Dict[str, GmailCommunication] = {}
        
    async def initialize(self):
        """Initialize Gmail API service"""
        creds = None
        
        # Load existing token
        if os.path.exists(self.token_path):
            creds = Credentials.from_authorized_user_file(self.token_path, self.SCOPES)
        
        # Refresh or get new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES
                )
                creds = flow.run_local_server(port=0)
                
            # Save credentials for next run
            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('gmail', 'v1', credentials=creds)
        logger.info("Gmail service initialized successfully")
    
    def _initialize_email_templates(self) -> Dict[str, EmailTemplate]:
        """Initialize intelligent email templates for different scenarios"""
        
        templates = {
            "edd_document_request": EmailTemplate(
                template_id="edd_doc_req",
                template_name="Enhanced Due Diligence - Additional Documentation Request",
                subject_template="Additional Documentation Required - {customer_name}",
                body_template="""
Dear {customer_name},

As part of our enhanced due diligence procedures for precious metals trading, we require additional documentation to complete your account review.

Based on your profile as a {customer_type} customer with {risk_category} risk classification, please provide the following:

{document_requirements}

This request is required under UK Money Laundering Regulations 2017 and our internal compliance policies for {customer_type} customers.

Please submit the requested documentation within {response_deadline_days} business days to avoid any disruption to your account services.

{specific_instructions}

If you have any questions about this request, please contact our compliance team at compliance@company.com.

Best regards,
Compliance Team
""",
                required_variables=["customer_name", "customer_type", "risk_category", "document_requirements", "response_deadline_days", "specific_instructions"],
                customer_types=["individual", "corporate", "high_risk", "pep"],
                trigger_scenarios=["edd_triggered", "annual_review", "risk_reassessment"],
                urgency_level="high"
            ),
            
            "annual_review_notification": EmailTemplate(
                template_id="annual_review",
                template_name="Annual KYC Review Notification",
                subject_template="Annual Account Review Required - {customer_name}",
                body_template="""
Dear {customer_name},

This is to notify you that your annual account review is now due. As a valued customer with {account_tenure} years of trading history, we are required to update your information annually.

Your current profile shows:
- Customer Type: {customer_type}
- Risk Category: {risk_category}
- Last Review Date: {last_review_date}
- Trading Activity: {trading_summary}

{review_requirements}

Please complete your review within {response_deadline_days} business days. You can:
1. Update your information online at [customer portal link]
2. Schedule a call with our team at [booking link]
3. Email the completed forms to compliance@company.com

{additional_notes}

Thank you for your continued partnership.

Best regards,
Customer Relations Team
""",
                required_variables=["customer_name", "account_tenure", "customer_type", "risk_category", "last_review_date", "trading_summary", "review_requirements", "response_deadline_days", "additional_notes"],
                customer_types=["individual", "corporate"],
                trigger_scenarios=["annual_review_due", "review_overdue"],
                urgency_level="medium"
            ),
            
            "transaction_query_follow_up": EmailTemplate(
                template_id="transaction_query",
                template_name="Transaction Information Request",
                subject_template="Information Required - Recent Transaction {transaction_reference}",
                body_template="""
Dear {customer_name},

We are conducting routine monitoring of precious metals transactions and require additional information about your recent transaction:

Transaction Details:
- Reference: {transaction_reference}
- Date: {transaction_date}
- Amount: {transaction_amount}
- Product: {product_description}

{query_reason}

Please provide the following information:
{information_requested}

This information is required for compliance with money laundering regulations and our transaction monitoring procedures.

Please respond within {response_deadline_days} business days. If you have already provided this information, please disregard this message.

{contact_instructions}

Best regards,
Compliance Monitoring Team
""",
                required_variables=["customer_name", "transaction_reference", "transaction_date", "transaction_amount", "product_description", "query_reason", "information_requested", "response_deadline_days", "contact_instructions"],
                customer_types=["individual", "corporate", "high_risk"],
                trigger_scenarios=["transaction_monitoring", "suspicious_pattern", "threshold_breach"],
                urgency_level="high"
            ),
            
            "pep_status_notification": EmailTemplate(
                template_id="pep_notification",
                template_name="PEP Status Notification and Requirements",
                subject_template="Important: Enhanced Monitoring Requirements - {customer_name}",
                body_template="""
Dear {customer_name},

During our routine screening processes, we have identified that you may have Politically Exposed Person (PEP) status based on {pep_identification_reason}.

As a result, your account is subject to enhanced monitoring requirements under UK Money Laundering Regulations:

Enhanced Requirements:
{enhanced_requirements}

This does not affect your ability to trade precious metals, but requires additional oversight and documentation for compliance purposes.

{pep_specific_instructions}

We value your business and are committed to ensuring full regulatory compliance while providing excellent service.

If you believe this classification is incorrect, please contact us immediately with supporting documentation.

Best regards,
Senior Compliance Team
""",
                required_variables=["customer_name", "pep_identification_reason", "enhanced_requirements", "pep_specific_instructions"],
                customer_types=["pep", "high_risk"],
                trigger_scenarios=["pep_detected", "pep_screening_alert"],
                urgency_level="critical"
            ),
            
            "account_restriction_notice": EmailTemplate(
                template_id="account_restriction",
                template_name="Account Restriction Notice",
                subject_template="Important Account Notice - {customer_name}",
                body_template="""
Dear {customer_name},

This notice is to inform you that temporary restrictions have been applied to your account pending completion of our compliance review.

Restriction Details:
- Applied Date: {restriction_date}
- Restriction Type: {restriction_type}
- Reason: {restriction_reason}

During this period:
{restriction_impact}

Required Actions:
{required_actions}

Expected Resolution Timeline: {expected_resolution}

{urgent_contact_information}

We apologize for any inconvenience and appreciate your cooperation in this matter.

Best regards,
Compliance Management Team
""",
                required_variables=["customer_name", "restriction_date", "restriction_type", "restriction_reason", "restriction_impact", "required_actions", "expected_resolution", "urgent_contact_information"],
                customer_types=["individual", "corporate", "high_risk"],
                trigger_scenarios=["account_blocked", "compliance_hold", "investigation"],
                urgency_level="critical"
            )
        }
        
        return templates
    
    async def generate_intelligent_communication(
        self,
        customer_profile: CustomerProfile,
        trigger_scenario: str,
        context_data: Dict[str, Any],
        template_id: Optional[str] = None
    ) -> GmailCommunication:
        """Generate intelligent communication based on customer profile and context"""
        
        # Select appropriate template if not specified
        if not template_id:
            template_id = self._select_template(customer_profile, trigger_scenario, context_data)
        
        template = self.email_templates.get(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")
        
        # Generate intelligent content
        subject = await self._generate_intelligent_subject(template, customer_profile, context_data)
        body = await self._generate_intelligent_body(template, customer_profile, context_data)
        
        # Create communication record
        communication = GmailCommunication(
            communication_id=f"gmail_{uuid.uuid4().hex[:12]}",
            customer_id=customer_profile.customer_id,
            email_address=customer_profile.email,
            subject=subject,
            body=body,
            template_used=template_id,
            trigger_reason=trigger_scenario,
            status="draft",
            response_expected=self._requires_response(template_id, trigger_scenario),
            response_deadline=self._calculate_response_deadline(template.urgency_level),
            follow_up_scheduled=self._calculate_follow_up_date(template.urgency_level)
        )
        
        # Store for approval workflow
        self.pending_communications[communication.communication_id] = communication
        
        return communication
    
    async def approve_and_send_communication(
        self,
        communication_id: str,
        approved_by: str,
        modifications: Optional[Dict[str, str]] = None
    ) -> bool:
        """Approve and send a pending communication"""
        
        if communication_id not in self.pending_communications:
            raise ValueError(f"Communication {communication_id} not found")
        
        communication = self.pending_communications[communication_id]
        
        # Apply any modifications
        if modifications:
            if "subject" in modifications:
                communication.subject = modifications["subject"]
            if "body" in modifications:
                communication.body = modifications["body"]
        
        # Update status
        communication.status = "approved"
        
        # Send email
        success = await self._send_email(communication)
        
        if success:
            communication.status = "sent"
            communication.sent_timestamp = datetime.now()
            logger.info(f"Successfully sent communication {communication_id} to {communication.email_address}")
        else:
            communication.status = "failed"
            logger.error(f"Failed to send communication {communication_id} to {communication.email_address}")
        
        return success
    
    async def schedule_follow_up_communication(
        self,
        original_communication_id: str,
        follow_up_type: str,
        days_delay: int = 7
    ) -> GmailCommunication:
        """Schedule a follow-up communication"""
        
        original = self.pending_communications.get(original_communication_id)
        if not original:
            raise ValueError(f"Original communication {original_communication_id} not found")
        
        # Generate follow-up content based on type
        follow_up_templates = {
            "reminder": {
                "subject": f"Reminder: {original.subject}",
                "body_prefix": "This is a reminder regarding our previous communication.\n\n"
            },
            "escalation": {
                "subject": f"Urgent: Response Required - {original.subject}",
                "body_prefix": "We have not yet received a response to our previous communication. Immediate action is required.\n\n"
            },
            "final_notice": {
                "subject": f"Final Notice: {original.subject}",
                "body_prefix": "This is our final attempt to contact you regarding the outstanding requirements below.\n\n"
            }
        }
        
        template_config = follow_up_templates.get(follow_up_type, follow_up_templates["reminder"])
        
        follow_up = GmailCommunication(
            communication_id=f"followup_{uuid.uuid4().hex[:12]}",
            customer_id=original.customer_id,
            email_address=original.email_address,
            subject=template_config["subject"],
            body=template_config["body_prefix"] + original.body,
            template_used=f"{original.template_used}_followup",
            trigger_reason=f"follow_up_{follow_up_type}",
            status="draft",
            response_expected=True,
            response_deadline=datetime.now() + timedelta(days=days_delay),
            follow_up_scheduled=None  # No further follow-ups by default
        )
        
        self.pending_communications[follow_up.communication_id] = follow_up
        
        return follow_up
    
    async def track_email_responses(self) -> List[Dict[str, Any]]:
        """Track responses to sent communications"""
        
        if not self.service:
            await self.initialize()
        
        responses = []
        
        try:
            # Get recent emails
            results = self.service.users().messages().list(
                userId='me',
                q='is:unread',
                maxResults=50
            ).execute()
            
            messages = results.get('messages', [])
            
            for message in messages:
                msg_detail = self.service.users().messages().get(
                    userId='me',
                    id=message['id']
                ).execute()
                
                # Extract relevant information
                headers = msg_detail['payload'].get('headers', [])
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
                
                # Check if this is a response to our communications
                matching_communication = self._find_matching_communication(subject, sender)
                
                if matching_communication:
                    responses.append({
                        "communication_id": matching_communication.communication_id,
                        "response_subject": subject,
                        "response_sender": sender,
                        "response_date": datetime.now(),
                        "gmail_message_id": message['id']
                    })
        
        except HttpError as error:
            logger.error(f'Gmail API error when tracking responses: {error}')
        
        return responses
    
    def _select_template(
        self,
        customer_profile: CustomerProfile,
        trigger_scenario: str,
        context_data: Dict[str, Any]
    ) -> str:
        """Intelligently select the most appropriate template"""
        
        # Score each template based on customer profile and scenario
        template_scores = {}
        
        for template_id, template in self.email_templates.items():
            score = 0
            
            # Check customer type match
            if customer_profile.customer_type.value in template.customer_types:
                score += 3
            
            # Check scenario match
            if trigger_scenario in template.trigger_scenarios:
                score += 5
            
            # Check for specific context matches
            if "pep" in trigger_scenario.lower() and "pep" in template_id:
                score += 3
            if "annual" in trigger_scenario.lower() and "annual" in template_id:
                score += 3
            if "transaction" in trigger_scenario.lower() and "transaction" in template_id:
                score += 3
            
            template_scores[template_id] = score
        
        # Return the highest scoring template
        best_template = max(template_scores.items(), key=lambda x: x[1])
        return best_template[0]
    
    async def _generate_intelligent_subject(
        self,
        template: EmailTemplate,
        customer_profile: CustomerProfile,
        context_data: Dict[str, Any]
    ) -> str:
        """Generate intelligent email subject"""
        
        # Prepare variables for template
        variables = {
            "customer_name": customer_profile.name,
            "customer_type": customer_profile.customer_type.value.title(),
            "transaction_reference": context_data.get("transaction_reference", ""),
            "transaction_amount": context_data.get("transaction_amount", ""),
        }
        
        # Add context-specific variables
        variables.update(context_data.get("template_variables", {}))
        
        try:
            return template.subject_template.format(**variables)
        except KeyError as e:
            logger.warning(f"Missing variable {e} for subject template, using fallback")
            return f"Important Communication - {customer_profile.name}"
    
    async def _generate_intelligent_body(
        self,
        template: EmailTemplate,
        customer_profile: CustomerProfile,
        context_data: Dict[str, Any]
    ) -> str:
        """Generate intelligent email body with context-aware content"""
        
        # Base variables
        variables = {
            "customer_name": customer_profile.name,
            "customer_type": customer_profile.customer_type.value.title(),
            "risk_category": customer_profile.risk_category.value.title(),
        }
        
        # Generate context-specific content
        if template.template_id == "edd_doc_req":
            variables.update(self._generate_edd_content(customer_profile, context_data))
        elif template.template_id == "annual_review":
            variables.update(self._generate_annual_review_content(customer_profile, context_data))
        elif template.template_id == "transaction_query":
            variables.update(self._generate_transaction_query_content(customer_profile, context_data))
        elif template.template_id == "pep_notification":
            variables.update(self._generate_pep_content(customer_profile, context_data))
        elif template.template_id == "account_restriction":
            variables.update(self._generate_restriction_content(customer_profile, context_data))
        
        # Add any additional context variables
        variables.update(context_data.get("template_variables", {}))
        
        try:
            return template.body_template.format(**variables)
        except KeyError as e:
            logger.warning(f"Missing variable {e} for body template")
            # Return template with placeholder for missing variables
            return template.body_template.replace(f"{{{e}}}", f"[{e.upper()}_TO_BE_DETERMINED]")
    
    def _generate_edd_content(self, customer_profile: CustomerProfile, context_data: Dict) -> Dict[str, str]:
        """Generate EDD-specific content"""
        
        doc_requirements = []
        
        if customer_profile.customer_type == CustomerType.INDIVIDUAL:
            doc_requirements.extend([
                "• Updated bank statements (last 6 months)",
                "• Source of wealth documentation",
                "• Enhanced identity verification"
            ])
        else:
            doc_requirements.extend([
                "• Updated corporate structure diagram",
                "• Latest audited financial statements",
                "• Beneficial ownership register",
                "• Board resolutions for precious metals trading"
            ])
        
        if customer_profile.pep_status:
            doc_requirements.append("• PEP source of funds declaration")
        
        if customer_profile.high_risk_jurisdiction:
            doc_requirements.append("• Additional jurisdiction-specific compliance documentation")
        
        return {
            "document_requirements": "\n".join(doc_requirements),
            "response_deadline_days": "14" if customer_profile.risk_category != RiskLevel.CRITICAL else "7",
            "specific_instructions": "Please submit documents through our secure portal or encrypted email."
        }
    
    def _generate_annual_review_content(self, customer_profile: CustomerProfile, context_data: Dict) -> Dict[str, str]:
        """Generate annual review content"""
        
        review_reqs = [
            "• Update personal/corporate information",
            "• Confirm source of wealth and funds",
            "• Review trading objectives and limits"
        ]
        
        if customer_profile.risk_category in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            review_reqs.append("• Enhanced risk assessment questionnaire")
        
        return {
            "account_tenure": str(context_data.get("account_years", 1)),
            "last_review_date": customer_profile.last_review_date.strftime("%B %Y") if customer_profile.last_review_date else "Initial Setup",
            "trading_summary": context_data.get("trading_summary", "Regular precious metals trading activity"),
            "review_requirements": "\n".join(review_reqs),
            "response_deadline_days": "30",
            "additional_notes": "Your cooperation ensures continued compliance with regulatory requirements."
        }
    
    def _generate_transaction_query_content(self, customer_profile: CustomerProfile, context_data: Dict) -> Dict[str, str]:
        """Generate transaction query content"""
        
        return {
            "transaction_reference": context_data.get("transaction_reference", "TXN-XXXX"),
            "transaction_date": context_data.get("transaction_date", "Recent"),
            "transaction_amount": context_data.get("transaction_amount", "Amount under review"),
            "product_description": context_data.get("product_description", "Precious metals"),
            "query_reason": context_data.get("query_reason", "Routine transaction monitoring has identified this transaction for additional review."),
            "information_requested": context_data.get("information_requested", "• Purpose of transaction\n• Source of funds\n• Intended use of precious metals"),
            "response_deadline_days": "10",
            "contact_instructions": "Please respond directly to this email or call our compliance hotline."
        }
    
    def _generate_pep_content(self, customer_profile: CustomerProfile, context_data: Dict) -> Dict[str, str]:
        """Generate PEP-specific content"""
        
        enhanced_reqs = [
            "• Senior management approval for all transactions",
            "• Enhanced ongoing monitoring",
            "• Additional source of funds verification",
            "• Quarterly compliance reviews"
        ]
        
        return {
            "pep_identification_reason": context_data.get("pep_reason", "automated screening processes"),
            "enhanced_requirements": "\n".join(enhanced_reqs),
            "pep_specific_instructions": "Please contact our senior compliance team directly for all account matters."
        }
    
    def _generate_restriction_content(self, customer_profile: CustomerProfile, context_data: Dict) -> Dict[str, str]:
        """Generate account restriction content"""
        
        return {
            "restriction_date": datetime.now().strftime("%B %d, %Y"),
            "restriction_type": context_data.get("restriction_type", "Temporary trading suspension"),
            "restriction_reason": context_data.get("restriction_reason", "Pending compliance review"),
            "restriction_impact": context_data.get("restriction_impact", "• Trading activities temporarily suspended\n• Account access maintained for information"),
            "required_actions": context_data.get("required_actions", "• Respond to compliance team requests\n• Provide requested documentation"),
            "expected_resolution": context_data.get("expected_resolution", "5-10 business days upon receipt of required information"),
            "urgent_contact_information": "For urgent matters, contact compliance@company.com or call +44-XXX-XXXX"
        }
    
    async def _send_email(self, communication: GmailCommunication) -> bool:
        """Send email via Gmail API"""
        
        if not self.service:
            await self.initialize()
        
        try:
            # Create message
            message = MIMEText(communication.body)
            message['to'] = communication.email_address
            message['subject'] = communication.subject
            message['from'] = 'compliance@company.com'  # Configure with actual sender
            
            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
            
            # Send message
            send_result = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            # Store message ID for tracking
            communication.message_id = send_result.get('id')
            
            return True
            
        except HttpError as error:
            logger.error(f'Gmail API error when sending email: {error}')
            return False
        except Exception as error:
            logger.error(f'Unexpected error when sending email: {error}')
            return False
    
    def _requires_response(self, template_id: str, trigger_scenario: str) -> bool:
        """Determine if communication requires customer response"""
        
        response_required_templates = [
            "edd_doc_req", "annual_review", "transaction_query", "account_restriction"
        ]
        
        return template_id in response_required_templates
    
    def _calculate_response_deadline(self, urgency: str) -> datetime:
        """Calculate response deadline based on urgency"""
        
        deadline_days = {
            "low": 30,
            "medium": 14,
            "high": 10,
            "critical": 7
        }
        
        days = deadline_days.get(urgency, 14)
        return datetime.now() + timedelta(days=days)
    
    def _calculate_follow_up_date(self, urgency: str) -> datetime:
        """Calculate when to send follow-up communication"""
        
        follow_up_days = {
            "low": 21,
            "medium": 10,
            "high": 7,
            "critical": 3
        }
        
        days = follow_up_days.get(urgency, 10)
        return datetime.now() + timedelta(days=days)
    
    def _find_matching_communication(self, subject: str, sender: str) -> Optional[GmailCommunication]:
        """Find communication that matches an incoming response"""
        
        for comm in self.pending_communications.values():
            if (comm.email_address.lower() in sender.lower() and 
                comm.status == "sent" and
                any(word in subject.lower() for word in comm.subject.lower().split()[:3])):
                return comm
        
        return None

# Factory functions for easy integration

async def create_edd_communication(customer_profile: CustomerProfile, context: Dict[str, Any]) -> GmailCommunication:
    """Create EDD document request communication"""
    service = KYCGmailService("credentials.json", "token.json")
    return await service.generate_intelligent_communication(
        customer_profile, "edd_triggered", context, "edd_doc_req"
    )

async def create_annual_review_communication(customer_profile: CustomerProfile, context: Dict[str, Any]) -> GmailCommunication:
    """Create annual review notification communication"""
    service = KYCGmailService("credentials.json", "token.json")
    return await service.generate_intelligent_communication(
        customer_profile, "annual_review_due", context, "annual_review"
    )

async def create_transaction_query_communication(customer_profile: CustomerProfile, context: Dict[str, Any]) -> GmailCommunication:
    """Create transaction information request communication"""
    service = KYCGmailService("credentials.json", "token.json")
    return await service.generate_intelligent_communication(
        customer_profile, "transaction_monitoring", context, "transaction_query"
    )