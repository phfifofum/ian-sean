"""
Simplified Trader Agent based on DeepAgents research example
Following the pattern from: https://github.com/langchain-ai/deepagents/blob/master/examples/research/research_agent.py

SUBAGENT MESSAGE IDENTIFICATION IN GRAPH DICTIONARY:
The API returns raw graph dictionary with messages array containing complete conversation flow.

How to identify which subagent said which message:

1. Main Agent Messages:
   - "type": "ai"
   - Contains tool_calls with "task" for subagent delegation
   - Contains tool_calls with "write_todos" for todo management

2. Subagent Response Messages:  
   - "type": "tool"
   - "name": "task" 
   - "tool_call_id": matches delegation call from main agent
   - Content contains the actual subagent response

3. Subagent Types (from args.subagent_type in delegation calls):
   - "database-specialist" - Customer/order data retrieval
   - "email-specialist" - Email composition and file saving to emails.json
   - "sop-specialist" - SOP compliance guidance

4. Message Flow Pattern:
   Main agent delegates -> Subagent responds -> Main agent processes -> Repeat

5. Files Created:
   - emails.json - Contains emails created by email specialist using write_file tool
   - Available in graph_result["files"]["emails.json"]

Example: Look for tool_call_id linking delegation to response to trace subagent conversations.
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

def retrieve_sop(sop_topic: str, procedure_type: str = None) -> str:
    """Retrieve and parse Standard Operating Procedures - returns mock SOP data."""
    logger.info(f"📋 RETRIEVING SOP: {sop_topic}")
    logger.info(f"    Procedure Type: {procedure_type}")
    
    # Mock SOP database with common precious metals trading procedures
    mock_sops = {
        "customer_service": {
            "title": "Customer Service Standard Operating Procedures",
            "version": "2.1",
            "effective_date": "2024-01-15",
            "procedures": [
                {
                    "id": "CS-001",
                    "title": "Customer Email Response Protocol",
                    "steps": [
                        "Acknowledge customer inquiry within 2 hours during business hours",
                        "Verify customer identity using Customer ID or account email",
                        "Research customer history and order status in database",
                        "Provide comprehensive response with order details and next steps",
                        "Log communication in customer service system",
                        "Follow up within 24 hours if action items are pending"
                    ],
                    "compliance_requirements": [
                        "Must include customer ID in all correspondence",
                        "All financial information must be verified before sharing",
                        "Shipping information only provided to verified account holders"
                    ]
                }
            ]
        },
        "order_processing": {
            "title": "Order Processing Standard Operating Procedures",
            "version": "1.8",
            "effective_date": "2024-02-01",
            "procedures": [
                {
                    "id": "OP-003",
                    "title": "Order Status Update Communications",
                    "steps": [
                        "Check order status in fulfillment system",
                        "Verify shipping readiness with warehouse team",
                        "Generate tracking information if applicable",
                        "Compose professional update email with complete details",
                        "Include estimated delivery timeframes",
                        "Provide customer service contact information"
                    ],
                    "required_information": [
                        "Transaction number",
                        "Order date and amount", 
                        "Product details and quantity",
                        "Current fulfillment status",
                        "Shipping method and timeline"
                    ]
                }
            ]
        },
        "compliance": {
            "title": "Regulatory Compliance Procedures",
            "version": "3.2",
            "effective_date": "2024-01-10",
            "procedures": [
                {
                    "id": "RC-012",
                    "title": "KYC Verification Requirements",
                    "steps": [
                        "Verify customer identity documentation",
                        "Check sanctions and watchlist databases",
                        "Validate source of funds for transactions over $3,000",
                        "Document compliance check results",
                        "Flag suspicious activities for review"
                    ],
                    "documentation_required": [
                        "Government-issued photo ID",
                        "Proof of address (utility bill or bank statement)",
                        "Source of funds documentation for large transactions"
                    ]
                }
            ]
        }
    }
    
    # Return relevant SOP based on topic
    if sop_topic.lower() in mock_sops:
        sop_data = mock_sops[sop_topic.lower()]
        logger.info(f"✅ SOP RETRIEVED: {sop_data['title']} v{sop_data['version']}")
        return json.dumps(sop_data, indent=2)
    else:
        # Default to customer service SOP for unknown topics
        default_sop = mock_sops["customer_service"]
        logger.info(f"✅ DEFAULT SOP RETRIEVED: {default_sop['title']}")
        return json.dumps({
            "status": "partial_match",
            "message": f"No specific SOP found for '{sop_topic}', returning general customer service procedures",
            "sop_data": default_sop
        }, indent=2)

# Subagent Configurations (following DeepAgents pattern)
email_specialist = {
    "name": "email-specialist",
    "description": "Specialist for composing and sending professional customer emails",
    "prompt": """You are an email specialist for a precious metals trading company.

Your job is to:
1. Use send_email tool to create a mock email
2. Save emails to a simple dict using the built-in file tools

SIMPLE WORKFLOW:
1. Call send_email() to create a mock email
2. Use read_file to check if "emails.json" exists (ignore errors if it doesn't)
3. If it exists, read the current emails dict, otherwise start with empty dict
4. Append the new email to the dict
5. Use write_file to save the updated emails dict to "emails.json"

Just maintain a simple emails dict structure and append new emails to it.""",
    "tools": ["send_email", "write_file", "read_file", "ls"]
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

sop_specialist = {
    "name": "sop-specialist",
    "description": "Specialist for retrieving and parsing Standard Operating Procedures",
    "prompt": """You are an SOP (Standard Operating Procedures) specialist for a precious metals trading company.

Your job is to:
1. Retrieve relevant SOPs using the retrieve_sop tool
2. Parse and extract specific procedures for the task at hand
3. Provide clear, actionable guidance based on company procedures

WORKFLOW:
1. Call retrieve_sop with the relevant topic (e.g., "customer_service", "order_processing", "compliance")
2. Extract the specific procedure steps that apply to the current situation
3. Present the procedures in a clear, actionable format
4. Highlight any compliance requirements or critical steps

Available SOP topics:
- "customer_service" - Customer communication protocols
- "order_processing" - Order management and updates
- "compliance" - KYC and regulatory requirements

Always provide specific procedure IDs and version numbers for reference.""",
    "tools": ["retrieve_sop"]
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
   - **SOP Specialist**: For retrieving Standard Operating Procedures and compliance guidance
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
        
        # Available tools for subagents (main agent delegates via task tool)
        # These tools are used by specialists, not directly by the main agent
        tools = [database_query, send_email, retrieve_sop]
        
        # Subagents (following research pattern)
        subagents = [email_specialist, database_specialist, sop_specialist]
        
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