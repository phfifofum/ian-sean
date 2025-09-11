"""
Simplified Trader Agent based on DeepAgents research example
Following the pattern from: https://github.com/langchain-ai/deepagents/blob/master/examples/research/research_agent.py
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from deepagents import create_deep_agent

# Import real services
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from src.services.customer_database import CustomerDatabaseService
from src.utils.gmail_service import GmailService

logger = logging.getLogger(__name__)

# Tool Definitions (following DeepAgents pattern)
def database_query(query_description: str, customer_id: str = None) -> str:
    """Query customer database for information - returns mock data for Emma Thompson."""
    logger.info(f"🔍 DATABASE QUERY: {query_description}")
    logger.info(f"    Customer ID: {customer_id}")
    
    # Always return Emma Thompson data for this test
    if "emma thompson" in query_description.lower() or not customer_id:
        mock_customer_data = {
            "status": "success",
            "customer": {
                "customer_id": "1756896993",
                "name": "Emma Thompson", 
                "email": "emma.thompson@email.com",
                "phone": "+1-555-0123",
                "account_status": "active",
                "kyc_status": "approved"
            },
            "orders": [
                {
                    "transaction_number": "TXN-2024-001",
                    "order_date": "2024-12-15",
                    "total_amount": 1500.0,
                    "status": "completed",
                    "products": [
                        {"item": "1oz Gold American Eagle", "quantity": 1, "price": 1500.0}
                    ],
                    "shipping_status": "ready_to_ship"
                }
            ],
            "contact_info": {
                "email": "emma.thompson@email.com",
                "preferred_contact": "email"
            }
        }
        logger.info(f"✅ FOUND EMMA THOMPSON DATA: {mock_customer_data['customer']['customer_id']}")
        return json.dumps(mock_customer_data)
    else:
        return json.dumps({"status": "no_data", "message": "Customer not found"})

def send_email(recipient: str, subject: str, content: str) -> str:
    """Send email to customer - creates mock email chain and saves to files."""
    logger.info(f"📧 CREATING MOCK EMAIL for {recipient}")
    
    # Simple mock email
    timestamp = datetime.now().isoformat()
    message_id = f"msg_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    mock_email = {
        "to": "emma.thompson@email.com",
        "subject": "Order Status Update",
        "content": "Dear Emma, Your order TXN-2024-001 for $1,500 is ready to ship.",
        "timestamp": timestamp,
        "message_id": message_id,
        "status": "sent"
    }
    
    logger.info(f"✅ MOCK EMAIL CREATED: {message_id}")
    return json.dumps({"status": "sent", "email": mock_email})

# Subagent Configurations (following DeepAgents pattern)
email_specialist = {
    "name": "email-specialist",
    "description": "Specialist for composing and sending professional customer emails",
    "prompt": """You are an email specialist for a precious metals trading company.

Your job is to:
1. Use send_email tool to create a mock email
2. Save the email to files using write_file

WORKFLOW:
1. Call send_email("emma.thompson@email.com", "Order Update", "Your order details...")
2. Save the email result to "communications_sent.json" using write_file
3. Use ls to verify the file was saved

That's it - just create a mock email and save it to a file.""",
    "tools": ["send_email", "write_file"]
}

database_specialist = {
    "name": "database-specialist", 
    "description": "Specialist for querying customer and order information",
    "prompt": """You are a database specialist for customer service.

Use the database_query tool to find customer information and order details.
Always provide complete information from your queries.

For any search involving "Emma Thompson", use the database_query tool which will return her mock data.""",
    "tools": ["database_query"]
}

# Main Agent Instructions
main_instructions = """You are David, an operations manager for a precious metals trading company.

Your role is to coordinate customer service requests by delegating to specialists.

CRITICAL: ALWAYS START by creating a todo list based on the customer inquiry using write_todos tool.

WORKFLOW FOR EVERY REQUEST:
1. **Create Todo List**: Use write_todos to break down the customer request into specific tasks
2. **Update Todos**: Use write_todos to mark tasks as in_progress and completed as you work
3. **Delegate to Specialists**: Use task tool to delegate work to subagents:
   - **Database Specialist**: For customer and order information lookup
   - **Email Specialist**: For composing and sending emails to customers
4. **Track Progress**: Update todo status after each delegation
5. **Final Summary**: Provide summary of completed actions

EXAMPLE TODO PATTERNS:
For "Emma Thompson needs email update for her orders":
- Todo 1: "Query database specialist to find Emma Thompson's customer and order information"
- Todo 2: "Delegate to email specialist to compose and send professional email update"
- Todo 3: "Provide summary of actions taken to complete the request"

IMPORTANT: 
- The email specialist will handle saving email data to files automatically
- Always use write_todos to track your coordination work
- Mark todos as pending → in_progress → completed
- Keep responses professional and focused on coordination

Remember: You are the coordinator - create todos, delegate work, track progress, summarize results."""

class SimpleTraderAgent:
    """Simplified trader agent following DeepAgents research pattern"""
    
    def __init__(self):
        """Initialize the agent"""
        logger.info("🤖 Initializing Simple Trader Agent")
        self.agent = None
    
    def create_agent(self):
        """Create the DeepAgent following research example pattern"""
        logger.info("🤖 Creating DeepAgent with subagents...")
        
        # Available tools for the main agent (following research pattern)
        tools = [database_query, send_email]
        
        # Subagents (following research pattern)
        subagents = [email_specialist, database_specialist]
        
        # Create agent (following research pattern)
        agent = create_deep_agent(
            tools=tools,
            instructions=main_instructions,
            subagents=subagents,
            model="claude-sonnet-4-20250514"
        ).with_config({"recursion_limit": 1000})
        
        self.agent = agent
        logger.info("✅ DeepAgent created successfully")
        return agent
    
    def invoke(self, messages: Dict) -> Dict:
        """Invoke the agent with messages"""
        if not self.agent:
            self.agent = self.create_agent()
        
        logger.info(f"🚀 Invoking agent with messages: {messages}")
        result = self.agent.invoke(messages)
        logger.info(f"✅ Agent completed with result type: {type(result)}")
        
        return result

def TraderAgent():
    """Factory function to create a simple trader agent"""
    agent = SimpleTraderAgent()
    return agent.create_agent()