"""
Generic Gmail Service Utility

This utility provides generic Gmail integration for sending and receiving emails.
It accepts pre-composed email content from agents and handles the technical aspects
of email delivery and retrieval.

Usage:
    gmail_service = GmailService()
    success = await gmail_service.send_email(
        to_email="customer@example.com",
        subject="Your subject here", 
        body="Your email content here",
        attachments=["file.pdf"]
    )
"""

import os
import asyncio
import smtplib
import imaplib
import email
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from email.mime.base import MimeBase
from email import encoders
import logging
from dataclasses import dataclass
from enum import Enum

# Import email response simulator for testing mode
try:
    from .email_response_simulator import EmailResponseSimulator, ResponseScenario
    EMAIL_SIMULATOR_AVAILABLE = True
except ImportError:
    EMAIL_SIMULATOR_AVAILABLE = False
    EmailResponseSimulator = None
    ResponseScenario = None

logger = logging.getLogger(__name__)

class EmailType(str, Enum):
    """Generic email types for categorization"""
    NOTIFICATION = "notification"
    REQUEST = "request" 
    CLARIFICATION = "clarification"
    UPDATE = "update"
    CONFIRMATION = "confirmation"

@dataclass
class EmailResponse:
    """Structure for email response tracking"""
    message_id: str
    from_email: str
    subject: str
    body: str
    received_at: datetime
    conversation_thread: str
    metadata: Optional[Dict[str, Any]] = None

class GmailService:
    """Generic Gmail service for sending and receiving emails"""
    
    def __init__(self):
        self.smtp_server = os.getenv('GMAIL_SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('GMAIL_SMTP_PORT', '587'))
        self.imap_server = os.getenv('GMAIL_IMAP_SERVER', 'imap.gmail.com')
        self.imap_port = int(os.getenv('GMAIL_IMAP_PORT', '993'))
        
        # Gmail credentials
        self.email = os.getenv('GMAIL_EMAIL')
        self.password = os.getenv('GMAIL_APP_PASSWORD')  # Use app-specific password
        
        # Testing mode configuration
        self.testing_mode = os.getenv('TESTING_MODE', 'false').lower() == 'true'
        self.simulate_responses = os.getenv('SIMULATE_EMAIL_RESPONSES', 'false').lower() == 'true'
        
        # Initialize email response simulator if in testing mode
        if self.testing_mode and self.simulate_responses and EMAIL_SIMULATOR_AVAILABLE:
            self.email_simulator = EmailResponseSimulator()
            logger.info("Email testing mode enabled with response simulation")
        else:
            self.email_simulator = None
        
        if not self.email or not self.password:
            if self.testing_mode:
                logger.info("Gmail credentials not configured - using testing mode")
            else:
                logger.warning("Gmail credentials not configured. Set GMAIL_EMAIL and GMAIL_APP_PASSWORD environment variables.")
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        email_type: EmailType = EmailType.NOTIFICATION,
        attachments: List[str] = None,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """
        Send a generic email with provided content
        
        Args:
            to_email: Recipient email address
            subject: Email subject line
            body: Email body content (plain text or HTML)
            email_type: Type of email for categorization
            attachments: List of file paths to attach
            metadata: Optional metadata for tracking/logging
            
        Returns:
            bool: Success status
        """
        
        try:
            # Handle testing mode
            if self.testing_mode:
                return await self._send_email_testing_mode(
                    to_email, subject, body, email_type, attachments, metadata
                )
            
            if not self.email or not self.password:
                logger.error("Gmail credentials not configured")
                return False
            
            # Create message
            msg = MimeMultipart()
            msg['From'] = self.email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body
            msg.attach(MimeText(body, 'plain'))
            
            # Add attachments if provided
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, "rb") as attachment:
                            part = MimeBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                        
                        encoders.encode_base64(part)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename= {os.path.basename(file_path)}'
                        )
                        msg.attach(part)
                    else:
                        logger.warning(f"Attachment file not found: {file_path}")
            
            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email, self.password)
            
            text = msg.as_string()
            server.sendmail(self.email, to_email, text)
            server.quit()
            
            logger.info(f"Email sent successfully to {to_email}")
            
            # Log email for tracking
            await self._log_outbound_email(
                to_email=to_email,
                subject=subject,
                body=body,
                email_type=email_type,
                metadata=metadata
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False
    
    async def check_incoming_emails(
        self,
        since_date: Optional[datetime] = None,
        folder: str = "INBOX",
        search_criteria: Optional[str] = None
    ) -> List[EmailResponse]:
        """
        Check for incoming emails
        
        Args:
            since_date: Only get emails after this date
            folder: Email folder to check (default: INBOX)
            search_criteria: Optional search criteria (e.g., 'FROM "customer@example.com"')
            
        Returns:
            List of EmailResponse objects
        """
        
        try:
            if not self.email or not self.password:
                logger.error("Gmail credentials not configured")
                return []
            
            # Connect to IMAP server
            mail = imaplib.IMAP4_SSL(self.imap_server, self.imap_port)
            mail.login(self.email, self.password)
            mail.select(folder)
            
            # Build search criteria
            search = search_criteria or "ALL"
            if since_date:
                date_str = since_date.strftime('%d-%b-%Y')
                search = f'SINCE {date_str}'
                if search_criteria:
                    search = f'({search_criteria}) SINCE {date_str}'
            
            # Search for emails
            status, messages = mail.search(None, search)
            
            if status != "OK":
                logger.error("Failed to search emails")
                return []
            
            emails = []
            message_ids = messages[0].split()
            
            # Process each email
            for msg_id in message_ids[-50:]:  # Get last 50 emails
                status, msg_data = mail.fetch(msg_id, "(RFC822)")
                
                if status == "OK":
                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)
                    
                    # Extract email content
                    body = self._extract_email_body(email_message)
                    
                    emails.append(EmailResponse(
                        message_id=email_message.get("Message-ID", ""),
                        from_email=email_message.get("From", ""),
                        subject=email_message.get("Subject", ""),
                        body=body,
                        received_at=datetime.now(),
                        conversation_thread=email_message.get("In-Reply-To", ""),
                        metadata={
                            "folder": folder,
                            "raw_headers": dict(email_message.items())
                        }
                    ))
            
            mail.close()
            mail.logout()
            
            logger.info(f"Retrieved {len(emails)} emails from {folder}")
            return emails
            
        except Exception as e:
            logger.error(f"Error checking incoming emails: {e}")
            return []
    
    def _extract_email_body(self, email_message) -> str:
        """Extract plain text body from email message"""
        try:
            if email_message.is_multipart():
                for part in email_message.walk():
                    if part.get_content_type() == "text/plain":
                        return part.get_payload(decode=True).decode()
            else:
                return email_message.get_payload(decode=True).decode()
        except Exception as e:
            logger.error(f"Error extracting email body: {e}")
            return ""
        
        return ""
    
    async def _log_outbound_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        email_type: EmailType,
        metadata: Dict[str, Any] = None
    ):
        """Log outbound email for tracking and audit purposes"""
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "direction": "outbound",
            "to_email": to_email,
            "subject": subject,
            "body_length": len(body),
            "email_type": email_type.value,
            "metadata": metadata or {}
        }
        
        logger.info(f"Email logged: {log_entry}")
        
        # In production, this would store to database or audit system
    
    async def send_batch_emails(
        self,
        email_batch: List[Dict[str, Any]]
    ) -> Dict[str, bool]:
        """
        Send multiple emails in batch
        
        Args:
            email_batch: List of email dictionaries with keys: to_email, subject, body, etc.
            
        Returns:
            Dict mapping email addresses to success status
        """
        
        results = {}
        
        for email_data in email_batch:
            success = await self.send_email(
                to_email=email_data.get("to_email"),
                subject=email_data.get("subject", ""),
                body=email_data.get("body", ""),
                email_type=EmailType(email_data.get("email_type", EmailType.NOTIFICATION.value)),
                attachments=email_data.get("attachments"),
                metadata=email_data.get("metadata")
            )
            
            results[email_data.get("to_email")] = success
            
            # Small delay between emails to avoid rate limiting
            await asyncio.sleep(0.5)
        
        return results
    
    async def _send_email_testing_mode(
        self,
        to_email: str,
        subject: str,
        body: str,
        email_type: EmailType,
        attachments: List[str] = None,
        metadata: Dict[str, Any] = None
    ) -> bool:
        """Handle email sending in testing mode"""
        
        logger.info(f"[TESTING MODE] Email would be sent to {to_email}")
        logger.info(f"[TESTING MODE] Subject: {subject}")
        logger.info(f"[TESTING MODE] Body length: {len(body)} characters")
        
        # Log the email for testing purposes
        await self._log_outbound_email(
            to_email=to_email,
            subject=subject,
            body=body,
            email_type=email_type,
            metadata=metadata
        )
        
        # Generate simulated customer response if enabled
        if self.simulate_responses and self.email_simulator:
            await self._generate_simulated_response(
                to_email, subject, body, email_type, metadata
            )
        
        return True
    
    async def _generate_simulated_response(
        self,
        to_email: str,
        subject: str,
        body: str,
        email_type: EmailType,
        metadata: Dict[str, Any] = None
    ):
        """Generate a simulated customer response for testing"""
        
        try:
            # Build workflow context from metadata
            workflow_context = {
                "process": "kyc_onboarding",
                "stage": "document_collection",
                "original_subject": subject,
                "email_type": email_type.value
            }
            
            if metadata:
                workflow_context.update(metadata.get("workflow_context", {}))
            
            # Default to cooperative customer for testing
            response_scenario = ResponseScenario.COOPERATIVE
            
            # Generate customer response
            customer_response = await self.email_simulator.generate_response(
                agent_email=body,
                workflow_context=workflow_context,
                response_scenario=response_scenario,
                customer_profile=metadata.get("customer_profile") if metadata else None
            )
            
            logger.info(f"[SIMULATED RESPONSE] Generated response from {to_email}")
            logger.info(f"[SIMULATED RESPONSE] Subject: {customer_response.subject}")
            logger.info(f"[SIMULATED RESPONSE] Response time: {customer_response.response_time_hours} hours")
            logger.info(f"[SIMULATED RESPONSE] Scenario: {customer_response.scenario}")
            logger.info(f"[SIMULATED RESPONSE] Body preview: {customer_response.body[:200]}...")
            
        except Exception as e:
            logger.error(f"Failed to generate simulated response: {e}")
    
    def is_configured(self) -> bool:
        """Check if Gmail service is properly configured"""
        return bool(self.email and self.password) or self.testing_mode

# Factory function for easy import
def create_gmail_service() -> GmailService:
    """Factory function to create Gmail service instance"""
    return GmailService()