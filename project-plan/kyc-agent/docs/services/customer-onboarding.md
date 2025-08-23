# Customer Onboarding Service

## Service Overview

The Customer Onboarding Service orchestrates the complete customer lifecycle from initial application through final approval or rejection. This service coordinates with multiple agents and third-party services to ensure regulatory compliance while providing a smooth customer experience.

## Core Functionality

### Onboarding Workflow States
- **Initiated**: Customer starts application process
- **Document Collection**: Gathering required identity documents
- **Verification**: Identity and document verification in progress
- **Risk Assessment**: Calculating customer risk score
- **Compliance Screening**: Sanctions, PEP, and adverse media checks
- **Review**: Manual review if required (HITL)
- **Approved**: Customer cleared for trading
- **Rejected**: Application denied with reasons
- **Suspended**: Temporary hold pending additional information

### Document Requirements by Customer Type

#### Individual Customers
**Primary Identity Document** (One Required):
- Passport (preferred for international customers)
- Driver's License (domestic customers)
- National ID Card

**Address Verification** (One Required):
- Utility bill (less than 3 months old)
- Bank statement (less than 3 months old)
- Council tax bill
- Tenancy agreement

**Additional Requirements**:
- Source of funds declaration
- Employment details
- Expected trading volume

#### Corporate Customers
**Entity Documentation**:
- Certificate of Incorporation
- Articles of Association/Memorandum
- Share register
- Director register
- Beneficial ownership structure chart

**Director/Beneficial Owner Documentation**:
- Identity documents for all directors
- Identity documents for beneficial owners (>25% ownership)
- Address verification for all individuals

**Regulatory Documentation**:
- Business license (if applicable)
- Financial statements (if required)
- Audited accounts (for large corporations)

### Risk-Based Customer Due Diligence (CDD)

#### Standard CDD
**Triggers**:
- Individual customers with expected trading <£10,000/month
- Domestic customers from low-risk jurisdictions
- Straightforward business structures

**Requirements**:
- Basic identity verification
- Address verification
- Sanctions screening
- Simple source of funds declaration

#### Enhanced Due Diligence (EDD)
**Triggers**:
- PEP customers or family members
- High-risk jurisdiction customers
- Expected trading >£50,000/month
- Complex corporate structures
- Cash-intensive businesses

**Additional Requirements**:
- Source of wealth documentation
- Enhanced background checks
- Ongoing monitoring increased frequency
- Senior management approval required

### Integration Points

#### Identity Verification Services
**Primary**: Onfido Integration
- Document authentication
- Biometric verification
- PEP screening
- Sanctions checking

**Fallback**: Sumsub Integration
- Alternative verification provider
- Used when Onfido unavailable
- Similar functionality set

**Manual Fallback**: Human Review
- When both services unavailable
- Staff verification using checklists
- Four-eyes principle for approvals

#### Risk Scoring Service
**Customer Risk Factors**:
- Geographic risk (country of residence/nationality)
- Customer type (individual vs corporate)
- Product risk (precious metals trading)
- Channel risk (remote vs face-to-face)
- PEP status and level
- Business/occupation risk

**Risk Score Calculation**:
- Weighted factor model
- Score range: 1-100 (1 = lowest risk, 100 = highest risk)
- Thresholds: Low (1-30), Medium (31-70), High (71-100)

### Service API Endpoints

#### Customer Application Management
```
POST /onboarding/applications
- Create new customer application
- Initialize onboarding workflow

GET /onboarding/applications/{applicationId}
- Retrieve application status and details
- Return current workflow state

PUT /onboarding/applications/{applicationId}/documents
- Upload customer documents
- Trigger document verification workflow

POST /onboarding/applications/{applicationId}/submit
- Submit application for processing
- Trigger verification and screening
```

#### Status and Progress Tracking
```
GET /onboarding/applications/{applicationId}/status
- Current workflow state
- Required actions
- Progress percentage

GET /onboarding/applications/{applicationId}/timeline
- Historical state changes
- Processing timestamps
- Agent actions taken

POST /onboarding/applications/{applicationId}/notes
- Add internal notes
- Staff observations
- Follow-up requirements
```

### Business Rules Engine

#### Automatic Approval Criteria
**All conditions must be met**:
- Low risk score (1-30)
- Successful identity verification
- No sanctions/PEP matches
- No adverse media flags
- Complete documentation
- Standard jurisdiction (UK, EU, US, AU, CA)

#### Automatic Rejection Criteria
**Any condition triggers rejection**:
- Sanctions list match
- Document forgery detected
- High-risk jurisdiction + high risk score
- Multiple failed verification attempts
- Proven false information

#### Manual Review Triggers
**Escalation to human review**:
- Medium or high risk scores
- PEP matches
- Adverse media mentions
- Unusual business structures
- Incomplete verification results
- Document quality issues

### Integration with Agent Architecture

#### Agent Coordination
**Supervisor Agent Role**:
- Route new applications to appropriate specialists
- Monitor workflow progress
- Escalate stuck cases
- Coordinate between swarms

**Onboarding Swarm Responsibilities**:
- Identity Verification Agent: Document processing
- Document Collection Agent: Missing document follow-up
- Risk Scoring Agent: Customer risk assessment

### Error Handling and Recovery

#### Service Unavailability
**Onfido/Sumsub Downtime**:
- Queue applications for later processing
- Switch to manual verification workflows
- Notify customers of delays

**Database Connectivity Issues**:
- Cache application state locally
- Implement retry mechanisms
- Graceful degradation to read-only mode

#### Data Quality Issues
**Document Quality Problems**:
- Request document re-upload
- Provide quality guidance
- Offer alternative document types

**Verification Failures**:
- Multi-attempt policy (maximum 3 attempts)
- Escalate to human review after failures
- Clear rejection reasons provided

### Performance Metrics

#### Processing Metrics
- **Average Onboarding Time**: Target <24 hours for low-risk customers
- **Straight-Through Processing Rate**: Target >70%
- **Document Upload Success Rate**: Target >95%
- **Verification Success Rate**: Target >90%

#### Quality Metrics
- **False Positive Rate**: Target <5%
- **False Negative Rate**: Target <1%
- **Customer Satisfaction Score**: Target >4.0/5.0
- **Application Abandonment Rate**: Target <15%

### Data Storage Requirements

#### Application Data
- Customer personal information (encrypted)
- Document metadata and file references
- Workflow state and transitions
- Risk scores and calculations
- Verification results and timestamps

#### Audit Requirements
- Complete audit trail of all actions
- Decision reasoning documentation
- Staff user tracking
- Regulatory compliance evidence

### Security Considerations

#### Data Protection
- PII encryption at rest and in transit
- Access controls based on role
- Data retention policies (5 years minimum)
- Right to erasure implementation

#### Document Security
- Secure file upload with malware scanning
- Document encryption and access logging
- Watermarking for downloaded documents
- Secure disposal of rejected applications

### Regulatory Compliance

#### MLR 2017 Compliance
- Customer identification procedures
- Beneficial ownership identification
- Enhanced due diligence triggers
- Record keeping requirements

#### GDPR Compliance
- Lawful basis for processing
- Data minimization principles
- Subject access rights
- Privacy by design implementation

### Future Enhancements

#### Automation Opportunities
- AI-powered document quality assessment
- Automated risk score calibration
- Intelligent workflow routing
- Predictive application abandonment prevention

#### Integration Expansion
- Additional verification providers
- Bank account verification
- Digital identity solutions
- Blockchain-based identity verification