# Customer Onboarding Workflow

## Overview

The customer onboarding workflow orchestrates the complete customer lifecycle from initial application through final approval or rejection. All identity verification, document validation, sanctions screening, and PEP checks are handled exclusively through Onfido/Sumsub integrations with no manual verification processes.

## Workflow States

### Core States
- **Initiated**: Customer starts application process
- **Document Collection**: Gathering required identity documents
- **Onfido Processing**: Onfido/Sumsub verification in progress
- **Risk Assessment**: Internal risk scoring calculation
- **Compliance Review**: Agent review of verification results
- **HITL Approval**: Human approval for borderline cases
- **Approved**: Customer cleared for trading
- **Rejected**: Application denied with reasons
- **Additional Info Required**: More documents or information needed

## Customer Types and Requirements

### Individual Customers

#### Standard Requirements
**Primary Identity Document** (Onfido/Sumsub Processing):
- Passport (preferred for international customers)
- Driver's License (domestic customers)
- National ID Card

**Address Verification** (Onfido/Sumsub Processing):
- Utility bill (less than 3 months old)
- Bank statement (less than 3 months old)
- Council tax bill

**Additional Information** (Self-Declaration):
- Source of funds declaration
- Employment details
- Expected trading volume
- Purpose of precious metals investment

#### Enhanced Due Diligence (EDD) Triggers
- PEP status detected by Onfido/Sumsub
- High-risk jurisdiction customers
- Expected trading >£50,000/month
- Sanctions screening alerts
- Adverse media mentions

### Corporate Customers

#### Entity Documentation (Onfido/Sumsub Business Verification)
- Certificate of Incorporation
- Articles of Association/Memorandum
- Director register
- Beneficial ownership structure

#### Individual Verification (Each Director/Beneficial Owner >25%)
- Identity documents processed via Onfido/Sumsub
- Address verification documents
- PEP and sanctions screening

## Automated Processing Pipeline

### Onfido/Sumsub Integration Flow
```
Document Upload → Onfido API Call → Document Authentication → Biometric Verification → 
Sanctions Screening → PEP Check → Results Processing → Risk Score Update → Decision Router
```

#### Document Processing
**Automatic Validation**:
- Document authenticity verification
- Security feature detection
- Biographical data extraction
- Photo quality assessment
- Expiry date validation

**Biometric Verification**:
- Facial recognition matching
- Liveness detection
- Multiple angle comparison
- Age progression consideration

### Risk-Based Decision Engine

#### Automatic Approval Path (Green)
**All Conditions Met**:
- Onfido/Sumsub verification: PASSED
- Risk score: 1-30 (Low Risk)
- Sanctions screening: CLEAR
- PEP screening: CLEAR
- Adverse media: CLEAR
- Document quality: HIGH
- Jurisdiction: Standard (UK, EU, US, AU, CA)

**Processing Time**: <15 minutes
**Action**: Automatic approval, welcome email sent

#### Manual Review Path (Amber)
**Triggers**:
- Risk score: 31-70 (Medium Risk)
- Document quality: MEDIUM
- Onfido/Sumsub: PARTIAL VERIFICATION
- Minor adverse media mentions
- Complex corporate structures
- Unusual source of funds

**Processing Time**: <24 hours
**Action**: HITL review required

#### Enhanced Review Path (Red)  
**Triggers**:
- Risk score: 71-100 (High Risk)
- PEP matches detected
- Sanctions screening alerts
- Significant adverse media
- High-risk jurisdictions
- Document quality: LOW

**Processing Time**: <72 hours
**Action**: Senior compliance officer review

#### Automatic Rejection Path (Black)
**Immediate Rejection**:
- Sanctions list match (OFAC, UN, EU, UK)
- Document forgery detected
- Failed liveness detection (multiple attempts)
- Prohibited jurisdiction
- Proven false information

**Action**: Immediate rejection, compliance alert generated

## Agent Orchestration

### Supervisor Agent Role
**Workflow Coordination**:
- Monitor Onfido/Sumsub webhook responses
- Calculate internal risk scores
- Route cases based on verification results
- Coordinate with specialist swarms
- Manage state transitions

### Onboarding Swarm Responsibilities

#### Document Collection Agent
**Functions**:
- Guide customers through upload process
- Monitor document submission status
- Request missing documents
- Coordinate with Onfido/Sumsub APIs

**Tool Node Access**:
- Customer communication templates
- Document requirement checklists
- Upload status tracking
- Onfido/Sumsub session management

#### Risk Assessment Agent
**Functions**:
- Calculate customer risk scores
- Assess verification results
- Analyze jurisdiction risks
- Evaluate business purpose

**Risk Scoring Factors**:
- Geographic risk (residence/nationality)
- Customer type (individual/corporate)
- Source of funds risk
- Transaction volume expectations
- PEP/sanctions status from Onfido/Sumsub

#### Compliance Review Agent
**Functions**:
- Review Onfido/Sumsub results
- Assess overall compliance status
- Generate approval recommendations
- Flag cases for human review

**Decision Logic**:
- Verification completeness assessment
- Risk tolerance evaluation
- Regulatory requirement compliance
- Business rule application

## API Integration Points

### Onfido Webhook Processing
```
POST /webhooks/onfido/document-uploaded
POST /webhooks/onfido/document-processed  
POST /webhooks/onfido/report-completed
POST /webhooks/onfido/check-completed
```

### Sumsub Webhook Processing
```
POST /webhooks/sumsub/applicant-created
POST /webhooks/sumsub/applicant-pending
POST /webhooks/sumsub/applicant-completed
POST /webhooks/sumsub/applicant-rejected
```

### Internal Workflow Endpoints
```
POST /onboarding/applications/create
GET /onboarding/applications/{id}/status
PUT /onboarding/applications/{id}/documents
POST /onboarding/applications/{id}/risk-assessment
POST /onboarding/applications/{id}/approve
POST /onboarding/applications/{id}/reject
```

## HITL Approval Workflow

### Manual Review Triggers
**Technical Issues**:
- Onfido/Sumsub inconclusive results
- Document quality borderline cases
- Biometric verification partial matches
- System processing errors

**Business Decision Points**:
- Medium/high risk score customers
- Unusual business structures
- Significant transaction volumes
- Regulatory edge cases

### Approval Interface Requirements
**Review Dashboard**:
- Complete customer profile display
- Onfido/Sumsub results summary
- Risk assessment breakdown
- Document viewer with annotations
- Decision reasoning templates
- Approval/rejection workflows

**Required Information Display**:
- Verification service results
- Risk score components
- Regulatory screening status
- Business justification
- Precedent case references

## Data Storage Requirements

### Customer Master Record
```sql
customers (
    id UUID PRIMARY KEY,
    application_date TIMESTAMP,
    customer_type VARCHAR(20), -- individual, corporate
    verification_status VARCHAR(20), -- pending, verified, rejected
    risk_score INTEGER, -- 1-100
    onfido_applicant_id VARCHAR(100),
    sumsub_applicant_id VARCHAR(100),
    approval_status VARCHAR(20), -- approved, rejected, pending
    approved_by UUID, -- staff member ID
    approval_date TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)
```

### Verification Results Storage
```sql
verification_results (
    id UUID PRIMARY KEY,
    customer_id UUID REFERENCES customers(id),
    service_provider VARCHAR(20), -- onfido, sumsub
    verification_type VARCHAR(50), -- document, biometric, sanctions, pep
    result_status VARCHAR(20), -- passed, failed, pending, error
    result_data JSONB, -- full API response
    processed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
)
```

## Performance Metrics

### Processing Speed Targets
- **Document Upload to Processing**: <2 minutes
- **Onfido/Sumsub Verification**: <10 minutes (depends on service)
- **Risk Assessment**: <1 minute
- **Automatic Approval**: <15 minutes total
- **Manual Review**: <24 hours

### Quality Metrics
- **Straight-Through Processing Rate**: >70% for low-risk customers
- **Onfido/Sumsub Success Rate**: >95%
- **False Positive Rate**: <5%
- **Customer Abandonment Rate**: <15%

### Compliance Metrics
- **Verification Coverage**: 100% of customers
- **Sanctions Screening Coverage**: 100%
- **Audit Trail Completeness**: 100%
- **Regulatory Finding Rate**: 0%

## Error Handling

### Onfido/Sumsub Service Issues
**Service Downtime**:
- Queue verification requests
- Switch to backup service (Onfido ↔ Sumsub)
- Notify customers of delays
- Escalate to manual review if extended

**API Errors**:
- Retry mechanisms with exponential backoff
- Error logging and alerting
- Graceful degradation procedures
- Customer communication about issues

### Document Quality Issues
**Poor Quality Uploads**:
- Automatic quality assessment via Onfido/Sumsub
- Customer guidance for re-upload
- Alternative document type suggestions
- Multiple attempt tracking (max 3 per document type)

## Regulatory Compliance

### MLR 2017 Requirements
**Customer Identification Procedures**:
- Adequate verification measures via Onfido/Sumsub
- Risk-appropriate verification levels
- Beneficial ownership identification
- Record keeping (5 years minimum)

### GDPR Compliance
**Data Processing**:
- Lawful basis for verification processing
- Data minimization via service providers
- Subject access rights coordination
- Secure data transmission and storage

## Future Enhancements

### Automation Opportunities
- AI-powered risk score calibration
- Predictive application abandonment prevention
- Intelligent document guidance
- Dynamic verification requirement adjustment

### Service Expansion
- Additional verification providers
- Blockchain identity verification
- Digital identity wallet integration
- Real-time sanctions list updates