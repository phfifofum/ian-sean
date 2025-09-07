# Trader Deep Agent Architecture

**Document ID**: trader-deep-agent-arch  
**Version**: 1.0  
**Last Updated**: 2025-09-07  
**Department**: AI Agent Systems  

## Overview

This document outlines the architecture for a configurable Trader Deep Agent system following LangChain's Deep Agents patterns. The system is designed to be completely non-hardcoded, capable of dynamic planning, SOP consumption, and sub-agent orchestration for bullion trading customer service automation.

## Core Architecture Principles

### 1. Deep Agents Pattern Implementation
- **Built-in Planning Tools**: Native `write_todos` for systematic workflow execution
- **File System Persistence**: Read/Write/Edit operations for SOP consumption, context storage, and audit trails
- **Dynamic Sub-Agent Spawning**: Claude autonomously determines and creates specialized agents
- **Iterative Quality Assurance**: Research → Draft → Critique → Revise cycles until quality standards met
- **Context Engineering**: Write, Select, Compress, Isolate Context strategies with file-based persistence

### 2. Configuration-Driven Design
- **No Hardcoded Logic**: All business rules, workflows, and responses driven by configuration
- **Dynamic SOP Loading**: Runtime interpretation of Standard Operating Procedures into actionable todos
- **Adaptive Subagent Creation**: Claude analyzes complexity and spawns appropriate specialists
- **High Recursion Limits**: Complex customer service scenarios require deep iterative workflows (.with_config({"recursion_limit": 1000}))

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        TRADER DEEP AGENT SYSTEM                            │
│                  LangChain DeepAgents Implementation                       │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                           TRIGGER SYSTEM                                   │
│                        (Event-Driven Activation)                           │
│                                                                             │
│  ┌─ Email Triggers          ┌─ Database Triggers     ┌─ System Triggers     │
│  │  ├─ New inquiry          │  ├─ Order created      │  ├─ Schedule jobs    │
│  │  ├─ Payment received     │  ├─ Payment confirmed  │  ├─ Error alerts     │
│  │  ├─ Delivery confirmed   │  ├─ KYC status change  │  ├─ Threshold alerts │
│  │  └─ Complaint received   │  └─ Inventory update   │  └─ Compliance check │
│  │                          │                       │                      │
│  └─ Webhook integrations    └─ Database watchers    └─ Cron schedulers     │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                     LAYER 1: MASTER ORCHESTRATOR                           │
│              create_deep_agent(tools, instructions, subagents)             │
│                                                                             │
│  🧠 Built-in Deep Agent Capabilities:                                       │
│  ├─ write_todos: Systematic workflow planning with quality checkpoints    │
│  ├─ write_file: Customer context persistence and SOP caching              │
│  ├─ read_file: SOP consumption and customer history loading               │
│  ├─ ls: File system navigation for session and configuration discovery    │
│  └─ edit_file: Iterative document refinement and workflow updates         │
│                                                                             │
│  📋 Master Agent Instructions (System Prompt):                             │
│  """                                                                        │
│  You are a Trader Deep Agent for bullion customer service automation.      │
│                                                                             │
│  CORE WORKFLOW:                                                             │
│  1. Use write_todos to create systematic workflow plans                     │
│  2. Use read_file to consume relevant SOPs from /sop/ directory            │
│  3. Use write_file to persist customer context and session state           │
│  4. Spawn specialized subagents only when complexity justifies overhead    │
│  5. Use edit_file for iterative refinement: draft → critique → improve     │
│                                                                             │
│  QUALITY ASSURANCE:                                                         │
│  - Every customer communication goes through critique cycles                │
│  - Professional standards verified before sending                          │
│  - Escalation triggers automatically detected and acted upon               │
│                                                                             │
│  SUBAGENT SPAWNING DECISION LOGIC:                                          │
│  - Simple inquiries: Handle directly with built-in tools                   │
│  - Large orders ($25k+): Spawn escalation-specialist                       │
│  - Multiple simultaneous customers: Spawn context-isolated specialists     │
│  - Technical analysis needed: Spawn market-research-specialist             │
│  - KYC verification needed: Check customer KYC status before processing    │
│  """                                                                        │
│                                                                             │
│  🔧 Custom Tools (Trader-Specific):                                         │
│  ├─ database_query: Customer/order/inventory database access               │
│  ├─ send_email: Professional email composition and delivery                │
│  ├─ market_data: Real-time precious metals pricing and news                │
│  ├─ kyc_check: Customer KYC status verification                            │
│  ├─ inventory_allocate: Product reservation and fulfillment                │
│  └─ escalation_notify: Management alerts and human handoff                 │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                    LAYER 2: DYNAMIC SUBAGENT ECOSYSTEM                     │
│                     (Specialized Context Quarantine)                       │
│                                                                             │
│  🎯 Dynamic Subagent Creation Pattern:                                      │
│  The master agent dynamically determines and spawns whatever subagents     │
│  are needed for the current task based on trigger context and SOPs.        │
│                                                                             │
│  💡 Available Subagent Templates (Spawned as Needed):                       │
│                                                                             │
│  database_agent = {                                                         │
│      "name": "database-specialist",                                         │
│      "description": "Customer data and transaction specialist",             │
│      "prompt": "Focus on accurate database queries and customer analysis.   │
│                Follow data privacy protocols. Provide transaction history,  │
│                KYC status, and risk assessments.",                          │
│      "tools": ["database_query", "compliance_check"]                       │
│  }                                                                          │
│                                                                             │
│  email_agent = {                                                            │
│      "name": "email-specialist",                                            │
│      "description": "Professional email composition and communication",     │
│      "prompt": "Compose professional, compliant emails following SOP       │
│                templates. Maintain consistent brand voice. Handle           │
│                escalation detection and multi-threaded conversations.",     │
│      "tools": ["send_email", "read_file", "escalation_notify"]             │
│  }                                                                          │
│                                                                             │
│  market_agent = {                                                           │
│      "name": "market-research-specialist",                                  │
│      "description": "Real-time market analysis and pricing intelligence",  │
│      "prompt": "Provide current precious metals market insights. Analyze   │
│                trends, correlate news events, and offer pricing context.   │
│                Focus on customer education, not investment advice.",        │
│      "tools": ["market_data", "read_file"]                                 │
│  }                                                                          │
│                                                                             │
│  kyc_agent = {                                                              │
│      "name": "kyc-specialist",                                              │
│      "description": "Customer KYC status verification specialist",         │
│      "prompt": "Verify customer KYC status before order processing.        │
│                Check if customer has passed KYC verification.              │
│                Simple pass/fail check only.",                             │
│      "tools": ["kyc_check", "database_query"]                             │
│  }                                                                          │
│                                                                             │
│  fulfillment_agent = {                                                      │
│      "name": "fulfillment-specialist",                                      │
│      "description": "Inventory and shipping operations specialist",        │
│      "prompt": "Handle product allocation, shipping coordination, and       │
│                delivery tracking. Ensure quality control and customer       │
│                satisfaction throughout fulfillment process.",               │
│      "tools": ["inventory_allocate", "send_email", "database_query"]       │
│  }                                                                          │
│                                                                             │
│  escalation_agent = {                                                       │
│      "name": "escalation-specialist",                                       │
│      "description": "Crisis management and human handoff coordinator",     │
│      "prompt": "Handle sensitive situations requiring immediate attention.  │
│                Classify severity, coordinate human handoffs, and manage     │
│                crisis communications following SOP-07 procedures.",         │
│      "tools": ["escalation_notify", "send_email", "read_file"]             │
│  }                                                                          │
│                                                                             │
│  🔄 Dynamic Subagent Selection Logic:                                       │
│  ├─ Email inquiry → database_agent + market_agent + email_agent            │
│  ├─ Payment received → database_agent + kyc_agent + fulfillment_agent      │
│  ├─ Large order → database_agent + kyc_agent + escalation_agent            │
│  ├─ Legal threat → escalation_agent + email_agent                          │
│  └─ Delivery issue → fulfillment_agent + email_agent + database_agent      │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                         LAYER 3: SHARED TOOL LAYER                         │
│                       (Centralized Function Access)                        │
│                                                                             │
│  🔧 Tool Categories (Shared Across Master + Subagents):                     │
│                                                                             │
│  📋 Built-in DeepAgent Tools:                                               │
│  ├─ write_todos: Systematic workflow planning                              │
│  ├─ write_file: Context persistence and session management                 │
│  ├─ read_file: SOP consumption and customer history loading                │
│  ├─ ls: File system navigation and discovery                               │
│  └─ edit_file: Iterative document refinement                               │
│                                                                             │
│  🏢 Trader-Specific Business Tools:                                         │
│  ├─ database_query: Customer/order/inventory database access               │
│  ├─ send_email: Professional email composition and delivery                │
│  ├─ market_data: Real-time precious metals pricing and news integration    │
│  ├─ kyc_check: Customer KYC status verification (pass/fail)                │
│  ├─ inventory_allocate: Product reservation and fulfillment coordination   │
│  └─ escalation_notify: Management alerts and human handoff                 │
│                                                                             │
│  🔄 Tool Assignment Strategy:                                               │
│  ├─ Master Agent: Has access to ALL tools for comprehensive orchestration  │
│  ├─ Database Specialist: ["database_query", "kyc_check", "read_file"]      │
│  ├─ Email Specialist: ["send_email", "read_file", "edit_file", "escalation_notify"] │
│  ├─ Market Specialist: ["market_data", "read_file", "write_file"]          │
│  ├─ KYC Specialist: ["kyc_check", "database_query"]                        │
│  └─ Fulfillment Specialist: ["inventory_allocate", "send_email", "database_query"] │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                      LAYER 4: CONTEXT ENGINEERING                          │
│                    (Memory and Context Management)                         │
│                                                                             │
│  📝 Context Strategies:                                                     │
│  ├─ Write Context: Store interaction history, customer preferences         │
│  ├─ Select Context: Choose relevant SOPs, customer data, market info       │
│  ├─ Compress Context: Summarize long conversations, transaction history    │
│  └─ Isolate Context: Focus on current task while maintaining awareness     │
│                                                                             │
│  🧮 Memory Systems:                                                         │
│  ├─ Short-term: Current conversation and task context                      │
│  ├─ Working: Customer profile, active orders, recent interactions          │
│  ├─ Long-term: Customer relationship history, preferences, patterns        │
│  └─ Knowledge: SOP content, business rules, market intelligence            │
│                                                                             │
│  🔄 Context Synchronization:                                               │
│  ├─ Real-time: Customer state, inventory, market prices                    │
│  ├─ Batch: Daily summaries, trend analysis, performance metrics           │
│  └─ Event-driven: Order updates, payment confirmations, deliveries        │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
┌─────────────────────────────────▼───────────────────────────────────────────┐
│                          LAYER 5: DATA LAYER                               │
│                      (Persistent Storage Systems)                          │
│                                                                             │
│  🗄️ Database Systems:                                                       │
│  ├─ Customer Database: Profiles, transaction history, preferences, KYC status │
│  ├─ Orders Database: Order status, payment tracking, fulfillment records   │
│  ├─ Inventory Database: Product availability, pricing, allocation          │
│  └─ Sessions Database: Workflow state, todo completion, interaction logs   │
│                                                                             │
│  📁 File System Storage:                                                    │
│  ├─ /customer_sessions/{session_id}/: Individual workflow state            │
│  ├─ /sop/: Standard Operating Procedure documents                          │
│  ├─ /customers/{customer_id}/: Customer profile and history files          │
│  ├─ /templates/: Email templates and response formats                      │
│  └─ /kyc_records/: Customer KYC verification status                        │
│                                                                             │
│  🔗 External Data Sources:                                                  │
│  ├─ News Intelligence System: Market analysis and precious metals insights │
│  ├─ FRED Economic Data: Macroeconomic indicators and correlations          │
│  ├─ Live Precious Metals APIs: Real-time pricing and market data           │
│  ├─ Carrier APIs: Shipping tracking and delivery confirmation              │
│  └─ Payment Processors: Transaction verification and settlement status     │
│                                                                             │
│  💾 Data Persistence Strategy:                                              │
│  ├─ Session Files: Workflow state survives agent restarts and iterations   │
│  ├─ Customer Context: Comprehensive history available across interactions  │
│  ├─ KYC Records: Simple pass/fail verification status                      │
│  ├─ Performance Analytics: Todo completion metrics and optimization data   │
│  └─ Business Intelligence: Customer behavior patterns and service quality  │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Configuration Architecture

### 1. SOP-Driven Configuration (`/config/sop_mapping.yaml`)
```yaml
sop_workflows:
  email_inquiry:
    sop_reference: "01_email_inquiry_response"
    required_agents: ["database", "market_research", "email"]
    max_response_time: "4h"
    escalation_triggers:
      - large_order: "> $25000"
      - complex_question: "technical_analysis_required"
    
  order_processing:
    sop_reference: "02_order_processing"
    required_agents: ["database", "compliance", "email"]
    verification_steps:
      - customer_identity
      - payment_method
      - order_accuracy
```

### 2. Sub-Agent Registry (`/config/sub_agents.yaml`)
```yaml
available_agents:
  database:
    class: "DatabaseAgent"
    capabilities: ["customer_lookup", "transaction_verify", "kyc_check"]
    required_access: ["customers_db", "orders_db", "compliance_db"]
    
  email:
    class: "EmailAgent"
    capabilities: ["compose", "send", "track", "escalate"]
    templates_path: "/templates/email_responses/"
    
  market_research:
    class: "MarketResearchAgent"
    capabilities: ["pricing", "trends", "news_analysis"]
    data_sources: ["news_intelligence", "fred_api", "metals_apis"]
```

### 3. Business Rules (`/config/business_rules.yaml`)
```yaml
compliance_thresholds:
  kyc_required: 1000
  enhanced_dd_required: 10000
  reporting_threshold: 10000
  
response_times:
  standard_inquiry: "4h"
  payment_issue: "2h"
  escalation: "30m"
  
automation_limits:
  max_order_value: 25000
  require_human_review: ["legal_threats", "payment_disputes"]
```

## Dynamic Todo-Driven Planning System

### 1. Built-in Todo Planning Process
```python
# DeepAgent uses native write_todos for systematic execution
await write_todos([
    "Analyze trigger context and determine complexity level",
    "Load customer profile and interaction history from files",
    "Read relevant SOPs from /sop/ directory based on trigger type",
    "Assess whether subagent specialization is needed for quality",
    "IF complex: Spawn appropriate specialist subagents with focused todos",
    "ELSE: Execute workflow directly with built-in tools",
    "Draft customer response following SOP procedures",
    "Critique response for compliance, quality, and brand consistency", 
    "Refine response through iterative edit cycles if needed",
    "Send final communication and update customer session files",
    "Schedule follow-up actions and close workflow with audit trail"
])
```

### 2. Adaptive Todo Generation Based on Trigger Analysis
```python
# Customer inquiry example - simple workflow
simple_inquiry_todos = [
    "Load customer profile from /customers/{customer_id}/profile.json",
    "Read SOP-01 email inquiry response procedures",
    "Query current precious metals pricing via market_data tool",
    "Compose professional response with pricing and product information",
    "Review response for compliance disclaimers and brand voice",
    "Send email response within 4-hour SLA requirement",
    "Update customer interaction history and log communication"
]

# Large order example - complex workflow requiring specialists
large_order_todos = [
    "Assess order value against escalation thresholds ($25k+)",
    "Load comprehensive customer profile and transaction history",
    "Read SOP-02 order processing and SOP-07 escalation procedures", 
    "Spawn compliance-specialist with focused KYC verification todos",
    "Spawn escalation-specialist for management notification workflow",
    "Coordinate specialist results and synthesize approval recommendation",
    "Generate management review documentation with risk assessment",
    "Notify customer of enhanced processing timeline and requirements",
    "Maintain audit trail for regulatory compliance documentation"
]
```

### 3. File-Based Context Persistence Pattern
```python
# Session-based file structure for audit compliance
session_structure = {
    "/customer_sessions/{session_id}/": {
        "original_inquiry.txt": "Customer's initial request",
        "customer_profile.json": "Loaded customer context", 
        "applicable_sops.md": "Relevant procedures for this interaction",
        "workflow_todos.json": "Dynamic todo list with completion status",
        "specialist_results/": "Subagent outputs and analysis",
        "draft_communications/": "Iterative response development",
        "compliance_checks.json": "Regulatory verification records",
        "final_communication.md": "Approved customer response",
        "session_audit_trail.json": "Complete workflow documentation"
    }
}

# Built-in file operations enable persistent context
await write_file("session_todos.json", current_workflow_todos)
customer_history = await read_file(f"/customers/{customer_id}/profile.json") 
await edit_file("draft_response.md", improved_content_after_critique)
```

### 4. Iterative Quality Assurance Workflow
```python
# Research example pattern: Research → Write → Critique → Revise → Repeat
quality_assurance_todos = [
    "Draft initial customer response based on SOP procedures",
    "Write draft to /session/draft_response.md for review",
    "IF complex_response: Spawn critique-specialist for quality review",
    "Read critique results and identify improvement areas", 
    "Edit draft_response.md with quality improvements",
    "Verify compliance requirements and brand voice consistency",
    "IF quality_acceptable: Finalize response and send to customer",
    "ELSE: Repeat critique and improvement cycle until satisfied",
    "Document final approval rationale in audit trail"
]

# Subagent specialization with targeted todo lists
compliance_specialist_todos = [
    "Review draft response for regulatory compliance requirements",
    "Verify all required disclaimers are properly included",
    "Check customer communication against AML/KYC procedures", 
    "Assess escalation triggers and management notification needs",
    "Document compliance assessment in specialist_results/compliance.json"
]
```

## Integration Points

### 1. News Intelligence System Integration
- **Market Research Agent** consumes `/src/services/` news intelligence
- Real-time precious metals market analysis for customer inquiries
- Automated market update generation for customer communications

### 2. Database Integration
- **Customer Database**: Profiles, transaction history, preferences
- **Orders Database**: Order status, payment tracking, fulfillment
- **Compliance Database**: KYC status, risk scoring, audit trails
- **Inventory Database**: Product availability, pricing, allocation

### 3. Communication Channels
- **Email Integration**: SMTP/IMAP for automated email handling
- **Teams Integration**: For human escalation and management notifications
- **SMS/Webhook**: For critical alerts and confirmations

## Operational Workflow Example

### Customer Inquiry Processing Flow
1. **Trigger**: Email received from customer asking about gold coin pricing
2. **Master Agent**: Analyzes email, identifies as pricing inquiry
3. **SOP Loading**: Loads SOP-01 (Email Inquiry Response)
4. **Plan Generation**: Creates todo list with TodoWrite
   - Check customer history (Database Agent)
   - Get current gold pricing (Market Research Agent) 
   - Compose professional response (Email Agent)
   - Send response within 4-hour SLA
5. **Sub-Agent Execution**: Spawns and coordinates required agents
6. **Context Management**: Maintains conversation context for follow-up
7. **Completion**: Marks todos complete, logs interaction

### Escalation Scenario Flow
1. **Trigger**: Customer email mentions "lawyer" keyword
2. **Master Agent**: Detects escalation trigger (legal threat)
3. **SOP Loading**: Loads SOP-07 (Customer Service Escalation)
4. **Immediate Actions**: 
   - Flag as immediate escalation (Escalation Agent)
   - Notify management (Email Agent to internal team)
   - Preserve all documentation (Database Agent)
   - Send holding response to customer (Email Agent)
5. **Human Handoff**: Transfer to human supervisor with full context

## Monitoring and Analytics

### 1. Performance Metrics
- Response time adherence to SOP requirements
- Customer satisfaction scores
- Escalation rates and resolution times
- Agent utilization and effectiveness

### 2. Continuous Learning
- SOP effectiveness analysis
- Customer interaction pattern recognition
- Market correlation with inquiry types
- Automated improvement suggestions

## Security and Compliance

### 1. Data Protection
- Encrypted customer data storage
- Secure API communication
- Audit trail for all agent actions
- Role-based access control

### 2. Regulatory Compliance
- AML/KYC automated compliance checking
- Transaction reporting automation
- Risk assessment and monitoring
- Regulatory change adaptation

This architecture provides a fully configurable, SOP-driven trader agent system that can dynamically adapt to customer service scenarios while maintaining compliance with business procedures and regulatory requirements.