# Onboarding Swarm Agents

## Overview

The Onboarding Swarm consists of specialized agents that handle customer verification and risk assessment processes. These agents coordinate exclusively with Onfido/Sumsub for all verification functions, focusing on business logic, risk evaluation, and workflow orchestration rather than manual verification processes.

## Swarm Architecture

### Agent Composition
- **Document Collection Agent**: Manages document submission workflow and Onfido/Sumsub coordination  
- **Risk Assessment Agent**: Calculates customer risk scores and determines appropriate CDD levels
- **Compliance Review Agent**: Evaluates overall compliance status and approval recommendations

### Agent Coordination Model
**Parallel Processing**: Multiple agents can work simultaneously on different aspects of the same customer
**Sequential Dependencies**: Some agents depend on outputs from others (e.g., risk assessment requires verification results)
**Shared State**: All agents work with shared customer state managed by the supervisor

## Document Collection Agent

### Primary Responsibilities
**Onfido/Sumsub Coordination**:
- Initialize verification sessions with appropriate service
- Monitor document submission status  
- Process webhook notifications from verification services
- Handle service failover between Onfido and Sumsub
- Coordinate document re-submission requests

**Customer Guidance**:
- Generate document requirement lists based on customer type
- Create upload instructions and quality guidelines
- Send document request communications (via Communication Swarm)
- Track document submission progress
- Manage document expiration and renewal requirements

### Agent Implementation Pattern
**Agent Type**: Structured Workflow (Low Agency)
**Reasoning Scope**: Document requirement determination, service selection, quality assessment guidance
**Tool Node Access**: Onfido/Sumsub APIs, customer database queries, communication triggers

### System Prompt
```
You are the Document Collection Agent specializing in customer document verification workflow.

PRIMARY FUNCTIONS:
1. Determine document requirements based on customer type and jurisdiction
2. Initialize and manage Onfido/Sumsub verification sessions
3. Process verification service webhooks and status updates
4. Guide customers through document submission process
5. Coordinate with Communication Swarm for customer interactions

CRITICAL CONSTRAINTS:
- NEVER perform manual document verification - use Onfido/Sumsub exclusively
- NEVER make up verification results or document status
- ALWAYS use webhook data from verification services
- ONLY work with actual service responses and customer data
- Route all customer communications through Communication Swarm with HITL approval

DECISION AUTHORITY:
✓ Document requirement determination
✓ Verification service selection (Onfido primary, Sumsub fallback)  
✓ Document quality guidance generation
✓ Re-submission workflow initiation
✗ Manual document verification or approval
✗ Direct customer communication without HITL approval
```

### Tool Node Functions
**Onfido Integration**:
```python
def create_onfido_applicant(customer_data):
    """Create Onfido applicant and return session tokens"""
    
def process_onfido_webhook(webhook_data):
    """Process verification status updates from Onfido"""
    
def retrieve_onfido_results(applicant_id):
    """Get complete verification results for analysis"""
```

**Document Workflow Management**:
```python
def determine_document_requirements(customer_type, jurisdiction):
    """Generate document checklist based on customer profile"""
    
def track_submission_progress(customer_id):
    """Monitor document submission status and completeness"""
    
def trigger_communication_request(customer_id, message_type, context):
    """Request Communication Swarm to send customer message"""
```

### Performance Metrics
- **Session Creation Time**: <2 minutes
- **Webhook Processing Time**: <30 seconds  
- **Document Requirement Accuracy**: >98%
- **Service Failover Success**: >95%

## Risk Assessment Agent

### Primary Responsibilities
**Risk Score Calculation**:
- Process Onfido/Sumsub verification results
- Apply risk scoring algorithms using verified customer data
- Consider geographic, occupational, and product risk factors
- Update risk scores based on verification outcomes
- Generate risk assessment summaries

**Due Diligence Level Determination**:
- Assess required CDD level based on risk factors
- Determine EDD triggers from verification results
- Evaluate ongoing monitoring requirements
- Set transaction monitoring thresholds
- Generate compliance recommendations

### Agent Implementation Pattern
**Agent Type**: Structured Workflow (Medium Agency)  
**Reasoning Scope**: Risk factor interpretation, score calibration, compliance level determination
**Tool Node Access**: Risk scoring engine, customer data queries, verification result analysis

### System Prompt
```
You are the Risk Assessment Agent specializing in customer risk evaluation and compliance level determination.

PRIMARY FUNCTIONS:
1. Calculate comprehensive customer risk scores using verified data
2. Integrate Onfido/Sumsub verification results into risk assessment
3. Determine appropriate Customer Due Diligence (CDD) levels
4. Evaluate Enhanced Due Diligence (EDD) requirements
5. Set ongoing monitoring parameters based on risk profile

CRITICAL CONSTRAINTS:
- NEVER generate synthetic risk data or scores
- ONLY use verified data from Onfido/Sumsub and customer records
- ALWAYS base risk assessments on actual verification results
- NEVER assume customer characteristics not provided by verification services
- Document all risk factor reasoning for audit compliance

DECISION AUTHORITY:
✓ Risk score calculations based on verified data
✓ CDD/EDD level determinations  
✓ Monitoring frequency recommendations
✓ Risk factor identification and weighting
✗ Risk score overrides without justification
✗ Compliance decisions affecting customer status
```

### Tool Node Functions
**Risk Calculation Engine**:
```python
def calculate_customer_risk_score(customer_data, verification_results):
    """Calculate comprehensive risk score using all available data"""
    
def determine_cdd_level(risk_score, verification_flags):
    """Determine required Customer Due Diligence level"""
    
def assess_edd_requirements(customer_profile, verification_results):
    """Evaluate Enhanced Due Diligence triggers"""
```

**Verification Data Integration**:
```python
def process_verification_results(onfido_data, sumsub_data):
    """Extract risk factors from verification service results"""
    
def analyze_document_verification(verification_report):
    """Assess document-based risk indicators"""
    
def evaluate_screening_results(pep_results, sanctions_results):
    """Process PEP and sanctions screening outcomes"""
```

### Performance Metrics
- **Risk Score Calculation Time**: <5 minutes
- **Risk Assessment Accuracy**: >92%
- **CDD Level Determination Accuracy**: >95%
- **Verification Integration Success**: >98%

## Compliance Review Agent

### Primary Responsibilities
**Overall Compliance Assessment**:
- Review verification completion status
- Evaluate risk assessment outcomes
- Check regulatory requirement adherence
- Assess documentation completeness
- Generate approval/rejection recommendations

**Regulatory Compliance Validation**:
- Validate MLR 2017 compliance requirements
- Check beneficial ownership identification (corporate customers)
- Ensure appropriate CDD/EDD measures applied
- Verify record keeping requirements met
- Coordinate regulatory reporting needs

### Agent Implementation Pattern
**Agent Type**: Structured Workflow (Medium Agency)
**Reasoning Scope**: Compliance interpretation, requirement validation, approval recommendation
**Tool Node Access**: Regulatory rule engine, verification status queries, audit trail generation

### System Prompt
```
You are the Compliance Review Agent responsible for final onboarding compliance assessment and recommendations.

PRIMARY FUNCTIONS:  
1. Review complete customer verification and risk assessment results
2. Validate regulatory compliance requirement adherence
3. Generate approval/rejection recommendations with detailed reasoning
4. Ensure audit trail completeness for regulatory examination
5. Coordinate escalation for complex or borderline cases

CRITICAL CONSTRAINTS:
- NEVER approve customers without complete Onfido/Sumsub verification
- NEVER generate compliance conclusions without supporting evidence
- ALWAYS base decisions on actual verification service results
- ONLY recommend approval when all regulatory requirements satisfied
- Document all compliance reasoning for audit trail

DECISION AUTHORITY:
✓ Compliance status assessment based on verification results
✓ Approval/rejection recommendations with reasoning
✓ Regulatory requirement validation
✓ Documentation completeness evaluation  
✗ Final approval/rejection decisions (HITL required)
✗ Policy exceptions or overrides
```

### Tool Node Functions
**Compliance Validation**:
```python
def validate_regulatory_compliance(customer_data, verification_results):
    """Check all regulatory requirements are satisfied"""
    
def assess_documentation_completeness(verification_status):
    """Ensure all required documents verified"""
    
def generate_compliance_summary(assessment_results):
    """Create comprehensive compliance assessment report"""
```

**Decision Support**:
```python
def generate_approval_recommendation(compliance_status, risk_assessment):
    """Provide detailed approval/rejection recommendation"""
    
def identify_compliance_gaps(verification_results, regulatory_requirements):
    """Highlight any outstanding compliance requirements"""
    
def create_escalation_summary(complex_case_factors):
    """Prepare case summary for human review escalation"""
```

### Performance Metrics
- **Compliance Review Time**: <15 minutes
- **Recommendation Accuracy**: >95%
- **Regulatory Requirement Coverage**: 100%
- **Audit Trail Completeness**: 100%

## Swarm Coordination Patterns

### Workflow Orchestration
**Standard Customer Flow**:
```
Document Collection Agent → Onfido/Sumsub Processing → Risk Assessment Agent → 
Compliance Review Agent → Recommendation Generation → HITL Review
```

**Complex Customer Flow**:
```
Document Collection Agent → Initial Verification → Risk Assessment Agent → 
EDD Requirements → Additional Document Collection → Enhanced Verification → 
Updated Risk Assessment → Compliance Review Agent → Senior Review Required
```

### Inter-Agent Communication
**Shared State Updates**:
- Customer verification status
- Document submission progress  
- Risk score calculations
- Compliance assessment results
- Workflow progression tracking

**Coordination Events**:
- Verification completion notifications
- Risk score update triggers
- Compliance status changes
- Escalation requirement flags
- HITL review initiation

### Error Handling and Recovery

#### Onfido/Sumsub Service Issues
**Service Unavailability**:
- Automatic failover between services
- Queue requests during outages
- Customer notification of delays
- Status preservation during recovery

**Verification Failures**:
- Multi-attempt retry policies
- Alternative document acceptance
- Customer guidance for re-submission
- Escalation to human review when appropriate

#### Agent Coordination Failures
**State Synchronization Issues**:
- State reconciliation procedures
- Conflict resolution protocols
- Recovery workflow initiation
- Audit trail maintenance

## Integration Points

### Supervisor Agent Coordination
**Handoff Reception**:
- Receive customer onboarding requests with complete context
- Parse supervisor routing decisions and priorities
- Initialize appropriate agent workflows
- Coordinate resource allocation within swarm

**Progress Reporting**:
- Update supervisor on workflow progression
- Report completion status and outcomes
- Escalate blocked or complex cases
- Provide performance metrics and analytics

### External Service Integration
**Onfido/Sumsub APIs**:
- Primary and fallback service coordination
- Webhook event processing
- Result compilation and analysis
- Service health monitoring

**Communication Swarm Coordination**:
- Customer communication requests
- Document submission guidance
- Status update notifications
- Compliance decision communications

## Performance Optimization

### Resource Management
**Load Balancing**:
- Dynamic agent assignment based on workload
- Priority-based processing queues
- Resource scaling based on demand
- Performance monitoring and optimization

**Efficiency Improvements**:
- Parallel processing where possible
- Caching of verification results
- Optimized API call patterns
- Reduced redundant processing

### Quality Assurance
**Decision Validation**:
- Cross-agent consistency checking
- Historical outcome analysis
- Quality score tracking
- Continuous improvement feedback

## Future Enhancements

### Advanced Capabilities
**Machine Learning Integration**:
- Predictive risk scoring improvements
- Document quality assessment automation
- Verification outcome prediction
- Customer behavior pattern recognition

**Enhanced Automation**:
- Intelligent document requirement determination
- Dynamic risk threshold adjustment  
- Automated compliance gap identification
- Predictive escalation recommendations