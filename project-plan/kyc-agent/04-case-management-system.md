# Case Management System

## Overview

The Case Management System orchestrates the complete lifecycle of compliance investigations from initial alert generation through final resolution and regulatory reporting. It coordinates agent activities, manages evidence collection, tracks decision workflows, and ensures regulatory compliance throughout the investigation process.

## Core Functionality

### Case Lifecycle States
- **Created**: Case initiated from alert or manual creation
- **Assigned**: Case assigned to investigation team/agent
- **In Progress**: Active investigation underway
- **Evidence Collection**: Gathering supporting documentation
- **Analysis**: Agent analysis of collected evidence
- **HITL Review**: Human review and decision required
- **SAR Preparation**: Suspicious Activity Report being prepared
- **Regulatory Submission**: Case submitted to authorities
- **Closed**: Investigation completed and resolved
- **Archived**: Case archived after retention period

### Case Types and Categories

#### Alert-Generated Cases
**Transaction Monitoring Cases**:
- CTR threshold breaches
- Suspicious transaction patterns
- Velocity anomalies
- Cross-border transaction alerts
- Large cash transaction investigations

**Customer Risk Cases**:
- PEP transaction monitoring
- High-risk jurisdiction activity
- Sanctions screening alerts
- Adverse media investigations
- Risk score escalations

#### Manually Created Cases
**Regulatory Inquiry Cases**:
- Law enforcement requests
- Regulatory authority inquiries
- Court order compliance
- Information sharing requests
- Examination preparation

**Internal Investigation Cases**:
- Staff suspicious activity reports
- Customer complaint investigations
- Policy violation reviews
- System anomaly investigations
- Third-party risk assessments

### Case Priority Matrix

#### Critical Priority (Immediate Response)
**Triggers**:
- Sanctions list matches
- Law enforcement inquiries
- Large cash transactions (>£100,000)
- Terrorist financing indicators
- Regulatory deadline <7 days

**Response Time**: 1 hour initial response, 24 hours completion

#### High Priority (4-hour Response)
**Triggers**:
- CTR reporting requirements
- PEP significant transactions
- High-value transaction alerts
- Cross-border high-risk transactions
- Customer complaint escalations

**Response Time**: 4 hours initial response, 72 hours completion

#### Medium Priority (24-hour Response)
**Triggers**:
- Pattern anomaly investigations
- Risk score increase reviews
- Routine compliance checks
- Policy clarification requests
- Standard transaction investigations

**Response Time**: 24 hours initial response, 1 week completion

#### Low Priority (72-hour Response)
**Triggers**:
- Information gathering requests
- Historical analysis cases
- Training case studies
- System improvement investigations
- Documentation updates

**Response Time**: 72 hours initial response, 2 weeks completion

## Agent Orchestration

### Investigation Swarm Coordination
**Evidence Gathering Agent**:
- Collect transaction records
- Retrieve customer documentation
- Gather third-party information
- Compile regulatory databases
- Coordinate external requests

**Analysis Agent** (Read-Only):
- Pattern correlation analysis
- Risk assessment interpretation
- Regulatory requirement mapping
- Evidence connection identification
- Investigation recommendation generation

**SAR Filing Agent**:
- Draft SAR narratives
- Compile supporting evidence
- Ensure regulatory compliance
- Coordinate submission process
- Track filing status

### Case Assignment Logic
**Automatic Assignment Rules**:
- Case type specialization matching
- Agent workload balancing
- Expertise requirement alignment
- Geographic jurisdiction considerations
- Language requirement matching

**Manual Override Capability**:
- Senior investigator assignment
- Conflict of interest management
- Specialized skill requirements
- Training and development cases
- Quality control assignments

## Database Schema

### Cases Table
```sql
cases (
    id UUID PRIMARY KEY,
    case_number VARCHAR(50) UNIQUE, -- Generated case reference
    case_type VARCHAR(50), -- alert_generated, manual_creation, regulatory_inquiry
    case_category VARCHAR(100),
    case_title VARCHAR(200),
    case_description TEXT,
    priority_level VARCHAR(20), -- critical, high, medium, low
    case_status VARCHAR(50),
    customer_id UUID REFERENCES customers(id),
    related_alert_id UUID REFERENCES monitoring_alerts(id),
    assigned_to UUID, -- staff member ID
    created_by UUID, -- system or staff member
    regulatory_deadline TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    assigned_at TIMESTAMP,
    closed_at TIMESTAMP,
    updated_at TIMESTAMP DEFAULT NOW()
)
```

### Case Evidence Table
```sql
case_evidence (
    id UUID PRIMARY KEY,
    case_id UUID REFERENCES cases(id),
    evidence_type VARCHAR(50), -- transaction, document, communication, external
    evidence_source VARCHAR(100),
    evidence_description TEXT,
    file_path VARCHAR(500), -- if document evidence
    data_reference JSONB, -- structured data reference
    collected_by VARCHAR(100), -- agent or staff member
    collection_method VARCHAR(50), -- automatic, manual, external_request
    relevance_score INTEGER, -- 1-10 relevance rating
    created_at TIMESTAMP DEFAULT NOW()
)
```

### Case Timeline Table
```sql
case_timeline (
    id UUID PRIMARY KEY,
    case_id UUID REFERENCES cases(id),
    event_type VARCHAR(50), -- created, assigned, evidence_added, status_changed
    event_description TEXT,
    actor_type VARCHAR(20), -- agent, staff, system
    actor_id VARCHAR(100),
    previous_value VARCHAR(200),
    new_value VARCHAR(200),
    event_timestamp TIMESTAMP DEFAULT NOW()
)
```

### Case Decisions Table
```sql
case_decisions (
    id UUID PRIMARY KEY,
    case_id UUID REFERENCES cases(id),
    decision_type VARCHAR(50), -- investigation_complete, sar_required, close_case
    decision_maker_id UUID, -- staff member
    decision_rationale TEXT,
    supporting_evidence JSONB,
    regulatory_basis VARCHAR(200),
    decision_date TIMESTAMP DEFAULT NOW(),
    approved_by UUID, -- senior approver if required
    approval_date TIMESTAMP
)
```

## Workflow Management

### Evidence Collection Workflow
**Automatic Evidence Gathering**:
```
Case Created → Agent Identifies Evidence Sources → Database Queries Executed → 
Documents Retrieved → External Requests Initiated → Evidence Compiled → 
Analysis Triggered
```

**Evidence Types**:
- **Transaction Records**: All related customer transactions
- **Customer Documentation**: Onboarding documents, risk assessments
- **Communication Records**: Email, phone, written correspondence
- **Third-party Information**: Bank records, regulatory databases
- **External Intelligence**: Adverse media, court records

### Investigation Analysis Workflow
**Agent Analysis Process**:
```
Evidence Review → Pattern Identification → Risk Assessment → Regulatory Mapping → 
Conclusion Generation → Recommendation Formulation → HITL Review Trigger
```

**Analysis Outputs**:
- Evidence correlation matrix
- Timeline reconstruction
- Risk factor analysis
- Regulatory compliance assessment
- Investigation conclusions
- Action recommendations

### Decision Workflow
**HITL Decision Points**:
- Case closure without further action
- SAR filing requirement determination
- Regulatory notification decisions
- Customer relationship continuation
- Enhanced monitoring implementation
- Account closure recommendations

## API Endpoints

### Case Management APIs
```
POST /cases/create
- Create new investigation case
- Set priority and assignment rules
- Initialize evidence collection

GET /cases/{case_id}
- Retrieve complete case details
- Include timeline and evidence
- Show current status and assignments

PUT /cases/{case_id}/assign
- Assign case to investigator
- Update case status
- Trigger workflow notifications

POST /cases/{case_id}/evidence
- Add evidence to case
- Link related documents/data
- Update case progress
```

### Investigation APIs
```
POST /cases/{case_id}/analyze
- Trigger agent analysis
- Generate investigation report
- Identify decision points

GET /cases/{case_id}/timeline
- Retrieve case activity timeline
- Show all events and decisions
- Include agent and staff actions

POST /cases/{case_id}/decide
- Record investigation decision
- Require HITL approval
- Update case status
```

### Reporting APIs
```
GET /cases/dashboard
- Case management dashboard data
- Priority queue information
- Performance metrics

GET /cases/reports/sar-preparation
- Cases requiring SAR filing
- Evidence compilation status
- Regulatory submission tracking

POST /cases/reports/regulatory
- Generate regulatory reports
- Case statistics and outcomes
- Compliance metrics
```

## Integration Points

### Alert System Integration
**Alert-to-Case Conversion**:
- Automatic case creation from critical alerts
- Evidence inheritance from alert data
- Investigation workflow initiation
- Priority assignment based on alert severity

### Customer System Integration
**Customer Data Access**:
- Complete customer profile retrieval
- Transaction history analysis
- Risk score progression tracking
- Communication history access

### Regulatory System Integration
**External Reporting**:
- SAR submission to regulatory authorities
- Information request responses
- Examination document preparation
- Compliance reporting generation

## Performance Metrics

### Case Processing Metrics
- **Case Creation Time**: <5 minutes from alert
- **Evidence Collection Time**: <4 hours for automatic collection
- **Investigation Completion**: Within regulatory deadlines 100%
- **Case Assignment Time**: <1 hour for high priority cases

### Quality Metrics
- **Investigation Quality Score**: >95% regulatory acceptance
- **SAR Quality Rating**: >90% first-time approval
- **Evidence Completeness**: >98% of required evidence collected
- **Decision Accuracy**: <5% overturned on review

### Compliance Metrics
- **Regulatory Deadline Adherence**: 100%
- **Documentation Completeness**: 100%
- **Audit Trail Integrity**: 100%
- **External Request Response Time**: Within required timeframes

## HITL Workflow Integration

### Human Decision Requirements
**Mandatory Human Approval**:
- SAR filing decisions
- Customer relationship termination
- Regulatory reporting submissions
- Account closure recommendations
- Enhanced monitoring implementation

**Investigation Review Requirements**:
- Complex case analysis validation
- Cross-jurisdictional cases
- High-value transaction investigations
- PEP-related cases
- Regulatory inquiry responses

### Approval Workflow
```
Agent Recommendation → Supervisor Review → Senior Approval (if required) → 
Decision Implementation → Customer Notification → Regulatory Submission
```

## Reporting and Analytics

### Management Information Reporting
**Daily Reports**:
- Active case summary
- Priority queue status
- Agent productivity metrics
- SLA performance tracking

**Weekly Reports**:
- Case closure analysis
- Investigation outcome trends
- Resource utilization review
- Quality metrics dashboard

**Monthly Reports**:
- Regulatory compliance summary
- SAR filing statistics
- Customer impact analysis
- System performance review

### Regulatory Reporting
**SAR Submission Tracking**:
- Filing status monitoring
- Regulatory response tracking
- Follow-up requirement management
- Outcome documentation

**Examination Preparation**:
- Case file organization
- Evidence compilation
- Decision rationale documentation
- Compliance demonstration

## Audit and Compliance

### Complete Audit Trail
**Investigation Documentation**:
- All agent decisions and rationale
- Evidence collection methodology
- Human approval documentation
- External communication records

**Decision Justification**:
- Regulatory basis for decisions
- Risk assessment documentation
- Policy application evidence
- Precedent case references

### Data Retention
**Case File Retention**:
- Active cases: Indefinite retention
- Closed cases: 5 years minimum
- SAR-related cases: 7 years minimum
- Regulatory inquiries: 10 years minimum

## Future Enhancements

### Advanced Analytics
**Predictive Case Management**:
- Investigation outcome prediction
- Resource requirement forecasting
- Case complexity assessment
- Timeline optimization

### AI-Assisted Investigation
**Machine Learning Integration**:
- Evidence relevance scoring
- Pattern recognition enhancement
- Decision recommendation improvement
- Quality assurance automation