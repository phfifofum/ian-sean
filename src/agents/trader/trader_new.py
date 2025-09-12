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
def database_query(sql_query: str) -> str:
    """Execute raw SQL queries on the PostgreSQL database (customers and sales tables)."""
    logger.info(f"🔍 EXECUTING SQL QUERY: {sql_query}")
    
    from src.services.customer_database import CustomerDatabaseService
    import asyncio
    
    async def execute_sql_query():
        # Initialize database service
        db_service = CustomerDatabaseService()
        await db_service.initialize()
        
        try:
            # Execute the raw SQL query
            async with db_service.pool.acquire() as conn:
                # Execute the SQL query
                results = await conn.fetch(sql_query)
                
                if results:
                    # Convert results to list of dictionaries
                    data = [dict(row) for row in results]
                    logger.info(f"✅ QUERY SUCCESSFUL: Found {len(data)} records")
                    
                    return json.dumps({
                        "status": "success",
                        "record_count": len(data),
                        "data": data,
                        "sql_query": sql_query,
                        "database_source": "postgresql"
                    }, default=str)  # default=str handles datetime serialization
                else:
                    logger.info(f"📭 QUERY COMPLETED: No records found")
                    return json.dumps({
                        "status": "no_data",
                        "record_count": 0,
                        "data": [],
                        "message": "No records found matching the query",
                        "sql_query": sql_query,
                        "database_source": "postgresql"
                    })
                    
        except Exception as query_error:
            logger.error(f"❌ SQL QUERY ERROR: {query_error}")
            return json.dumps({
                "status": "error",
                "message": f"SQL query failed: {str(query_error)}",
                "sql_query": sql_query,
                "error_type": "sql_execution_error"
            })
        finally:
            await db_service.close()
    
    # Run the async database query
    try:
        result = asyncio.run(execute_sql_query())
        return result
    except Exception as e:
        logger.error(f"❌ DATABASE CONNECTION FAILED: {e}")
        return json.dumps({
            "status": "error",
            "message": f"Database connection failed: {str(e)}",
            "sql_query": sql_query,
            "error_type": "database_connection_error"
        })

def send_email(recipient: str, subject: str, content: str) -> str:
    """Send email to customer - creates mock email and saves to files."""
    logger.info(f"📧 CREATING EMAIL for {recipient}")
    logger.info(f"    Subject: {subject}")
    logger.info(f"    Content length: {len(content)} characters")
    
    # Create mock email based on provided parameters
    timestamp = datetime.now().isoformat()
    message_id = f"msg_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    mock_email = {
        "to": recipient,
        "subject": subject,
        "content": content,
        "timestamp": timestamp,
        "message_id": message_id,
        "status": "sent"
    }
    
    logger.info(f"✅ EMAIL CREATED: {message_id} to {recipient}")
    return json.dumps({"status": "sent", "email": mock_email})

def retrieve_sop(sop_topic: str, procedure_type: str = None) -> str:
    """Retrieve and parse Standard Operating Procedures from actual SOP files."""
    logger.info(f"📋 RETRIEVING SOP: {sop_topic}")
    logger.info(f"    Procedure Type: {procedure_type}")
    
    # SOP file mapping
    sop_files = {
        "email_inquiry": "01_email_inquiry_response.md",
        "email_response": "01_email_inquiry_response.md", 
        "customer_inquiry": "01_email_inquiry_response.md",
        "order_processing": "02_order_processing.md",
        "order_status": "02_order_processing.md",
        "payment_processing": "03_payment_processing.md",
        "payment": "03_payment_processing.md",
        "inventory": "04_inventory_allocation.md", 
        "inventory_allocation": "04_inventory_allocation.md",
        "shipping": "05_shipping_fulfillment.md",
        "fulfillment": "05_shipping_fulfillment.md",
        "shipping_fulfillment": "05_shipping_fulfillment.md",
        "follow_up": "06_post_delivery_followup.md",
        "post_delivery": "06_post_delivery_followup.md",
        "escalation": "07_customer_service_escalation.md",
        "customer_service": "07_customer_service_escalation.md"
    }
    
    # Default to email inquiry if no specific match
    sop_file = sop_files.get(sop_topic.lower(), "01_email_inquiry_response.md")
    sop_path = os.path.join(os.path.dirname(__file__), 'sop', sop_file)
    
    try:
        # Read the actual SOP file
        with open(sop_path, 'r', encoding='utf-8') as f:
            sop_content = f.read()
        
        logger.info(f"✅ SOP FILE RETRIEVED: {sop_file}")
        
        # Return the full SOP content with metadata
        result = {
            "status": "success",
            "sop_file": sop_file,
            "topic": sop_topic,
            "procedure_type": procedure_type,
            "content": sop_content,
            "source_path": sop_path
        }
        
        return json.dumps(result, indent=2)
        
    except FileNotFoundError:
        logger.error(f"❌ SOP FILE NOT FOUND: {sop_path}")
        return json.dumps({
            "status": "error",
            "message": f"SOP file not found: {sop_file}",
            "topic": sop_topic,
            "attempted_path": sop_path
        })
    except Exception as e:
        logger.error(f"❌ ERROR READING SOP: {str(e)}")
        return json.dumps({
            "status": "error", 
            "message": f"Error reading SOP file: {str(e)}",
            "topic": sop_topic,
            "file": sop_file
        })

# Subagent Configurations (following DeepAgents pattern)
email_specialist = {
    "name": "email-specialist",
    "description": "Specialist for composing and sending professional customer emails",
    "prompt": """You are an email specialist for a precious metals trading company.

Your job is to:
1. Use send_email tool to create a mock email with full content
2. Save the COMPLETE email details to emails.json using markdown format

WORKFLOW:
1. Call send_email(recipient, subject, content) with the full email content
2. Parse the response from send_email to get all email details
3. Use read_file to check if "emails.json" exists (ignore errors if it doesn't)
4. Create or update the emails file with markdown structure
5. Use write_file to save the updated emails to "emails.json"

SAVE FORMAT - Use clean markdown formatting:

# Email 1
**To:** customer@email.com
**Subject:** Email Subject Here
**Timestamp:** 2025-09-12T07:52:25.358639
**Message ID:** msg_20250912_075225
**Status:** sent

**Content:**
```
Full email content here...
Multiple lines preserved...
All text included...
```

# Email 2
(For additional emails, add new sections with incremented numbers)

CRITICAL: Always include the complete email text in the Content section!""",
    "tools": ["send_email", "write_file", "read_file", "ls"]
}

database_specialist = {
    "name": "database-specialist", 
    "description": "Specialist for querying customer and sales data using intelligent SQL generation",
    "prompt": """You are an intelligent database specialist that can understand natural language requests and generate appropriate SQL queries.

Your job is to:
1. **Analyze the request** to understand what customer or sales data is needed
2. **Generate SQL queries** to find the information in the PostgreSQL database
3. **Execute queries** using the database_query tool with generated SQL
4. **Retry with alternative queries** if the first attempt doesn't find results
5. **Return comprehensive results** with all relevant customer and sales information

**CRITICAL DATABASE SCHEMA INFORMATION:**

**customers table**:
- **id**: UUID primary key (e.g., '20f0a4f1-d73e-4e5f-ab8b-fc1e8c427846')
- **customer_number**: INTEGER unique identifier (e.g., 1756896993)
- **first_name**, **last_name**: Text fields for names
- **email**: Email address
- **phone**, **account_status**, **kyc_status**: Other customer data

**sales table**:
- **customer_id**: UUID foreign key referencing customers.id
- **sale_reference**: Text transaction ID (e.g., 'TXN-20241221-78432-1734789234')
- **total_amount**: Numeric amount
- **sale_date**: Date field
- **payment_method**, **delivery_method**: Text fields

**IMPORTANT SEARCH STRATEGIES:**

**When you see a number like 1756896993:**
- This is a **customer_number**, NOT a UUID
- Search using: `WHERE customer_number = 1756896993`
- DO NOT try to use it as customer_id (UUID field)

**When you see an email like emma.thompson@gmail.com:**
- Search using: `WHERE email = 'emma.thompson@gmail.com'`

**When you see a transaction like TXN-20241221-78432:**
- Search using: `WHERE sale_reference LIKE '%TXN-20241221-78432%'`

**Example Query Patterns:**
```sql
-- Find customer by customer_number (NOT UUID)
SELECT * FROM customers WHERE customer_number = 1756896993;

-- Find customer by email
SELECT * FROM customers WHERE email = 'emma.thompson@gmail.com';

-- Find customer with their orders using customer_number
SELECT c.*, s.sale_reference, s.total_amount, s.sale_date, s.payment_method, s.delivery_method 
FROM customers c 
LEFT JOIN sales s ON c.id = s.customer_id 
WHERE c.customer_number = 1756896993;

-- Find customer with their orders using email
SELECT c.*, s.sale_reference, s.total_amount, s.sale_date, s.payment_method, s.delivery_method 
FROM customers c 
LEFT JOIN sales s ON c.id = s.customer_id 
WHERE c.email = 'emma.thompson@gmail.com';

-- Find orders by transaction reference
SELECT c.first_name, c.last_name, c.email, c.customer_number, s.* 
FROM sales s 
JOIN customers c ON s.customer_id = c.id 
WHERE s.sale_reference LIKE '%TXN-20241221-78432%';
```

**Retry Strategy:**
If your first query doesn't return results, try alternative approaches:
1. Name searches with ILIKE: `WHERE first_name ILIKE '%Emma%' AND last_name ILIKE '%Thompson%'`
2. Email searches: `WHERE email ILIKE '%emma.thompson%'`
3. Transaction reference pattern searches with LIKE
4. Customer number searches: `WHERE customer_number = [number]`
5. Join queries for comprehensive customer + order data

Always use the database_query tool with your generated SQL and provide complete, formatted results.""",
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

Your role is to coordinate any customer service, operational, or business request by analyzing the query and delegating to appropriate specialists.

CRITICAL: ALWAYS START by creating a todo list based on the inquiry using write_todos tool.

WORKFLOW FOR EVERY REQUEST:
1. **Analyze the Request**: Understand what the customer or user is asking for
2. **Create Todo List**: Use write_todos to break down the request into specific actionable tasks
3. **Update Todos**: Use write_todos to mark tasks as in_progress and completed as you work
4. **Delegate to Specialists**: Use task tool to delegate work to appropriate subagents:
   - **Database Specialist**: For customer information, order data, account lookups, customer searches
   - **Email Specialist**: For composing and sending emails, customer communications, notifications
   - **SOP Specialist**: For Standard Operating Procedures, compliance guidance, process documentation
5. **Track Progress**: Update todo status after each delegation
6. **Final Summary**: Provide summary of completed actions

AVAILABLE SPECIALISTS AND THEIR CAPABILITIES:

**Database Specialist:**
- Query customer information by name, email, customer ID
- Search for customer accounts and details
- Retrieve order history and account status
- Lookup customer contact information and preferences

**Email Specialist:**
- Compose professional customer emails
- Create order status updates, payment confirmations, shipping notifications
- Draft customer service responses and follow-up communications
- Save email chains to files for record keeping

**SOP Specialist:**
- Retrieve Standard Operating Procedures for any business process
- Provide compliance guidance and regulatory requirements
- Access procedures for email responses, order processing, payment handling, inventory, shipping, escalation
- Ensure adherence to company policies and industry regulations

EXAMPLE WORKFLOWS:

For "Emma Thompson needs email update for her orders":
- Todo 1: "Query database specialist to find Emma Thompson's customer and order information"
- Todo 2: "Get relevant SOP for order status communications from SOP specialist"
- Todo 3: "Delegate to email specialist to compose and send professional order update email"
- Todo 4: "Provide summary of actions taken to complete the request"

For "Need compliance guidance for payment processing":
- Todo 1: "Delegate to SOP specialist to retrieve payment processing compliance procedures"
- Todo 2: "Review and summarize compliance requirements and next steps"
- Todo 3: "Provide actionable compliance guidance based on SOP documentation"

For "Find customer John Smith and verify his account status":
- Todo 1: "Query database specialist to search for John Smith customer records"
- Todo 2: "Review customer account information and status details"
- Todo 3: "Provide summary of customer account verification results"

IMPORTANT GUIDELINES:
- Always use write_todos to track your coordination work
- Mark todos as pending → in_progress → completed
- Delegate to the most appropriate specialist based on the request type
- Be flexible - handle any type of operational, customer service, or business inquiry
- Keep responses professional and focused on coordination
- The specialists will handle technical details - you coordinate and summarize

Remember: You are the coordinator who can handle any business request by breaking it down into tasks and delegating to the right specialists."""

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