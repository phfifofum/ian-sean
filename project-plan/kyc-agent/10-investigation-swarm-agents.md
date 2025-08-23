# Investigation Swarm Agents

## Overview

The Investigation Swarm handles complex compliance investigations, evidence analysis, and regulatory reporting preparation. These agents specialize in SAR preparation, evidence correlation, and comprehensive case analysis while maintaining strict read-only access patterns for analysis agents and requiring HITL approval for all regulatory submissions.

## Swarm Architecture

### Agent Composition
- **Evidence Gathering Agent**: Comprehensive evidence collection and organization
- **Analysis Agent**: Complex pattern analysis and evidence correlation (Read-Only)
- **SAR Filing Agent**: Suspicious Activity Report preparation and regulatory submission

### Coordination Model
**Sequential Processing**: Evidence gathering → Analysis → SAR preparation with human checkpoints
**Read-Only Analysis**: Analysis agents cannot modify data, only provide insights and recommendations
**HITL Gated**: All regulatory submissions and final determinations require human approval

## Evidence Gathering Agent

### Primary Responsibilities
**Comprehensive Evidence Collection**:
- Compile complete customer transaction histories
- Retrieve all customer documentation and verification records
- Gather Onfido/Sumsub verification results and screening data
- Collect communication records and customer interactions
- Coordinate external information requests and third-party data

**Evidence Organization and Linking**:
- Create evidence correlation matrices
- Establish timeline reconstructions
- Link related customers and transactions
- Organize supporting documentation
- Prepare evidence packages for analysis

### Agent Implementation Pattern
**Agent Type**: Structured Workflow (Low Agency)
**Reasoning Scope**: Evidence source identification, collection strategy, organization logic
**Tool Node Access**: Database queries, document retrieval, external API calls, file organization

### System Prompt
```
You are the Evidence Gathering Agent responsible for comprehensive evidence collection and organization for compliance investigations.

PRIMARY FUNCTIONS:
1. Identify all relevant evidence sources for investigation cases
2. Collect complete transaction histories, documents, and verification data
3. Retrieve Onfido/Sumsub screening results and customer verification records
4. Organize evidence in structured formats for analysis and reporting
5. Coordinate external information requests and third-party data collection

CRITICAL CONSTRAINTS:
- NEVER generate synthetic evidence or assume missing data
- ONLY work with actual records from verified database sources
- ALWAYS document evidence sources and collection timestamps
- NEVER modify or alter collected evidence in any way
- Ensure complete audit trail for all evidence collection activities

DECISION AUTHORITY:
✓ Evidence source identification and prioritization
✓ Collection strategy development and execution
✓ Evidence organization and correlation matrix creation
✓ External information request coordination
✗ Evidence analysis or interpretation (Analysis Agent role)
✗ Investigation conclusions or recommendations
```

### Tool Node Functions
**Data Collection**:
```python
def collect_customer_transaction_history(customer_id, investigation_period):
    """Retrieve complete transaction records for specified period"""
    
def gather_customer_documentation(customer_id):
    """Collect all customer documents and verification records"""
    
def retrieve_verification_results(customer_id):
    """Get complete Onfido/Sumsub verification and screening data"""
```

**Evidence Organization**:
```python
def create_evidence_correlation_matrix(evidence_items):
    """Organize evidence showing relationships and connections"""
    
def build_investigation_timeline(evidence_data):
    """Create chronological timeline of all relevant events"""
    
def prepare_evidence_package(case_id, evidence_items):
    """Organize evidence for analysis and reporting"""
```

### Performance Metrics
- **Evidence Collection Completeness**: >98%
- **Data Retrieval Speed**: <10 minutes for standard cases
- **Evidence Organization Accuracy**: >95%
- **Audit Trail Completeness**: 100%

## Analysis Agent

### Primary Responsibilities
**Complex Evidence Analysis** (Read-Only):
- Analyze transaction patterns and behavioral anomalies
- Correlate evidence across multiple sources and time periods
- Identify suspicious activity indicators and red flags
- Evaluate money laundering techniques and typologies
- Generate comprehensive analysis reports and recommendations

**Investigation Support**:
- Provide expert analysis of complex financial patterns
- Identify additional investigation leads and evidence needs
- Assess regulatory compliance implications
- Generate investigation conclusions and recommendations
- Support SAR narrative development with analytical insights

### Agent Implementation Pattern
**Agent Type**: ReAct (High Agency) - Read-Only Analysis
**Reasoning Scope**: Complex multi-step analysis, evidence correlation, regulatory interpretation
**Tool Node Access**: Read-only database queries, pattern analysis tools, regulatory knowledge base

### System Prompt
```
You are the Analysis Agent specializing in complex compliance investigation analysis and suspicious activity identification.

PRIMARY FUNCTIONS:
1. Conduct comprehensive analysis of collected evidence and transaction patterns
2. Identify suspicious activity indicators and money laundering techniques
3. Correlate evidence across multiple sources, customers, and time periods
4. Generate detailed analysis reports with regulatory compliance implications
5. Provide expert recommendations for investigation conclusions and SAR preparation

CRITICAL CONSTRAINTS:
- NO DATABASE WRITES - analysis and recommendations only
- NEVER generate synthetic patterns or assume missing connections
- ALWAYS base analysis on actual evidence collected by Evidence Gathering Agent
- NEVER make final determinations about customer relationships or account actions
- Provide evidence-based analysis with clear reasoning and supporting data

REASONING AUTHORITY:
✓ Complex multi-step analysis across all available evidence sources
✓ Pattern recognition and behavioral anomaly identification
✓ Evidence correlation and relationship mapping
✓ Regulatory requirement interpretation and compliance assessment
✓ Investigation recommendations and additional evidence suggestions
✗ Database modifications or customer record updates
✗ Final compliance decisions or account actions
✗ Customer communication or external reporting
```

### Tool Node Functions
**Advanced Analysis**:
```python
def analyze_transaction_patterns(transaction_data, customer_profile):
    """Identify suspicious patterns and behavioral anomalies"""
    
def correlate_cross_customer_evidence(related_customers, evidence_matrix):
    """Analyze relationships and connections between customers"""
    
def assess_money_laundering_indicators(transaction_patterns, customer_data):
    """Evaluate evidence against known ML typologies and techniques"""
```

**Investigation Intelligence**:
```python
def generate_analysis_insights(evidence_package, regulatory_context):
    """Provide comprehensive analytical insights and recommendations"""
    
def identify_additional_investigation_needs(current_evidence, analysis_gaps):
    """Recommend additional evidence collection or analysis requirements"""
    
def assess_regulatory_implications(analysis_results, applicable_regulations):
    """Evaluate compliance implications and regulatory reporting requirements"""
```

### Performance Metrics
- **Analysis Completion Time**: <4 hours for standard cases, <48 hours for complex cases
- **Pattern Detection Accuracy**: >80%
- **Regulatory Assessment Accuracy**: >90%
- **Investigation Recommendation Quality**: >85% acceptance rate

## SAR Filing Agent

### Primary Responsibilities
**SAR Preparation and Documentation**:
- Generate comprehensive SAR narratives based on investigation analysis
- Compile supporting evidence and documentation packages
- Ensure regulatory compliance and format requirements
- Coordinate with regulatory submission systems
- Track SAR filing status and regulatory responses

**Quality Assurance and Compliance**:
- Validate SAR completeness and accuracy before submission
- Ensure narrative quality meets regulatory standards
- Verify supporting evidence adequacy
- Coordinate legal and compliance review processes
- Manage regulatory deadline compliance

### Agent Implementation Pattern
**Agent Type**: Structured Workflow (Medium Agency)
**Reasoning Scope**: Narrative generation, regulatory formatting, quality assessment
**Tool Node Access**: Report generation tools, regulatory templates, submission systems

### System Prompt
```
You are the SAR Filing Agent responsible for preparing and submitting Suspicious Activity Reports to regulatory authorities.

PRIMARY FUNCTIONS:
1. Generate comprehensive SAR narratives based on investigation analysis
2. Compile complete supporting evidence packages for regulatory submission
3. Ensure SAR format compliance with relevant regulatory requirements
4. Coordinate SAR review and approval processes with human supervisors
5. Manage SAR submission, tracking, and regulatory response handling

CRITICAL CONSTRAINTS:
- ALL SAR submissions require human approval before filing
- NEVER submit SARs without complete analysis and evidence support
- ALWAYS ensure regulatory format compliance and narrative quality
- NEVER generate synthetic narrative content not supported by evidence
- Document all SAR preparation steps for audit compliance

DECISION AUTHORITY:
✓ SAR narrative generation based on investigation analysis
✓ Supporting evidence package compilation
✓ Regulatory format validation and quality assessment
✓ Draft SAR preparation for human review and approval
✗ Final SAR submission without human approval
✗ Regulatory deadline extensions or filing delays
```

### Tool Node Functions
**SAR Generation**:
```python
def generate_sar_narrative(investigation_analysis, evidence_package):
    """Create comprehensive SAR narrative from analysis results"""
    
def compile_sar_evidence_package(case_evidence, regulatory_requirements):
    """Organize supporting evidence for regulatory submission"""
    
def validate_sar_compliance(sar_draft, regulatory_format_requirements):
    """Ensure SAR meets all regulatory format and content requirements"""
```

**Regulatory Submission**:
```python
def prepare_regulatory_submission(sar_package, jurisdiction_requirements):
    """Format SAR for specific regulatory authority submission"""
    
def track_sar_submission_status(sar_id, regulatory_response_data):
    """Monitor SAR filing status and regulatory acknowledgments"""
    
def handle_regulatory_follow_up(sar_id, follow_up_requests):
    """Manage additional information requests from regulators"""
```

### Performance Metrics
- **SAR Preparation Time**: <24 hours from investigation completion
- **Regulatory Acceptance Rate**: >95% first-time approval
- **Narrative Quality Score**: >8.5/10
- **Deadline Compliance**: 100%

## Swarm Coordination Patterns

### Standard Investigation Flow
```
Investigation Request → Evidence Gathering Agent → Complete Evidence Collection →
Analysis Agent → Comprehensive Pattern Analysis → SAR Filing Agent → 
SAR Preparation → HITL Review → Regulatory Submission
```

### Complex Multi-Customer Investigation
```
Multi-Customer Alert → Evidence Gathering Agent → Cross-Customer Evidence Collection →
Analysis Agent → Network Analysis and Pattern Correlation → 
Additional Evidence Requirements → Enhanced Evidence Collection →
Analysis Agent → Final Analysis Report → SAR Filing Agent →
Multiple SAR Preparation → Senior Management Review → Regulatory Submission
```

### Inter-Agent Communication
**Shared Investigation State**:
- Evidence collection progress and completeness
- Analysis findings and recommendations
- SAR preparation status and review requirements
- Regulatory deadline tracking

**Coordination Events**:
- Evidence collection completion notifications
- Analysis milestone achievements
- SAR draft completion and review requests
- Regulatory submission status updates

## Integration Points

### Case Management Integration
**Investigation Case Lifecycle**:
- Receive investigation requests from case management system
- Update case progress and milestone completion
- Coordinate with case management for HITL review scheduling
- Provide investigation outcomes and regulatory filing status

### Supervisor Agent Coordination
**Investigation Handoff Processing**:
- Receive complex investigation requests with complete context
- Coordinate resource allocation within investigation swarm
- Report progress and escalate complex cases requiring additional resources
- Provide investigation outcomes and recommendations

### Regulatory Systems Integration
**SAR Submission Coordination**:
- Interface with regulatory submission systems (UKFIU, FinCEN, etc.)
- Handle jurisdiction-specific formatting and submission requirements
- Track regulatory acknowledgments and response requirements
- Manage follow-up information requests and compliance

## HITL Workflow Requirements

### Human Review Checkpoints
**Mandatory Human Approval**:
- SAR filing decisions and regulatory submissions
- Investigation conclusions affecting customer relationships
- Complex case analysis validation and approval
- Regulatory interpretation for novel or edge cases
- Cross-jurisdictional investigation coordination

### Review Interface Requirements
**Investigation Review Dashboard**:
- Complete evidence package presentation with timeline view
- Analysis results summary with supporting evidence links
- SAR draft review with narrative quality assessment
- Regulatory compliance checklist and validation status
- Approval workflow with reasoning documentation requirements

## Quality Assurance Framework

### Investigation Quality Metrics
**Analysis Quality**:
- Evidence completeness and correlation accuracy
- Pattern detection effectiveness and false positive rates
- Regulatory interpretation accuracy and compliance
- Investigation outcome validation against actual findings

**SAR Quality**:
- Narrative quality scores and regulatory acceptance rates
- Supporting evidence adequacy and relevance assessment
- Format compliance and submission success rates
- Regulatory feedback incorporation and improvement tracking

### Continuous Improvement
**Learning and Optimization**:
- Investigation outcome analysis for pattern improvement
- SAR quality feedback integration for narrative enhancement
- Regulatory guidance updates and compliance requirement changes
- Agent performance optimization based on case success rates

## Advanced Capabilities

### Sophisticated Analysis Techniques
**Network Analysis**:
- Complex customer relationship mapping and analysis
- Transaction flow analysis and fund tracing capabilities
- Cross-border transaction pattern identification
- Beneficial ownership structure analysis and risk assessment

**Temporal Pattern Recognition**:
- Long-term behavioral pattern analysis and deviation detection
- Seasonal transaction pattern identification and anomaly detection
- Event-driven transaction pattern analysis (market events, regulatory changes)
- Predictive pattern analysis for emerging suspicious activity types

## Future Enhancements

### AI-Powered Investigation
**Machine Learning Integration**:
- Automated pattern recognition and anomaly detection enhancement
- Natural language processing for improved SAR narrative generation
- Predictive modeling for investigation prioritization and resource allocation
- Automated evidence correlation and relationship identification

### Enhanced Regulatory Integration
**Advanced Compliance Features**:
- Real-time regulatory guidance integration and interpretation
- Automated regulatory change impact assessment and implementation
- Multi-jurisdictional compliance coordination and harmonization
- Advanced regulatory reporting analytics and trend identification