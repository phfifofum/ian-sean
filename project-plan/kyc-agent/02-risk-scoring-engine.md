# Risk Scoring Engine

## Overview

The Risk Scoring Engine provides dynamic, multi-factor risk assessment for all customers throughout their lifecycle. It integrates with Onfido/Sumsub verification results and combines internal business logic to generate comprehensive risk scores that drive automated decision-making and manual review requirements.

## Risk Assessment Framework

### Risk Score Range
- **Score Range**: 1-100 (1 = lowest risk, 100 = highest risk)
- **Risk Categories**:
  - Low Risk: 1-30 (Green path - automated processing)
  - Medium Risk: 31-70 (Amber path - enhanced review)
  - High Risk: 71-100 (Red path - manual approval required)

### Risk Factor Categories

#### Geographic Risk (Weight: 25%)
**Country Risk Assessment**:
- **Low Risk (1-3)**: UK, EU, US, Canada, Australia, New Zealand, Japan, Singapore
- **Medium Risk (4-6)**: Most developed nations not in low risk category
- **High Risk (7-10)**: FATF grey list countries, developing nations with AML concerns
- **Prohibited (Auto-reject)**: FATF blacklist countries, sanctioned jurisdictions

**Data Sources**:
- FATF country assessments
- World Bank governance indicators
- Transparency International corruption index
- Basel AML Index ratings

#### Customer Type Risk (Weight: 20%)
**Individual Customers**:
- **Standard Individual**: Base score 2
- **High Net Worth Individual**: Base score 4
- **PEP (Politically Exposed Person)**: Base score 8
- **PEP Family/Close Associate**: Base score 6

**Corporate Customers**:
- **Simple Corporate Structure**: Base score 3
- **Complex Corporate Structure**: Base score 6
- **Trust/Foundation**: Base score 7
- **Bearer Share Structure**: Base score 9

#### Product/Service Risk (Weight: 15%)
**Precious Metals Trading**:
- **Standard Bullion Trading**: Base score 3
- **High-Value Transactions (>£100k)**: Base score 5
- **Frequent Trading (>10 transactions/month)**: Base score 4
- **Cash Transactions**: Base score 8
- **Numismatic/Rare Coins**: Base score 6

#### Channel Risk (Weight: 10%)
**Onboarding Method**:
- **Digital Onboarding + Onfido/Sumsub**: Base score 2
- **Introduced Business**: Base score 4
- **Face-to-face Onboarding**: Base score 1
- **Third-party Agent**: Base score 5

#### Occupation/Business Risk (Weight: 15%)
**Low Risk Occupations** (Score 1-2):
- Regulated professionals (lawyers, accountants, doctors)
- Government employees
- Large corporation employees
- Established business owners

**Medium Risk Occupations** (Score 3-5):
- Small business owners
- Self-employed individuals
- Real estate professionals
- Art/antique dealers

**High Risk Occupations** (Score 6-8):
- Money services businesses
- Cash-intensive businesses
- Import/export businesses
- Precious metals dealers

#### Verification Results Risk (Weight: 15%)
**Onfido/Sumsub Results Integration**:
- **All Checks Passed**: Base score 1
- **Minor Flags**: Base score 3
- **Document Quality Issues**: Base score 5
- **Partial Verification**: Base score 7
- **Multiple Failed Attempts**: Base score 8

**PEP/Sanctions Results**:
- **Clear**: No additional score
- **PEP Match**: +15 points
- **Sanctions Alert (Resolved)**: +10 points
- **Adverse Media (Minor)**: +5 points
- **Adverse Media (Significant)**: +15 points

## Risk Score Calculation

### Weighted Scoring Algorithm
```python
def calculate_risk_score(customer_data, verification_results):
    # Base score calculation using weighted factors
    geographic_score = assess_geographic_risk(customer_data.country) * 0.25
    customer_type_score = assess_customer_type(customer_data.type) * 0.20
    product_score = assess_product_risk(customer_data.intended_use) * 0.15
    channel_score = assess_channel_risk(customer_data.onboarding_method) * 0.10
    occupation_score = assess_occupation_risk(customer_data.occupation) * 0.15
    verification_score = assess_verification_risk(verification_results) * 0.15
    
    base_score = (geographic_score + customer_type_score + product_score + 
                  channel_score + occupation_score + verification_score)
    
    # Apply risk multipliers
    final_score = apply_risk_multipliers(base_score, customer_data, verification_results)
    
    # Ensure score stays within bounds
    return min(100, max(1, final_score))
```

### Risk Multipliers and Adjustments

#### PEP Status Multipliers
- **Domestic PEP**: Score × 1.3
- **Foreign PEP**: Score × 1.5
- **International Organization PEP**: Score × 1.4
- **PEP Family Member**: Score × 1.2
- **PEP Close Associate**: Score × 1.15

#### Transaction Volume Adjustments
- **Expected Volume <£10k/month**: No adjustment
- **Expected Volume £10k-£50k/month**: +5 points
- **Expected Volume £50k-£200k/month**: +10 points
- **Expected Volume >£200k/month**: +20 points

#### Adverse Media Impact
- **Minor Mentions**: +5 points
- **Financial Crime Related**: +15 points
- **Serious Criminal Activity**: +25 points
- **Terrorism Related**: Auto-reject

## Integration with Onfido/Sumsub

### Verification Result Processing
**Document Verification Integration**:
```python
def process_onfido_results(onfido_response):
    risk_factors = {
        'document_authenticity': assess_document_risk(onfido_response.document_report),
        'facial_similarity': assess_biometric_risk(onfido_response.facial_similarity_report),
        'identity_enhancement': assess_identity_risk(onfido_response.identity_enhanced_report),
        'watchlist_screening': assess_screening_risk(onfido_response.watchlist_report)
    }
    return calculate_verification_risk_score(risk_factors)
```

**Real-time Score Updates**:
- Webhook integration for immediate score recalculation
- Version tracking for score changes
- Audit trail for all risk assessments
- Automated routing based on updated scores

### Enhanced Screening Integration
**PEP and Sanctions Screening**:
- Direct integration with Onfido/Sumsub screening results
- Automatic score adjustment based on match types
- False positive handling and score recalibration
- Ongoing monitoring integration

## Agent Integration

### Risk Assessment Agent
**Tool Node Functions**:
- Customer data retrieval for scoring
- Onfido/Sumsub result processing
- Risk score calculation and storage
- Historical risk trend analysis

**Agent Reasoning**:
- Interpret complex risk factor combinations
- Identify unusual risk patterns
- Generate risk justification narratives
- Recommend risk mitigation measures

### Dynamic Risk Monitoring
**Ongoing Risk Assessment**:
- Transaction-based risk score updates
- Behavioral pattern analysis
- Periodic risk score recalibration
- Event-driven risk reassessment

## Database Schema

### Risk Scores Table
```sql
risk_scores (
    id UUID PRIMARY KEY,
    customer_id UUID REFERENCES customers(id),
    score_version INTEGER,
    total_score INTEGER CHECK (total_score >= 1 AND total_score <= 100),
    geographic_score DECIMAL(5,2),
    customer_type_score DECIMAL(5,2),
    product_score DECIMAL(5,2),
    channel_score DECIMAL(5,2),
    occupation_score DECIMAL(5,2),
    verification_score DECIMAL(5,2),
    risk_multipliers JSONB,
    calculation_date TIMESTAMP DEFAULT NOW(),
    calculated_by VARCHAR(50), -- 'system' or agent_id
    onfido_check_id VARCHAR(100),
    sumsub_applicant_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW()
)
```

### Risk Factors Table
```sql
risk_factors (
    id UUID PRIMARY KEY,
    risk_score_id UUID REFERENCES risk_scores(id),
    factor_type VARCHAR(50),
    factor_name VARCHAR(100),
    factor_value VARCHAR(200),
    risk_contribution DECIMAL(5,2),
    confidence_level VARCHAR(20), -- high, medium, low
    data_source VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
)
```

## API Endpoints

### Risk Assessment APIs
```
POST /risk/assess/{customer_id}
- Trigger comprehensive risk assessment
- Include Onfido/Sumsub results
- Return detailed risk breakdown

GET /risk/score/{customer_id}
- Retrieve current risk score
- Include score history and trends
- Show risk factor breakdown

PUT /risk/override/{customer_id}
- Manual risk score override (HITL required)
- Include justification and approval
- Maintain audit trail

POST /risk/recalculate/{customer_id}
- Trigger risk score recalculation
- Based on new information/transactions
- Update routing if needed
```

### Webhook Endpoints
```
POST /webhooks/risk/onfido-update
- Process Onfido verification updates
- Recalculate risk scores automatically
- Trigger workflow updates

POST /webhooks/risk/transaction-update
- Process transaction-based risk changes
- Update risk scores dynamically
- Generate alerts if thresholds exceeded
```

## Risk-Based Decision Matrix

### Automated Decisions
**Low Risk (1-30)**:
- Automatic approval for standard applications
- Standard monitoring frequency
- Self-service portal access
- Standard transaction limits

**Medium Risk (31-70)**:
- Enhanced due diligence required
- Manual review for approvals
- Increased monitoring frequency
- Reduced transaction limits until verification

**High Risk (71-100)**:
- Senior management approval required
- Continuous monitoring
- Restricted product access
- Enhanced transaction reporting

## Performance Metrics

### Accuracy Metrics
- **Predictive Accuracy**: >85% correlation with actual risk events
- **False Positive Rate**: <10% for medium/high risk classifications
- **Score Stability**: <5% variance on recalculation without new data
- **Processing Speed**: <2 seconds for standard risk calculation

### Calibration Metrics
- **Risk Distribution**: Target 60% low, 30% medium, 10% high risk
- **Outcome Tracking**: Monitor actual risk events vs predicted scores
- **Model Performance**: Quarterly recalibration based on outcomes
- **Regulatory Alignment**: 100% compliance with risk appetite statements

## Compliance and Audit

### Regulatory Requirements
**MLR 2017 Risk Assessment**:
- Customer risk assessment documentation
- Risk-appropriate measures implementation
- Enhanced due diligence triggers
- Risk assessment record keeping

### Audit Trail Requirements
**Score Calculation Audit**:
- All input factors logged with sources
- Calculation methodology version tracking
- Manual overrides with justification
- Decision outcome tracking

## Model Governance

### Risk Model Validation
**Regular Model Testing**:
- Monthly performance review
- Quarterly recalibration
- Annual model validation
- Regulatory model approval process

### Continuous Improvement
**Machine Learning Integration**:
- Historical outcome analysis
- Pattern recognition for score optimization
- False positive/negative reduction
- Dynamic weight adjustment based on performance

## Future Enhancements

### Advanced Risk Modeling
- **Machine Learning Models**: Neural networks for complex pattern recognition
- **Behavioral Analytics**: Transaction pattern risk scoring
- **Network Analysis**: Relationship-based risk propagation
- **Predictive Risk Modeling**: Forward-looking risk assessments

### External Data Integration
- **Credit Bureau Data**: Financial behavior indicators
- **Open Banking Data**: Real-time financial information
- **Social Media Analysis**: Reputational risk assessment
- **Blockchain Analysis**: Cryptocurrency transaction risk