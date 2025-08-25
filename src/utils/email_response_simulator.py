"""
Generic Email Response Simulator

This utility simulates customer email responses using LLM.
It accepts agent email content and workflow context, then generates
realistic customer responses for testing purposes.

Usage:
    simulator = EmailResponseSimulator()
    response = await simulator.generate_response(
        agent_email="We need your passport...",
        workflow_context={"process": "account_opening", "customer_type": "individual"}
    )
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass

try:
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import SystemMessage, HumanMessage
except ImportError:
    ChatAnthropic = None
    SystemMessage = HumanMessage = None

logger = logging.getLogger(__name__)

@dataclass
class CustomerResponse:
    """Generated customer email response"""
    subject: str
    body: str
    response_time_hours: int
    metadata: Dict[str, Any]

class EmailResponseSimulator:
    """Generic email response simulator using LLM"""
    
    def __init__(self):
        if ChatAnthropic:
            self.llm = ChatAnthropic(
                model="claude-sonnet-4-20250514",
                temperature=0.7,
                max_tokens=1000
            )
        else:
            self.llm = None
            logger.warning("LLM not available")
    
    async def generate_response(
        self,
        agent_email: str,
        workflow_context: Dict[str, Any]
    ) -> CustomerResponse:
        """
        Generate a customer email response
        
        Args:
            agent_email: The email content sent by the agent
            workflow_context: Context about the workflow/process
            
        Returns:
            CustomerResponse with subject, body, and metadata
        """
        
        if not self.llm:
            logger.error("LLM not available for email response generation")
            return None
            
        return await self._generate_llm_response(agent_email, workflow_context)
    
    async def _generate_llm_response(
        self,
        agent_email: str,
        workflow_context: Dict[str, Any]
    ) -> CustomerResponse:
        """Generate response using LLM"""
        
        system_prompt = """You are simulating a customer email response to a business email.

Write a realistic email response that a typical customer would send. Include:
1. A relevant subject line (if replying, start with "Re:")
2. A natural email body with appropriate tone
3. Keep it concise but realistic
4. Be helpful and cooperative

Write only the email content, no additional commentary."""

        human_prompt = f"""Agent Email Received:
Subject: {workflow_context.get('original_subject', 'Information Request')}

{agent_email}

---

Please write the customer's email response."""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            email_content = response.content.strip()
            
            # Parse subject and body
            subject, body = self._parse_email_content(email_content, workflow_context)
            
            return CustomerResponse(
                subject=subject,
                body=body,
                response_time_hours=4,  # Simple fixed response time
                metadata={
                    "generated_by": "llm",
                    "workflow_context": workflow_context,
                    "generation_timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"LLM response generation failed: {e}")
            return None
    
    def _parse_email_content(self, email_content: str, workflow_context: Dict[str, Any]) -> tuple:
        """Parse LLM generated email into subject and body"""
        
        lines = email_content.strip().split('\n')
        
        # Look for subject line
        subject = workflow_context.get('original_subject', 'Information Request')
        body = email_content
        
        for i, line in enumerate(lines):
            if line.lower().startswith('subject:'):
                subject = line[8:].strip()
                body = '\n'.join(lines[i+1:]).strip()
                break
            elif line.lower().startswith('re:'):
                subject = line.strip()
                body = '\n'.join(lines[i+1:]).strip()
                break
        
        # Add "Re:" if not already present
        if not subject.lower().startswith('re:') and workflow_context.get('original_subject'):
            subject = f"Re: {workflow_context.get('original_subject', 'Information Request')}"
        
        return subject, body

# Factory function for easy import
def create_email_response_simulator() -> EmailResponseSimulator:
    """Factory function to create email response simulator"""
    return EmailResponseSimulator()