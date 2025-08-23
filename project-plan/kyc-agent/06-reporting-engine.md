# Reporting Engine

## Overview

The Reporting Engine generates comprehensive regulatory reports, management information, and compliance analytics. It integrates data from all system components to produce automated Suspicious Activity Reports (SARs), Currency Transaction Reports (CTRs), and management dashboards while ensuring regulatory compliance and audit trail integrity.

## Core Functionality

### Report Categories

#### Regulatory Reports
**Suspicious Activity Reports (SARs)**:
- FinCEN Form 109 (US) / SAR-SF (UK) compliance
- Automated narrative generation from case data
- Supporting evidence compilation
- Regulatory submission tracking
- Follow-up requirement management

**Currency Transaction Reports (CTRs)**:
- Automatic threshold breach detection
- Transaction aggregation across customers
- Multiple transaction linking
- Exemption management
- Batch submission processing

**Threshold Breach Reports**:
- Large cash transaction notifications
- Cross-border transaction reporting
- High-value precious metals transaction alerts
- Structured transaction pattern reports

#### Management Information Reports
**Daily Operations Reports**:
- New customer onboarding summary
- Transaction monitoring alerts
- Case investigation status
- Agent performance metrics
- System availability dashboard

**Weekly Risk Reports**:
- Customer risk distribution analysis
- Transaction volume trends
- Alert generation patterns
- Investigation outcome analysis
- Compliance metric tracking

**Monthly Compliance Reports**:
- Regulatory requirement adherence
- SAR filing statistics
- Customer due diligence completion
- Risk assessment accuracy
- Audit finding status

#### Performance Analytics
**Agent Performance Reports**:
- Processing speed metrics
- Decision accuracy rates
- Escalation frequency analysis
- Workload distribution
- Quality score tracking

**System Performance Reports**:
- Transaction processing volumes
- Alert generation rates
- False positive analysis
- System response times
- Integration service status

### Automated Report Generation

#### SAR Generation Workflow
```
Case Investigation Complete → Evidence Compilation → Agent Narrative Generation → 
Regulatory Template Mapping → Human Review Required → Management Approval → 
Regulatory Submission → Filing Status Tracking
```

**SAR Components**:
- **Subject Information**: Customer details from Onfido/Sumsub verification
- **Suspicious Activity Description**: Agent-generated narrative
- **Financial Transaction Details**: Transaction monitoring data
- **Supporting Evidence**: Case investigation materials
- **Regulatory Basis**: Applicable AML/CTF requirements

#### CTR Generation Workflow
```
Transaction Threshold Breach → Customer Aggregation → Report Generation → 
Automated Validation → Batch Processing → Regulatory Submission → 
Confirmation Tracking
```

## Database Schema

### Reports Table
```sql
reports (
    id UUID PRIMARY KEY,
    report_type VARCHAR(50), -- sar, ctr, management, performance
    report_category VARCHAR(50),
    report_title VARCHAR(200),
    report_status VARCHAR(20), -- draft, pending_review, approved, submitted
    generated_by VARCHAR(100), -- agent_id or system
    reviewed_by UUID, -- staff member ID
    approved_by UUID, -- senior staff member ID
    submission_reference VARCHAR(100),
    regulatory_deadline TIMESTAMP,
    report_data JSONB, -- structured report content
    file_path VARCHAR(500), -- generated report file
    created_at TIMESTAMP DEFAULT NOW(),
    submitted_at TIMESTAMP,
    updated_at TIMESTAMP DEFAULT NOW()
)
```

### SAR Reports Table
```sql
sar_reports (
    id UUID PRIMARY KEY,
    report_id UUID REFERENCES reports(id),
    case_id UUID REFERENCES cases(id),
    customer_id UUID REFERENCES customers(id),
    sar_type VARCHAR(50), -- individual, batch, continuing_activity
    suspicious_activity_type VARCHAR(100),
    total_transaction_amount DECIMAL(15,2),
    transaction_count INTEGER,
    activity_period_start TIMESTAMP,
    activity_period_end TIMESTAMP,
    narrative_summary TEXT,
    regulatory_basis TEXT,
    supporting_evidence JSONB,
    filing_institution VARCHAR(200),
    contact_information JSONB,
    created_at TIMESTAMP DEFAULT NOW()
)
```

### CTR Reports Table
```sql
ctr_reports (
    id UUID PRIMARY KEY,
    report_id UUID REFERENCES reports(id),
    customer_id UUID REFERENCES customers(id),
    transaction_date DATE,
    transaction_count INTEGER,
    total_cash_amount DECIMAL(15,2),
    aggregation_method VARCHAR(50), -- single, multiple_same_day, multiple_related
    transaction_details JSONB,
    exemption_applied BOOLEAN DEFAULT FALSE,
    exemption_reason VARCHAR(200),
    filing_institution VARCHAR(200),
    created_at TIMESTAMP DEFAULT NOW()
)
```

### Report Templates Table
```sql
report_templates (
    id UUID PRIMARY KEY,
    template_name VARCHAR(100),
    report_type VARCHAR(50),
    template_version VARCHAR(20),
    template_content JSONB, -- template structure and fields
    regulatory_standard VARCHAR(100), -- FinCEN, FCA, etc.
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)
```

## Agent Integration

### SAR Generation Agent
**Evidence Compilation**:
- Collect all case investigation materials
- Retrieve customer verification data from Onfido/Sumsub
- Compile transaction history and patterns
- Gather supporting documentation
- Link related cases and customers

**Narrative Generation**:
- Generate comprehensive activity description
- Explain suspicious behavior patterns
- Detail investigation findings
- Provide regulatory compliance basis
- Include risk assessment factors

**Tool Node Functions**:
- Database queries for evidence compilation
- Document retrieval and organization
- Template population and formatting
- Regulatory compliance validation

### CTR Generation Agent
**Transaction Aggregation**:
- Identify threshold breach transactions
- Aggregate related transactions
- Apply exemption rules
- Validate customer information
- Generate submission batches

**Automated Processing**:
- Daily batch processing schedules
- Multi-customer transaction linking
- Currency conversion calculations
- Duplicate detection and removal
- Submission file generation

## API Endpoints

### Report Generation APIs
```
POST /reports/sar/generate/{case_id}
- Generate SAR from investigation case
- Compile evidence and create narrative
- Route for human review and approval

POST /reports/ctr/generate
- Generate CTR for threshold breaches
- Process daily transaction batches
- Apply aggregation rules automatically

GET /reports/{report_id}
- Retrieve complete report details
- Include generation metadata
- Show approval workflow status

PUT /reports/{report_id}/approve
- Human approval for report submission
- Include approval rationale
- Trigger regulatory submission
```

### Analytics APIs
```
GET /reports/analytics/dashboard
- Real-time compliance dashboard
- Key performance indicators
- Alert and case summaries

GET /reports/analytics/performance
- Agent and system performance metrics
- Trend analysis and forecasting
- Quality score tracking

POST /reports/analytics/custom
- Generate custom analytics reports
- Flexible data querying
- Export capabilities
```

### Regulatory Submission APIs
```
POST /reports/submissions/sar
- Submit SAR to regulatory authorities
- Handle different jurisdiction requirements
- Track submission status

POST /reports/submissions/ctr
- Batch submit CTR reports
- Manage submission schedules
- Process confirmation responses

GET /reports/submissions/status
- Track all regulatory submissions
- Monitor response status
- Handle follow-up requirements
```

## Report Templates and Formats

### SAR Template Structure
```json
{
  "sar_template": {
    "header": {
      "report_type": "SAR",
      "submission_date": "{{current_date}}",
      "filing_institution": "{{company_name}}",
      "contact_person": "{{compliance_officer}}"
    },
    "subject_information": {
      "customer_id": "{{customer.id}}",
      "customer_name": "{{customer.full_name}}",
      "customer_type": "{{customer.type}}",
      "identification": "{{onfido_verification_data}}",
      "address": "{{customer.address}}",
      "date_of_birth": "{{customer.dob}}"
    },
    "suspicious_activity": {
      "activity_type": "{{investigation.activity_type}}",
      "activity_description": "{{agent_generated_narrative}}",
      "activity_period": "{{investigation.date_range}}",
      "transaction_summary": "{{transaction_aggregation}}",
      "total_amount": "{{investigation.total_amount}}"
    },
    "narrative": {
      "description": "{{agent_narrative}}",
      "supporting_facts": "{{evidence_summary}}",
      "regulatory_basis": "{{compliance_reasoning}}"
    }
  }
}
```

### CTR Template Structure
```json
{
  "ctr_template": {
    "header": {
      "report_type": "CTR",
      "transaction_date": "{{transaction.date}}",
      "filing_institution": "{{company_details}}"
    },
    "customer_information": {
      "customer_details": "{{customer_profile}}",
      "identification": "{{onfido_verification_summary}}",
      "address": "{{verified_address}}"
    },
    "transaction_details": {
      "transaction_type": "{{transaction.type}}",
      "amount": "{{transaction.amount}}",
      "currency": "{{transaction.currency}}",
      "account_information": "{{account_details}}",
      "aggregation_method": "{{aggregation_type}}"
    }
  }
}
```

## Regulatory Compliance Features

### Multi-Jurisdiction Support
**UK FCA Requirements**:
- SAR submission via UKFIU portal
- MLR 2017 compliance formatting
- Sterling currency reporting
- UK-specific suspicious activity categories

**US FinCEN Requirements**:
- BSA filing requirements
- FinCEN Form 109 compliance
- USD reporting standards
- CTR submission protocols

**EU Requirements**:
- 4th/5th AML Directive compliance
- FIU notification requirements
- Cross-border reporting obligations
- GDPR-compliant data handling

### Automated Compliance Validation
**Pre-Submission Checks**:
- Required field completion validation
- Regulatory format compliance
- Data accuracy verification
- Supporting evidence requirements
- Deadline compliance monitoring

**Quality Assurance**:
- Narrative quality scoring
- Evidence completeness assessment
- Regulatory standard alignment
- Historical comparison analysis
- Peer review recommendation

## Performance Metrics

### Report Generation Performance
- **SAR Generation Time**: <2 hours from case closure
- **CTR Generation Time**: <30 minutes from batch trigger
- **Report Accuracy Rate**: >98%
- **Regulatory Submission Success**: >99%
- **Deadline Compliance**: 100%

### Quality Metrics
- **SAR Acceptance Rate**: >95% first-time approval
- **CTR Processing Success**: >99%
- **Narrative Quality Score**: >8.5/10
- **Supporting Evidence Completeness**: >98%
- **Regulatory Feedback Score**: >9.0/10

### Operational Metrics
- **Daily Report Volume**: Scalable to 1000+ reports
- **Processing Queue Time**: <1 hour average
- **Human Review Time**: <4 hours for SAR approval
- **System Availability**: >99.9%

## Integration Points

### Case Management Integration
**Case-to-Report Workflow**:
- Automatic SAR initiation from case closure
- Evidence inheritance from investigation
- Timeline reconstruction for narratives
- Decision rationale documentation
- Outcome tracking and follow-up

### Transaction Monitoring Integration
**CTR Generation Triggers**:
- Real-time threshold breach detection
- Daily aggregation processing
- Multi-customer transaction linking
- Exemption rule application
- Batch processing optimization

### Customer Data Integration
**Verification Data Usage**:
- Onfido/Sumsub identity verification results
- Document authentication summaries
- Biometric verification confirmations
- Risk assessment integration
- Compliance screening results

## HITL Workflow Requirements

### Human Review Checkpoints
**Mandatory Review Points**:
- SAR narrative accuracy and completeness
- CTR data validation and submission
- Regulatory submission authorization
- Management report approval
- External report distribution

**Review Interface Features**:
- Side-by-side data comparison
- Evidence cross-referencing
- Regulatory requirement checklist
- Quality scoring dashboard
- Approval workflow tracking

## Data Visualization and Dashboards

### Executive Dashboard
**Key Performance Indicators**:
- Customer onboarding velocity
- Transaction monitoring effectiveness
- Investigation case resolution rates
- Regulatory compliance scores
- System performance metrics

### Compliance Dashboard
**Regulatory Metrics**:
- SAR filing volumes and trends
- CTR submission accuracy
- Investigation outcome analysis
- Alert resolution times
- Regulatory deadline tracking

### Operational Dashboard
**Daily Operations View**:
- Current case workload
- Agent performance metrics
- System alert status
- Processing queue lengths
- Service availability status

## Future Enhancements

### Advanced Analytics
**Predictive Reporting**:
- ML-powered narrative generation improvement
- Automated quality scoring
- Regulatory outcome prediction
- Resource requirement forecasting
- Performance optimization recommendations

### Enhanced Automation
**Workflow Optimization**:
- Intelligent report prioritization
- Automated evidence correlation
- Dynamic template adaptation
- Real-time compliance monitoring
- Regulatory change impact assessment