# KYC Agent System Architecture

## Overall System Design

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        KYC COMPLIANCE AGENT SYSTEM                         │
│                         Master Supervisor Agent                            │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                          SUB-SUPERVISOR LAYER                              │
├──────────────────┬──────────────────┬──────────────────┬─────────────────────┤
│   ONBOARDING     │    MONITORING    │  INVESTIGATION   │   COMMUNICATION     │
│  Sub-Supervisor  │  Sub-Supervisor  │ Sub-Supervisor   │   Sub-Supervisor    │
└──────────────────┼──────────────────┼──────────────────┼─────────────────────┘
                   │                  │                  │
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SWARM AGENTS                                  │
├─────────────────┬─────────────────┬─────────────────┬──────────────────────┤
│ Document        │ Risk Assessment │ Pattern         │ Transaction          │
│ Collection      │ Agent           │ Detection       │ Monitoring           │
│ Swarm           │                 │ Agent           │ Agent                │
└─────────────────┼─────────────────┼─────────────────┼──────────────────────┘
                  │                 │                 │
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SPECIALIZED COMPLIANCE AGENTS                       │
├─────────────────┬─────────────────┬─────────────────┬──────────────────────┤
│ EDD Trigger &   │ SAR Preparation │ Account Blocking│ Annual KYC Review    │
│ Report Gen      │ Agent           │ & Control       │ Agent + Gmail        │
└─────────────────┼─────────────────┼─────────────────┼──────────────────────┘
                  │                 │                 │
┌─────────────────────────────────────────────────────────────────────────────┐
│                           INTEGRATION LAYER                                │
├─────────────────┬─────────────────┬─────────────────┬──────────────────────┤
│ Mock KYC        │ Gmail           │ Database        │ HITL Approval        │
│ Services        │ Integration     │ Service Layer   │ Workflows            │
│ (Dynamic Data)  │                 │                 │                      │
└─────────────────┴─────────────────┴─────────────────┴──────────────────────┘
```

## Request Types and Triggers

### System Triggers
1. **Transaction Processing**: Automatic agent activation on transaction submission
2. **User Queries**: Staff questions about compliance, policy, legal guidance
3. **KYC Report Requests**: Generate specific customer compliance reports
4. **Scheduled Reviews**: Annual KYC reviews, periodic risk assessments
5. **Alert Conditions**: Threshold breaches, pattern detection, regulatory changes

## Agent Hierarchy and Responsibilities

### Master Supervisor Agent
**Role**: Central orchestration, decision routing, and query handling
- Receives all incoming requests (transactions, user queries, new customers, alerts)
- **Query Processing**: Routes compliance/policy/legal questions to appropriate specialists
- **Report Generation**: Coordinates KYC report creation for specific customers
- **Transaction Triggers**: Activates monitoring workflows on transaction processing
- Routes to appropriate Sub-Supervisor based on request type
- Monitors overall system health and performance
- Escalates critical issues to human oversight
- Manages cross-functional workflows that span multiple supervisors

### Sub-Supervisor Agents

#### 1. Onboarding Sub-Supervisor
**Manages**: Customer verification and initial approval workflows
- **Coordinates**: Document Collection, Risk Assessment, KYC Provider Integration
- **Decisions**: Route to manual review vs. auto-approve
- **HITL Triggers**: High risk scores, failed verification, policy exceptions

#### 2. Monitoring Sub-Supervisor  
**Manages**: Ongoing transaction and behavior surveillance
- **Coordinates**: Transaction Monitoring, Pattern Detection, Cross-border tracking
- **Decisions**: Generate alerts, trigger investigations, block transactions
- **HITL Triggers**: Suspicious patterns, threshold breaches, compliance violations

#### 3. Investigation Sub-Supervisor
**Manages**: Complex case workflows and enhanced due diligence
- **Coordinates**: EDD processes, SAR preparation, evidence gathering
- **Decisions**: Case priority, investigation scope, regulatory reporting
- **HITL Triggers**: SAR filing, case closure, enforcement actions

#### 4. Communication Sub-Supervisor
**Manages**: All customer communications and staff query responses
- **Coordinates**: Gmail integration, template management, response tracking
- **Query Handling**: Compliance, policy, and legal questions from staff
- **Report Generation**: Customer KYC reports and compliance summaries
- **Decisions**: Communication timing, escalation paths, follow-up schedules
- **HITL Triggers**: All customer communications require human approval

## Data Flow Architecture

### State Management
```python
# Core Agent State Schema
class KYCAgentState(BaseModel):
    customer_id: UUID
    request_id: UUID
    current_supervisor: str
    current_agent: str
    workflow_status: str
    risk_level: str
    hitl_required: bool
    decisions_made: List[Dict]
    next_actions: List[str]
    context_data: Dict
```

### Agent Communication Pattern
1. **Request Ingestion** → Master Supervisor (transactions, queries, reports, alerts)
2. **Request Classification** → Determine type: transaction processing, user query, report request
3. **Sub-Supervisor Routing** → Appropriate domain supervisor based on request type
4. **Swarm Coordination** → Specialized agents execute tasks
5. **Decision Aggregation** → Sub-supervisor consolidates results
6. **HITL Checkpoint** → Human approval if required
7. **Action Execution** → Database updates, communications, report generation, etc.
8. **Response Delivery** → Results returned to requesting user or system
9. **Status Update** → Master supervisor receives completion status

### Transaction Processing Flow
1. **Transaction Submitted** → Triggers Master Supervisor
2. **Risk Assessment** → Monitoring Sub-Supervisor coordinates analysis
3. **Pattern Detection** → Swarm agents analyze transaction context
4. **Compliance Check** → Validate against customer profile and limits
5. **Decision** → Auto-approve, block, or escalate to human review
6. **Action** → Process transaction or trigger investigation

### User Query Flow  
1. **Staff Question** → Compliance/Policy/Legal inquiry to Master Supervisor
2. **Query Routing** → Communication Sub-Supervisor handles knowledge queries
3. **Knowledge Retrieval** → Access regulatory database, policy documents
4. **Response Generation** → Formatted answer with source citations
5. **Delivery** → Return comprehensive answer to staff member

## Integration Points

### Mock KYC Services (Testing)
- **Onfido Simulator**: Returns verification results based on customer data patterns
- **Sumsub Simulator**: Provides screening results based on name/location inputs
- **Dynamic Response Logic**: Success/failure based on risk indicators in test data

### Gmail Integration
- **Customer Follow-up**: EDD information requests, annual review reminders
- **Staff Notifications**: Alert emails for high-priority cases
- **Compliance Communications**: Formal notices and document requests

### Database Service Layer
- **Agent Operations**: CRUD operations optimized for agent workflows
- **Transaction Logging**: Complete audit trail of agent decisions and actions
- **State Persistence**: Workflow state management across agent handoffs

### HITL Approval Workflows
- **Approval Gates**: Defined checkpoints requiring human intervention
- **Escalation Rules**: Automatic routing based on risk levels and case types
- **Decision Tracking**: Complete record of human approvals and rejections

## Security and Compliance

### Agent Authorization
- Each agent has specific database permissions
- Read-only access for analysis agents
- Write permissions only for authorized decision agents

### Audit Requirements
- Complete logging of all agent decisions and reasoning
- Human approval tracking with timestamps and justifications
- Immutable audit trail for regulatory compliance

### Data Protection
- Customer PII handling according to data protection regulations
- Secure communication channels for sensitive information
- Encrypted storage for compliance-related data

This architecture provides the foundation for a scalable, compliant KYC agent system with clear separation of concerns and robust human oversight integration.