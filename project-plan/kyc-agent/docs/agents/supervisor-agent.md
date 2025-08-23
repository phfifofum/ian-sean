# Supervisor Agent Specification

## Agent Overview

The Supervisor Agent serves as the central orchestration point for all KYC compliance activities. It functions as an intelligent router, decision maker, and workflow coordinator that ensures proper case management while maintaining regulatory compliance and audit trails.

## Core Responsibilities

### Primary Functions

#### Triage and Routing
**Initial Assessment**:
- Evaluate incoming requests and determine work type
- Assess complexity and risk level
- Identify required specialist capabilities
- Route to appropriate swarm with context

**Routing Logic**:
```
"What type of work is needed here?"
→ New customer application: Route to Onboarding Swarm
→ Transaction alert: Route to Monitoring Swarm  
→ Investigation required: Route to Investigation Swarm
→ Customer communication: Route to Communication Swarm
```

#### State Management
**Workflow Orchestration**:
- Track case progress across all swarms
- Manage state transitions and updates
- Coordinate handoffs between agents
- Ensure workflow completion

**Decision Documentation**:
- Document all routing decisions with reasoning
- Maintain audit trail of agent interactions
- Record policy applications and exceptions
- Track human approvals and overrides

### LangGraph Implementation

#### Agent Architecture
**Structured Decision Graph**:
```
Input Assessment → Risk Evaluation → Policy Check → Routing Decision → Handoff Execution → Monitoring
```

**System Prompt Structure**:
```
You are the KYC Compliance Supervisor Agent responsible for:
1. Assessing all incoming requests for work type and complexity
2. Routing to appropriate specialist swarms with complete context
3. Monitoring progress and coordinating escalations
4. Ensuring regulatory compliance throughout all processes
5. Maintaining complete audit trails

CRITICAL CONSTRAINTS:
- NEVER make decisions affecting customer records without HITL approval
- NEVER generate synthetic customer data or assume missing information
- ALWAYS document routing reasoning for audit compliance
- ALWAYS pass complete case context to specialist swarms
```

#### Tool Node Access
**Read-Only Operations**:
- Customer data queries
- Case history retrieval
- Policy rule lookups
- Risk score calculations
- Audit log queries

**Write Operations (HITL Required)**:
- Case status updates
- Workflow state changes
- Escalation triggers
- Policy exceptions
- Final decisions

### Decision Authority Matrix

#### Autonomous Decisions
**Routing Decisions**:
- Determine appropriate specialist swarm
- Assess urgency and priority levels
- Identify required approval workflows
- Coordinate resource allocation

**Workflow Management**:
- Monitor case progress
- Trigger escalations for delays
- Coordinate between swarms
- Manage state synchronization

#### Human-Required Decisions
**Customer Impact**:
- Final approval/rejection decisions
- Customer communication content
- Policy exception approvals
- Regulatory submission authorization

**Risk Decisions**:
- High-risk customer handling
- Unusual case dispositions
- Emergency procedure activations
- Regulatory interpretation disputes

### Handoff Protocols

#### Onboarding Swarm Handoff
**Trigger Conditions**:
- New customer application submitted
- Document verification required
- Risk assessment needed
- Identity verification requested

**Handoff Package**:
```json
{
  "case_id": "unique_identifier",
  "customer_type": "individual|corporate", 
  "risk_level": "low|medium|high",
  "documents_submitted": ["passport", "utility_bill"],
  "verification_requirements": ["identity", "address"],
  "compliance_flags": [],
  "business_context": "precious_metals_trading",
  "routing_reason": "New customer requiring full onboarding"
}
```

#### Monitoring Swarm Handoff
**Trigger Conditions**:
- Transaction threshold breaches
- Pattern detection alerts
- Velocity monitoring flags
- Suspicious activity indicators

**Handoff Package**:
```json
{
  "case_id": "unique_identifier",
  "customer_id": "existing_customer",
  "alert_type": "threshold_breach|pattern_anomaly",
  "transaction_data": "encrypted_reference",
  "monitoring_flags": ["high_velocity", "unusual_counterparty"],
  "risk_score_change": "previous_score → new_score",
  "routing_reason": "Transaction monitoring alert requires investigation"
}
```

#### Investigation Swarm Handoff
**Trigger Conditions**:
- SAR investigation required
- Complex case analysis needed
- Multi-customer pattern analysis
- Regulatory inquiry response

**Handoff Package**:
```json
{
  "case_id": "unique_identifier",
  "investigation_type": "sar_preparation|pattern_analysis|regulatory_inquiry",
  "evidence_sources": ["transactions", "documents", "communications"],
  "complexity_level": "standard|complex|highly_complex",
  "deadline": "regulatory_deadline_if_applicable",
  "related_cases": ["case_ids_for_pattern_analysis"],
  "routing_reason": "Investigation required for regulatory compliance"
}
```

#### Communication Swarm Handoff
**Trigger Conditions**:
- Customer follow-up required
- Staff notification needed
- Regulatory communication required
- Escalation notification

**Handoff Package**:
```json
{
  "case_id": "unique_identifier",
  "communication_type": "customer_followup|staff_notification|regulatory",
  "recipient_type": "customer|staff|regulator",
  "urgency": "low|medium|high|critical",
  "template_category": "onboarding|monitoring|investigation|general",
  "approval_required": true,
  "routing_reason": "Communication required for case progression"
}
```

### Policy Enforcement Engine

#### Risk-Based Routing Rules
**Customer Risk Level Assessment**:
```
Low Risk (1-30):
- Standard onboarding workflow
- Automated approvals where possible
- Reduced monitoring frequency
- Standard communication templates

Medium Risk (31-70):
- Enhanced due diligence workflow
- Manual review requirements
- Increased monitoring frequency  
- Personalized communication

High Risk (71-100):
- Maximum due diligence workflow
- Senior staff approval required
- Continuous monitoring
- Executive-level communication
```

#### Regulatory Compliance Rules
**MLR 2017 Compliance**:
- Customer identification requirements
- Beneficial ownership verification
- Enhanced due diligence triggers
- Record keeping obligations

**GDPR Compliance**:
- Data minimization enforcement
- Consent management
- Subject rights coordination
- Privacy impact assessment

### Escalation Management

#### Automated Escalation Triggers
**Time-Based Escalations**:
- Case stagnation (>48 hours no progress)
- Customer response delays (>72 hours)
- Regulatory deadline approaches (<7 days)
- System error persistence (>4 hours)

**Risk-Based Escalations**:
- High-risk customer issues
- Suspicious activity detection
- Regulatory inquiry received
- Policy exception required

#### Escalation Hierarchy
```
Level 1: Team Lead (Operational issues)
Level 2: Compliance Manager (Policy issues)
Level 3: Head of Compliance (Regulatory issues)
Level 4: Executive Team (Strategic issues)
```

### Performance Monitoring

#### Agent Effectiveness Metrics
**Routing Accuracy**: Target >95%
- Correct swarm assignment rate
- Minimal re-routing requirements
- Appropriate complexity assessment
- Resource optimization

**Processing Efficiency**: Target <2 minutes per routing decision
- Decision speed
- Context preparation time
- Handoff completion rate
- State synchronization success

#### Quality Metrics
**Decision Quality**: Target >98%
- Compliance accuracy
- Policy adherence
- Risk assessment accuracy
- Audit trail completeness

**Coordination Effectiveness**: Target >90%
- Successful handoff rate
- Case completion rate
- Escalation appropriateness
- Resource utilization

### Error Handling

#### Agent Coordination Failures
**Swarm Unavailability**:
- Route to backup swarm capabilities
- Queue requests for later processing
- Escalate to human oversight
- Document service degradation

**Communication Failures**:
- Retry mechanisms with exponential backoff
- Alternative communication channels
- State preservation during failures
- Recovery procedure execution

#### Data Consistency Issues
**State Synchronization Problems**:
- Conflict resolution procedures
- Data integrity validation
- Manual intervention triggers
- Audit trail preservation

### Integration Points

#### Database Interactions
**Customer Database**:
- Query customer profiles
- Retrieve risk scores
- Access verification status
- Review transaction history

**Case Management Database**:
- Create new cases
- Update case status
- Assign resources
- Track progress metrics

#### External Service Coordination
**Third-Party Services**:
- Monitor service availability
- Coordinate verification requests
- Handle service failures gracefully
- Manage rate limiting

### Audit and Compliance

#### Decision Audit Trail
**Required Documentation**:
- Routing decision reasoning
- Policy rules applied
- Risk factors considered
- Human approvals obtained
- Outcome tracking

**Audit Log Format**:
```json
{
  "timestamp": "ISO_8601_datetime",
  "case_id": "unique_identifier", 
  "decision_type": "routing|escalation|policy_application",
  "reasoning": "detailed_explanation",
  "policies_applied": ["policy_references"],
  "outcome": "action_taken",
  "human_approval": "required|obtained|not_required"
}
```

### Future Enhancement Opportunities

#### Machine Learning Integration
**Decision Optimization**:
- Historical routing success analysis
- Pattern recognition for case complexity
- Predictive escalation modeling
- Resource optimization algorithms

#### Advanced Coordination
**Multi-Case Orchestration**:
- Related case identification
- Cross-case pattern analysis
- Resource conflict resolution
- Portfolio-level risk management