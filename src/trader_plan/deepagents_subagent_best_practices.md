# DeepAgents Subagent Best Practices

**Document ID**: deepagents-subagent-practices  
**Version**: 1.0  
**Last Updated**: 2025-09-07  
**Department**: AI Agent Architecture  

## Overview

This document outlines best practices for implementing dynamic subagent spawning using LangChain's DeepAgents framework, specifically for the Trader Deep Agent system. The approach emphasizes Claude's autonomous decision-making for subagent creation and task distribution.

## Core Philosophy: Agent-Driven Decision Making

### 1. Dynamic vs. Pre-Configured Subagents

**Best Practice: Let Claude Decide**
- **Dynamic Spawning**: Claude analyzes the trigger context and autonomously determines which subagents to spawn
- **Situational Awareness**: The agent evaluates complexity, required expertise, and available tools before creating subagents
- **Resource Optimization**: Only spawns subagents when the task genuinely benefits from specialization or context isolation

**Why This Works:**
```
Traditional Approach:
Trigger → Hardcoded Rules → Spawn Predefined Agents → Execute

DeepAgents Approach:  
Trigger → Claude Analysis → Dynamic Subagent Creation → Context-Aware Execution
```

### 2. Context Quarantine Benefits

**Primary Use Cases for Subagent Spawning:**

#### Complex Multi-Step Tasks
- **Example**: Customer places $50k gold order
- **Claude's Decision**: "This requires compliance verification, inventory allocation, and management approval - I'll spawn specialized agents"
- **Subagents Created**: compliance-specialist + fulfillment-specialist + escalation-specialist

#### Domain Expertise Requirements
- **Example**: Customer asks about gold/silver ratio correlation with Fed policy
- **Claude's Decision**: "This needs deep market analysis - I'll create a market research specialist"
- **Subagent Created**: market-research-specialist with focused prompt and market_data tools

#### Context Pollution Prevention
- **Example**: Processing 20 customer emails simultaneously
- **Claude's Decision**: "Each conversation needs isolated context to prevent cross-contamination"
- **Subagents Created**: Multiple email-specialist instances with customer-specific context

### 3. Built-in Deep Agent Tools Utilization

**Leverage Native Capabilities First:**

#### Planning and Organization
```python
# Claude uses built-in tools before considering subagents
await write_todos([
    "Analyze customer inquiry complexity",
    "Determine required expertise domains", 
    "Spawn appropriate specialists if needed",
    "Coordinate task execution",
    "Consolidate results and respond"
])
```

#### Configuration Management
```python
# Dynamic SOP loading and configuration
sop_content = await read_file("/sop/01_email_inquiry_response.md")
customer_context = await read_file(f"/customers/{customer_id}/profile.json")

# Decision point: Can I handle this with main context or do I need specialists?
if complexity_score > threshold:
    spawn_subagents(required_specializations)
```

## Implementation Best Practices

### 1. Subagent Template Design

**Focused Specialization Pattern:**
```python
# Good: Specific, focused subagent
compliance_specialist = {
    "name": "compliance-specialist",
    "description": "AML/KYC verification and regulatory compliance",
    "prompt": """
    You are a compliance specialist focused solely on regulatory requirements.
    Analyze customer risk profiles, verify identity documents, and ensure 
    all transactions meet AML/KYC standards. Flag suspicious activity immediately.
    Never provide investment advice - focus only on compliance verification.
    """,
    "tools": ["compliance_check", "database_query", "escalation_notify"]
}

# Avoid: Overly broad, unfocused subagent
general_helper = {
    "name": "general-helper", 
    "description": "Does everything",
    "prompt": "Help with any task",
    "tools": ["all_tools"]  # Too broad!
}
```

### 2. Decision Logic for Spawning

**Complexity Assessment Framework:**
```python
class SubagentDecisionLogic:
    def should_spawn_subagent(self, task_context):
        factors = {
            "task_complexity": self.assess_complexity(task_context),
            "domain_expertise_needed": self.check_specialization_requirements(task_context),
            "context_isolation_needed": self.evaluate_contamination_risk(task_context),
            "parallel_processing_benefit": self.assess_parallelization_value(task_context)
        }
        
        return any([
            factors["task_complexity"] > 7,  # Scale 1-10
            factors["domain_expertise_needed"],
            factors["context_isolation_needed"], 
            factors["parallel_processing_benefit"]
        ])
```

**Practical Decision Examples:**

| Scenario | Spawn Subagent? | Reasoning |
|----------|----------------|-----------|
| Simple price inquiry | No | Main agent can handle with market_data tool |
| $100k order with new customer | Yes | Needs compliance-specialist + escalation-specialist |
| 5 simultaneous customer emails | Yes | Context isolation prevents conversation mixing |
| Technical gold purity question | Maybe | Depends on complexity - could spawn materials-specialist |
| Password reset request | No | Simple task, main agent sufficient |

### 3. Tool Assignment Strategy

**Principle: Minimal Necessary Access**
```python
# Good: Targeted tool assignment based on function
email_specialist_tools = ["send_email", "read_file", "escalation_notify"]
database_specialist_tools = ["database_query", "compliance_check"] 
market_specialist_tools = ["market_data", "read_file"]

# Avoid: Giving all tools to every subagent
subagent_tools = ["all_available_tools"]  # Creates confusion and overhead
```

### 4. Communication Patterns

**Subagent Coordination Best Practices:**

#### Information Flow
```
Main Agent (Orchestrator)
├─ Analyzes trigger and context
├─ Creates focused subagents with specific mandates
├─ Coordinates information sharing between subagents
└─ Synthesizes results into coherent customer response

Subagents (Specialists)
├─ Focus solely on assigned domain
├─ Report findings back to main agent
├─ Never directly interact with customer
└─ Maintain context isolation from other subagents
```

#### Result Consolidation
```python
# Main agent consolidates subagent results
compliance_result = await compliance_specialist.verify_customer(customer_id)
market_result = await market_specialist.get_current_pricing("gold")
fulfillment_result = await fulfillment_specialist.check_inventory("1oz_gold_eagle")

# Synthesize into customer response
customer_response = self.create_comprehensive_response(
    compliance_result, market_result, fulfillment_result
)
```

## Advanced Patterns

### 1. Hierarchical Subagent Creation

**Subagents Can Spawn Their Own Subagents:**
```python
# Main agent spawns compliance specialist
compliance_specialist = create_subagent(compliance_config)

# Compliance specialist determines it needs specialized KYC analysis
kyc_specialist = compliance_specialist.create_subagent({
    "name": "kyc-analyst",
    "description": "Enhanced due diligence specialist",
    "prompt": "Perform detailed KYC analysis for high-risk customers...",
    "tools": ["database_query", "document_analysis"]
})
```

### 2. Persistent vs. Ephemeral Subagents

**Session-Based Lifecycle Management:**
- **Ephemeral**: Created for single task, destroyed after completion
- **Persistent**: Maintained across multiple interactions with same customer
- **Hybrid**: Long-lived during active conversation, cleaned up after timeout

### 3. Error Handling and Fallbacks

**Graceful Degradation:**
```python
try:
    # Attempt specialized subagent approach
    result = await specialized_subagent.process_complex_task(context)
except SubagentCreationError:
    # Fallback to main agent with additional context
    self.logger.warning("Subagent creation failed, handling with main agent")
    result = await self.handle_with_main_context(context)
```

## Performance Considerations

### 1. Resource Management
- **Token Usage**: Subagents have separate context limits - monitor total consumption
- **Latency**: More subagents = more coordination overhead
- **Cost Optimization**: Only spawn subagents when complexity justifies the additional cost

### 2. Monitoring and Analytics
- **Success Metrics**: Task completion rate with/without subagents
- **Cost Analysis**: Token usage comparison for equivalent tasks
- **Quality Measurement**: Customer satisfaction scores by approach type

### 3. Scalability Patterns
- **Subagent Pooling**: Reuse specialized agents for similar tasks
- **Load Balancing**: Distribute multiple customer requests across subagent instances
- **Resource Limits**: Cap maximum concurrent subagents per customer/session

## Decision Framework Summary

**When to Let Claude Spawn Subagents:**

✅ **SPAWN SUBAGENTS FOR:**
- Multi-step processes requiring different expertise domains
- High-stakes transactions needing specialized validation
- Complex analysis requiring focused context
- Parallel processing of independent tasks
- Risk of context contamination between conversations

❌ **AVOID SUBAGENTS FOR:**
- Simple, single-step tasks
- Tasks where main agent has sufficient tools and context
- Low-complexity customer service interactions
- Situations where coordination overhead exceeds benefits

**The Ultimate Best Practice:**
Trust Claude's analytical capabilities to make the spawning decision based on real-time assessment of task complexity, available tools, and contextual requirements. The agent will naturally optimize for efficiency while ensuring quality outcomes.

This approach maximizes the flexibility and intelligence of the DeepAgents framework while maintaining operational efficiency and customer satisfaction.