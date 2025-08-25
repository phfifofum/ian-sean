"""
Generic Email Response Simulator

This utility simulates customer email responses using LLM.
It accepts agent email content and workflow context, then generates
realistic customer responses for testing purposes.

Usage:
    simulator = EmailResponseSimulator()
    response = await simulator.generate_response(
        agent_email="We need your passport...",
        workflow_context={"process": "account_opening", "customer_type": "individual"},
        response_scenario="cooperative"
    )
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
from dataclasses import dataclass
import random

try:
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import SystemMessage, HumanMessage
except ImportError:
    ChatAnthropic = None
    SystemMessage = HumanMessage = None

logger = logging.getLogger(__name__)

class ResponseScenario(str, Enum):
    """Different customer response scenarios"""
    COOPERATIVE = "cooperative"
    CONFUSED = "confused"
    FRUSTRATED = "frustrated"
    EVASIVE = "evasive"
    COMPLIANT = "compliant"
    DELAYED = "delayed"
    QUESTIONING = "questioning"
    WITHDRAWN = "withdrawn"

@dataclass
class CustomerResponse:
    """Generated customer email response"""
    subject: str
    body: str
    scenario: ResponseScenario
    response_time_hours: int
    metadata: Dict[str, Any]

class EmailResponseSimulator:
    """Generic email response simulator using LLM"""
    
    def __init__(self):
        if ChatAnthropic:
            self.llm = ChatAnthropic(
                model="claude-sonnet-4-20250514",
                temperature=0.7,  # Higher temperature for more varied responses
                max_tokens=1000
            )
        else:
            self.llm = None
            logger.warning("LLM not available - using mock responses")
    
    async def generate_response(
        self,
        agent_email: str,
        workflow_context: Dict[str, Any],
        response_scenario: ResponseScenario = ResponseScenario.COOPERATIVE,
        customer_profile: Dict[str, Any] = None
    ) -> CustomerResponse:
        """
        Generate a customer email response
        
        Args:
            agent_email: The email content sent by the agent
            workflow_context: Context about the workflow/process
            response_scenario: Type of response to simulate
            customer_profile: Optional customer characteristics
            
        Returns:
            CustomerResponse with subject, body, and metadata
        """
        
        try:
            if self.llm:
                response = await self._generate_llm_response(
                    agent_email, 
                    workflow_context, 
                    response_scenario, 
                    customer_profile or {}
                )
            else:
                response = self._generate_mock_response(
                    agent_email, 
                    response_scenario
                )
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate customer response: {e}")
            return self._generate_fallback_response(response_scenario)
    
    async def _generate_llm_response(
        self,
        agent_email: str,
        workflow_context: Dict[str, Any],
        response_scenario: ResponseScenario,
        customer_profile: Dict[str, Any]
    ) -> CustomerResponse:
        """Generate response using LLM"""
        
        # Create scenario-specific system prompt
        scenario_prompts = {
            ResponseScenario.COOPERATIVE: "You are a helpful customer who wants to comply with requests but may need some guidance.",
            ResponseScenario.CONFUSED: "You are a customer who is confused by technical terms and needs simple explanations.",
            ResponseScenario.FRUSTRATED: "You are a customer who is frustrated with the process and finds it bureaucratic.",
            ResponseScenario.EVASIVE: "You are a customer who tries to avoid providing direct answers or required information.",
            ResponseScenario.COMPLIANT: "You are a highly professional customer who provides all requested information clearly.",
            ResponseScenario.DELAYED: "You are a busy customer who needs more time and asks for deadline extensions.",
            ResponseScenario.QUESTIONING: "You are a cautious customer who questions why information is needed.",
            ResponseScenario.WITHDRAWN: "You are a customer who is having second thoughts about the process."
        }
        
        system_prompt = f"""You are simulating a customer email response.
        
Customer Scenario: {scenario_prompts.get(response_scenario, "Standard customer response")}

Customer Profile:
- Type: {customer_profile.get('customer_type', 'individual')}
- Background: {customer_profile.get('background', 'general public')}

Workflow Context:
- Process: {workflow_context.get('process', 'general')}
- Stage: {workflow_context.get('stage', 'unknown')}
- Requirements: {workflow_context.get('requirements', [])}

Write a realistic email response that a customer would send. Include:
1. A relevant subject line (if replying, start with "Re:")
2. A natural email body with appropriate tone
3. Keep it concise but realistic
4. Show the customer's personality based on the scenario

Write only the email content, no additional commentary."""

        human_prompt = f"""Agent Email Received:
Subject: {workflow_context.get('original_subject', 'Information Request')}

{agent_email}

---

Please write the customer's email response based on the scenario and context provided."""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            email_content = response.content.strip()
            
            # Parse subject and body
            subject, body = self._parse_email_content(email_content, workflow_context)
            
            # Determine response time based on scenario
            response_time = self._calculate_response_time(response_scenario)
            
            return CustomerResponse(
                subject=subject,
                body=body,
                scenario=response_scenario,
                response_time_hours=response_time,
                metadata={
                    "generated_by": "llm",
                    "workflow_context": workflow_context,
                    "customer_profile": customer_profile,
                    "generation_timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"LLM response generation failed: {e}")
            return self._generate_mock_response(agent_email, response_scenario)
    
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
    
    def _calculate_response_time(self, scenario: ResponseScenario) -> int:
        """Calculate realistic response time in hours"""
        
        base_times = {
            ResponseScenario.COOPERATIVE: (2, 24),      # 2-24 hours
            ResponseScenario.CONFUSED: (4, 48),         # 4-48 hours  
            ResponseScenario.FRUSTRATED: (1, 8),        # 1-8 hours (quick angry response)
            ResponseScenario.EVASIVE: (12, 72),         # 12-72 hours
            ResponseScenario.COMPLIANT: (1, 12),        # 1-12 hours
            ResponseScenario.DELAYED: (48, 168),        # 2-7 days
            ResponseScenario.QUESTIONING: (6, 36),      # 6-36 hours
            ResponseScenario.WITHDRAWN: (24, 96)        # 1-4 days
        }
        
        min_hours, max_hours = base_times.get(scenario, (4, 24))
        return random.randint(min_hours, max_hours)
    
    def _generate_mock_response(
        self,
        agent_email: str,
        response_scenario: ResponseScenario
    ) -> CustomerResponse:
        """Generate mock response when LLM is not available"""
        
        mock_responses = {
            ResponseScenario.COOPERATIVE: {
                "subject": "Re: Information Request",
                "body": "Thank you for your email. I understand you need additional documentation. I will gather the required documents and send them to you by the end of the week. Please let me know if you need anything else."
            },
            ResponseScenario.CONFUSED: {
                "subject": "Re: Information Request - Need Clarification",
                "body": "Hi, I received your email but I'm not sure what exactly you're asking for. Could you please explain in simpler terms what documents I need to provide? I want to help but I'm a bit confused by all the technical requirements."
            },
            ResponseScenario.FRUSTRATED: {
                "subject": "Re: Information Request - This is getting ridiculous",
                "body": "I've already provided so much information and now you're asking for more? This process is taking forever and I'm starting to wonder if it's worth it. How much more documentation do you possibly need?"
            },
            ResponseScenario.EVASIVE: {
                "subject": "Re: Information Request",
                "body": "I received your message. I'm quite busy at the moment with other matters. I'll see what I can do about getting you some information when I have time."
            },
            ResponseScenario.COMPLIANT: {
                "subject": "Re: Information Request - Documents Provided",
                "body": "Dear Team,\n\nThank you for your email. I have attached all the requested documents as per your requirements. Please find enclosed my passport copy, proof of address, and bank statements as requested.\n\nBest regards"
            }
        }
        
        response_data = mock_responses.get(response_scenario, mock_responses[ResponseScenario.COOPERATIVE])
        
        return CustomerResponse(
            subject=response_data["subject"],
            body=response_data["body"],
            scenario=response_scenario,
            response_time_hours=self._calculate_response_time(response_scenario),
            metadata={
                "generated_by": "mock",
                "generation_timestamp": datetime.now().isoformat()
            }
        )
    
    def _generate_fallback_response(self, scenario: ResponseScenario) -> CustomerResponse:
        """Generate fallback response when everything fails"""
        
        return CustomerResponse(
            subject="Re: Your Request",
            body="Thank you for your email. I will review your request and get back to you soon.",
            scenario=scenario,
            response_time_hours=24,
            metadata={
                "generated_by": "fallback",
                "generation_timestamp": datetime.now().isoformat()
            }
        )
    
    async def generate_multiple_responses(
        self,
        agent_email: str,
        workflow_context: Dict[str, Any],
        scenarios: List[ResponseScenario] = None,
        customer_profile: Dict[str, Any] = None
    ) -> List[CustomerResponse]:
        """Generate multiple different customer responses for testing"""
        
        if not scenarios:
            scenarios = [
                ResponseScenario.COOPERATIVE,
                ResponseScenario.CONFUSED,
                ResponseScenario.FRUSTRATED
            ]
        
        responses = []
        
        for scenario in scenarios:
            response = await self.generate_response(
                agent_email=agent_email,
                workflow_context=workflow_context,
                response_scenario=scenario,
                customer_profile=customer_profile
            )
            responses.append(response)
        
        return responses

# Factory function for easy import
def create_email_response_simulator() -> EmailResponseSimulator:
    """Factory function to create email response simulator"""
    return EmailResponseSimulator()