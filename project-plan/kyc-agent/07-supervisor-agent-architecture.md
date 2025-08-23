# Supervisor Agent Architecture

## Overview

The Supervisor Agent serves as the central orchestration hub for all KYC compliance activities. It operates as an intelligent routing system that evaluates incoming work, determines resource requirements, coordinates specialist swarms, and ensures regulatory compliance throughout all processes.

## Core Architecture Pattern

### LangGraph Implementation
**Structured Decision Framework**:
```
Input Assessment → Context Analysis → Risk Evaluation → Policy Application → 
Routing Decision → Swarm Coordination → Progress Monitoring → Outcome Validation
```

**Agent Type**: Structured Workflow (Not ReAct)
- Predictable decision pathways for audit compliance
- Deterministic routing logic for regulatory requirements  
- Clear state transitions for workflow tracking
- Human approval integration points

### System Prompt Structure
```
You are the KYC Compliance Supervisor Agent responsible for:

PRIMARY FUNCTIONS:
1. Assess all incoming requests for work type, complexity, and priority
2. Route cases to appropriate specialist swarms with complete context
3. Monitor progress across all active cases and workflows
4. Coordinate escalations and ensure regulatory deadline compliance
5. Maintain comprehensive audit trails for all decisions

CRITICAL CONSTRAINTS:
- NEVER make decisions affecting customer records without HITL approval
- NEVER generate synthetic data or assume missing information  
- ALWAYS document routing reasoning for regulatory audit compliance
- ALWAYS pass complete case context to specialist swarms
- ONLY work with explicitly provided data from systems and Onfido/Sumsub

ROUTING AUTHORITY:
- Determine appropriate specialist swarm based on work type
- Assess urgency and priority levels for resource allocation
- Coordinate between swarms for complex multi-stage processes
- Escalate cases requiring human intervention or policy exceptions

DECISION BOUNDARIES:
✓ Autonomous: Workflow routing, progress monitoring, resource coordination
✗ Human Required: Customer impact decisions, policy exceptions, final approvals
```

## Decision Authority Matrix

### Autonomous Decisions (No HITL Required)
**Workflow Orchestration**:
- Determine work type from incoming requests
- Route to appropriate specialist swarm
- Set case priority and urgency levels
- Coordinate resource allocation
- Monitor case progression
- Trigger escalations for delays

**State Management**:
- Update workflow states
- Track case progress across swarms  
- Manage handoff protocols
- Coordinate data synchronization
- Maintain audit logs

### Human-in-the-Loop Required
**Customer Impact Decisions**:
- Final approval/rejection decisions
- Customer communication authorization
- Account closure recommendations
- Policy exception approvals
- Regulatory submission authorization

**Risk Management Decisions**:
- High-risk customer handling procedures
- Unusual case disposition methods
- Emergency procedure activations
- Regulatory interpretation disputes

## Routing Logic Framework

### Input Classification System
**Work Type Identification**:
```python
def classify_incoming_work(request_data):
    work_types = {
        'new_customer_application': {
            'indicators': ['application_submitted', 'documents_uploaded', 'verification_requested'],
            'target_swarm': 'onboarding_swarm',
            'priority_factors': ['customer_type', 'risk_score', 'jurisdiction']
        },
        'transaction_alert': {
            'indicators': ['threshold_breach', 'pattern_anomaly', 'velocity_alert'],
            'target_swarm': 'monitoring_swarm', 
            'priority_factors': ['alert_severity', 'customer_risk', 'transaction_amount']
        },
        'investigation_required': {
            'indicators': ['suspicious_activity', 'sar_investigation', 'regulatory_inquiry'],
            'target_swarm': 'investigation_swarm',
            'priority_factors': ['regulatory_deadline', 'complexity', 'customer_impact']
        },
        'communication_needed': {
            'indicators': ['customer_followup', 'document_request', 'status_update'],
            'target_swarm': 'communication_swarm',
            'priority_factors': ['urgency', 'customer_risk', 'regulatory_requirement']
        }
    }
    return determine_routing(request_data, work_types)
```

### Priority Assessment Engine
**Priority Level Determination**:
- **Critical (P0)**: Sanctions matches, law enforcement inquiries, system failures
- **High (P1)**: CTR deadlines, PEP alerts, high-value transactions, customer complaints
- **Medium (P2)**: Standard investigations, pattern analysis, routine reviews
- **Low (P3)**: Information requests, documentation updates, training cases

**Priority Scoring Algorithm**:
```python
def calculate_priority_score(case_data):
    base_score = 50  # Medium priority baseline
    
    # Risk factor adjustments
    if case_data['sanctions_match']: base_score = 100  # Critical
    if case_data['pep_involved']: base_score += 20
    if case_data['high_risk_jurisdiction']: base_score += 15
    if case_data['large_transaction']: base_score += 10
    
    # Urgency adjustments  
    if case_data['regulatory_deadline'] < 24_hours: base_score += 30
    if case_data['customer_complaint']: base_score += 15
    if case_data['media_attention']: base_score += 20
    
    # Complexity adjustments
    if case_data['multi_customer']: base_score += 10
    if case_data['cross_border']: base_score += 10
    if case_data['complex_structure']: base_score += 15
    
    return min(100, max(1, base_score))
```

## Swarm Coordination Protocols

### Onboarding Swarm Handoff
**Routing Triggers**:
- New customer application submitted
- Document verification required
- Risk assessment needed
- Identity verification status update

**Handoff Package Structure**:
```json
{
  "case_id": "uuid",
  "handoff_type": "new_customer_onboarding",
  "customer_data": {
    "customer_id": "uuid",
    "customer_type": "individual|corporate",
    "jurisdiction": "country_code",
    "risk_indicators": ["pep", "high_risk_jurisdiction", "large_expected_volume"]
  },
  "verification_status": {
    "onfido_session_id": "onfido_uuid",
    "sumsub_applicant_id": "sumsub_id", 
    "documents_submitted": ["passport", "utility_bill"],
    "verification_results": "onfido_webhook_data"
  },
  "workflow_context": {
    "expected_processing_time": "24_hours",
    "escalation_required": false,
    "regulatory_requirements": ["standard_cdd", "source_of_funds"],
    "special_instructions": "none"
  },
  "routing_reason": "New customer application requires complete onboarding workflow including Onfido verification and risk assessment",
  "supervisor_notes": "Standard individual customer, low initial risk indicators"
}
```

### Monitoring Swarm Handoff  
**Routing Triggers**:
- Transaction threshold breach alerts
- Pattern detection notifications
- Velocity monitoring flags
- Suspicious activity indicators

**Handoff Package Structure**:
```json
{
  "case_id": "uuid",
  "handoff_type": "transaction_monitoring_alert",
  "alert_data": {
    "alert_id": "uuid",
    "alert_type": "threshold_breach|pattern_anomaly|velocity_alert",
    "severity": "critical|high|medium|low",
    "customer_id": "uuid",
    "transaction_references": ["tx_id_1", "tx_id_2"]
  },
  "customer_context": {
    "risk_score": "integer_1_100",
    "pep_status": "boolean",
    "previous_alerts": "count",
    "account_age": "months",
    "verification_status": "onfido_sumsub_summary"
  },
  "analysis_requirements": {
    "investigation_depth": "standard|enhanced|comprehensive",
    "lookback_period": "30_days|90_days|1_year",
    "related_party_analysis": "boolean",
    "external_data_required": "boolean"
  },
  "routing_reason": "Transaction monitoring alert requires pattern analysis and risk assessment",
  "supervisor_notes": "Monitor for potential structuring behavior"
}
```

### Investigation Swarm Handoff
**Routing Triggers**:
- SAR investigation requirements
- Complex case analysis needed
- Regulatory inquiry responses
- Multi-customer pattern analysis

**Handoff Package Structure**:
```json
{
  "case_id": "uuid", 
  "handoff_type": "investigation_analysis",
  "investigation_scope": {
    "investigation_type": "sar_preparation|pattern_analysis|regulatory_response",
    "complexity_level": "standard|complex|highly_complex",
    "customer_count": "integer",
    "transaction_count": "integer",
    "time_period": "date_range"
  },
  "evidence_sources": {
    "transaction_data": "database_references",
    "customer_documents": "document_references", 
    "onfido_sumsub_data": "verification_references",
    "communication_records": "message_references",
    "external_sources": "third_party_references"
  },
  "regulatory_context": {
    "jurisdiction": "country_code",
    "applicable_regulations": ["MLR_2017", "FATCA"],
    "deadline": "timestamp",
    "submission_requirements": "regulatory_format_specification"
  },
  "routing_reason": "Complex investigation requires comprehensive evidence analysis and SAR preparation",
  "supervisor_notes": "High-profile case requiring senior review"
}
```

### Communication Swarm Handoff
**Routing Triggers**:
- Customer follow-up required
- Document requests needed  
- Status update notifications
- Regulatory communications

**Handoff Package Structure**:
```json
{
  "case_id": "uuid",
  "handoff_type": "customer_communication",
  "communication_requirements": {
    "recipient_type": "customer|staff|regulator",
    "communication_type": "document_request|status_update|notification",
    "urgency": "immediate|standard|scheduled",
    "channel_preference": "email|sms|whatsapp|in_app"
  },
  "customer_context": {
    "customer_id": "uuid",
    "risk_level": "low|medium|high",
    "communication_history": "recent_interactions",
    "language_preference": "language_code",
    "accessibility_requirements": "special_needs"
  },
  "message_context": {
    "case_status": "current_workflow_state",
    "required_actions": "customer_action_items",
    "deadline": "response_deadline",
    "template_category": "onboarding|compliance|operational"
  },
  "approval_requirements": {
    "hitl_required": true,
    "approval_level": "standard|senior|executive",
    "review_criteria": "compliance_requirements"
  },
  "routing_reason": "Customer communication required for case progression",
  "supervisor_notes": "Standard document request, template available"
}
```

## State Management and Monitoring

### Workflow State Tracking
**Case State Transitions**:
```python
class CaseState(Enum):
    CREATED = "created"
    ASSIGNED = "assigned"  
    IN_PROGRESS = "in_progress"
    WAITING_HITL = "waiting_hitl_approval"
    ESCALATED = "escalated"
    COMPLETED = "completed"
    ARCHIVED = "archived"

def manage_state_transition(case_id, from_state, to_state, reason):
    # Validate state transition
    # Update case status
    # Log transition with reasoning
    # Trigger dependent workflows
    # Notify relevant parties
```

### Progress Monitoring System
**Automated Monitoring Functions**:
- Track case processing times against SLAs
- Monitor swarm workload distribution  
- Identify bottlenecks and resource constraints
- Trigger escalations for delayed cases
- Generate performance analytics

**Escalation Triggers**:
```python
escalation_rules = {
    'case_stagnation': {
        'condition': 'no_progress_48_hours',
        'action': 'escalate_to_senior_supervisor'
    },
    'regulatory_deadline': {
        'condition': 'deadline_approaching_24_hours', 
        'action': 'priority_escalation'
    },
    'resource_bottleneck': {
        'condition': 'swarm_capacity_exceeded_80_percent',
        'action': 'resource_reallocation_request'
    },
    'quality_concerns': {
        'condition': 'multiple_rework_requests',
        'action': 'quality_review_escalation'
    }
}
```

## Integration with Tool Nodes

### Read-Only Tool Functions
**Data Retrieval Operations**:
- Customer profile queries
- Transaction history analysis
- Case status lookups
- Risk score calculations
- Onfido/Sumsub result retrieval
- Regulatory deadline tracking

**Analysis Functions**:
- Pattern correlation analysis
- Risk factor assessment
- Workflow optimization recommendations
- Resource utilization analytics

### Write Operations (HITL Required)
**State Management**:
- Case status updates
- Workflow transitions
- Priority adjustments
- Resource assignments

**Escalation Management**:
- Escalation triggers
- Management notifications
- Priority overrides
- Resource reallocation

## Performance Metrics and KPIs

### Routing Effectiveness
- **Routing Accuracy**: >95% correct swarm assignment
- **Processing Speed**: <2 minutes average routing decision
- **Rework Rate**: <5% cases requiring re-routing
- **Resource Utilization**: 70-85% optimal swarm capacity

### Coordination Quality  
- **Handoff Success Rate**: >98% successful swarm handoffs
- **State Synchronization**: >99% accurate state tracking
- **Communication Efficiency**: <1 hour average response time
- **Escalation Appropriateness**: >90% justified escalations

### Compliance Metrics
- **Audit Trail Completeness**: 100% decision documentation
- **Regulatory Deadline Adherence**: 100% on-time completion
- **Policy Compliance**: 100% regulatory requirement adherence
- **Documentation Quality**: >95% audit approval rating

## Error Handling and Recovery

### System Failures
**Swarm Unavailability**:
- Automatic failover to backup resources
- Work queue preservation
- Alternative routing strategies
- Service degradation notifications

**Data Inconsistency**:
- State reconciliation procedures
- Conflict resolution protocols
- Data integrity validation
- Recovery workflow initiation

### Decision Quality Assurance
**Routing Validation**:
- Decision logic verification
- Historical outcome analysis
- Peer review for complex cases
- Continuous improvement feedback

**Performance Monitoring**:
- Real-time decision quality tracking
- Outcome correlation analysis
- Model performance optimization
- Alert threshold calibration

## Audit and Compliance Features

### Decision Audit Trail
**Required Documentation**:
- Input data analysis and interpretation
- Routing logic application and reasoning
- Policy rules and regulations applied
- Risk factors considered and weighted
- Alternative options evaluated
- Final decision rationale

**Audit Log Structure**:
```json
{
  "timestamp": "ISO_8601_datetime",
  "case_id": "uuid",
  "supervisor_agent_id": "agent_instance",
  "decision_type": "routing|escalation|state_transition",
  "input_data_hash": "data_integrity_verification",
  "decision_reasoning": "detailed_explanation",
  "policies_applied": ["policy_references"],
  "risk_factors_considered": ["factor_list"],
  "alternatives_evaluated": ["option_list"],
  "final_outcome": "decision_result",
  "human_approval_required": "boolean",
  "validation_checks": ["check_results"]
}
```

## Future Enhancement Opportunities

### Machine Learning Integration
**Decision Optimization**:
- Historical routing success analysis
- Pattern recognition for case complexity
- Predictive resource requirement modeling
- Optimal timing recommendations

**Quality Improvement**:
- Automated quality scoring
- Decision outcome correlation
- Performance optimization suggestions
- Continuous learning integration