# KYC Agent System

A comprehensive Know Your Customer (KYC) agent system built with LangGraph, implementing advanced AI-powered compliance automation with human oversight and interactive query capabilities.

## 🏗️ System Architecture

### Master Supervisor Pattern
The system uses a hierarchical supervisor architecture with intelligent routing and handoff protocols:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           MASTER SUPERVISOR                                 │
│                    (Intelligent Request Routing)                           │
│                                                                             │
│  • Request Classification & Risk Assessment                                 │
│  • Supervisor Selection & Task Coordination                                │
│  • ReAct Pattern Decision Making                                           │
│  • Human-in-the-Loop (HITL) Escalation                                     │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌──────▼──────┐ ┌────────▼────────┐
│  ONBOARDING   │ │ MONITORING  │ │ INVESTIGATION   │
│  SUPERVISOR   │ │ SUPERVISOR  │ │  SUPERVISOR     │
│               │ │             │ │                 │
│ • Document    │ │ • Real-time │ │ • Evidence      │
│   Collection  │ │   Monitoring│ │   Gathering     │
│ • KYC Provider│ │ • Pattern   │ │ • SAR Prep      │
│   Integration │ │   Detection │ │ • Network       │
│ • Risk        │ │ • Alert     │ │   Analysis      │
│   Assessment  │ │   Generation│ │ • Case Mgmt     │
│ • EDD         │ │ • Account   │ │ • Compliance    │
│   Triggering  │ │   Blocking  │ │   Reporting     │
└───────────────┘ └─────────────┘ └─────────────────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────────────┐
│                    COMMUNICATION SUPERVISOR                                 │
│                 (Interactive Query Processing)                              │
│                                                                             │
│  • AML Regulation Search & Interpretation                                   │
│  • Internal Policy Query Processing                                         │
│  • Customer Report Generation                                               │
│  • Compliance Question Answering                                            │
│  • Staff Support & Decision Assistance                                      │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────────────┐
│                        SWARM AGENTS                                         │
│                   (Specialized Task Processing)                             │
│                                                                             │
│  Document Analysis  │ Network Analysis  │ Risk Assessment                   │
│  • OCR & Validation │ • Relationship    │ • ML-style Scoring               │
│  • Fraud Detection │   Mapping         │ • Pattern Recognition             │
│  • Quality Scoring │ • Cluster Analysis│ • Peer Comparison                 │
│                     │ • Risk Connections│ • Trend Analysis                  │
│                                                                             │
│  Communication Analysis │ Regulatory Research                                │
│  • Sentiment Analysis  │ • Policy Lookup                                   │
│  • Risk Indicator      │ • Regulation Search                               │
│    Detection            │ • Compliance Guidance                             │
│  • Entity Extraction   │ • Legal Interpretation                            │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 🔄 Data Flow Architecture

### 1. Request Processing Flow

```mermaid
graph TD
    A[Request Entry] --> B[Master Supervisor]
    B --> C{Request Type}
    
    C -->|Onboarding| D[Onboarding Supervisor]
    C -->|Transaction| E[Monitoring Supervisor]
    C -->|Investigation| F[Investigation Supervisor]
    C -->|Query| G[Communication Supervisor]
    
    D --> H[Document Collection]
    D --> I[KYC Provider Verification]
    D --> J[Risk Assessment]
    
    E --> K[Transaction Analysis]
    E --> L[Pattern Detection]
    E --> M[Alert Generation]
    
    F --> N[Evidence Gathering]
    F --> O[Network Analysis]
    F --> P[SAR Preparation]
    
    G --> Q[Knowledge Base Search]
    G --> R[Customer Report Generation]
    
    H --> S[Handoff Evaluation]
    I --> S
    J --> S
    K --> S
    L --> S
    M --> S
    N --> S
    O --> S
    P --> S
    Q --> S
    R --> S
    
    S --> T{Requires Additional Processing?}
    T -->|Yes| U[Swarm Task Coordination]
    T -->|No| V[Workflow Finalization]
    
    U --> W[Specialized Analysis]
    W --> V
    
    V --> X[Results & Recommendations]
    X --> Y{HITL Required?}
    Y -->|Yes| Z[Human Review Queue]
    Y -->|No| AA[Automated Action]
```

### 2. State Management Flow

```mermaid
stateDiagram-v2
    [*] --> Initiated: Request Created
    
    Initiated --> InProgress: Master Supervisor Processing
    
    InProgress --> OnboardingActive: Route to Onboarding
    InProgress --> MonitoringActive: Route to Monitoring  
    InProgress --> InvestigationActive: Route to Investigation
    InProgress --> QueryProcessing: Route to Communication
    
    OnboardingActive --> HandoffEvaluation: Onboarding Complete
    MonitoringActive --> HandoffEvaluation: Monitoring Complete
    InvestigationActive --> HandoffEvaluation: Investigation Complete
    QueryProcessing --> HandoffEvaluation: Query Response Ready
    
    HandoffEvaluation --> SwarmCoordination: Specialized Tasks Required
    HandoffEvaluation --> Finalization: No Additional Processing
    HandoffEvaluation --> InvestigationActive: Escalation Required
    
    SwarmCoordination --> Finalization: Swarm Tasks Complete
    
    Finalization --> PendingHITL: Human Review Required
    Finalization --> Completed: Automated Completion
    
    PendingHITL --> Completed: Human Approval
    PendingHITL --> InProgress: Revision Required
    
    Completed --> [*]
```

### 3. Database Integration Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        DATA PERSISTENCE LAYER                              │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌──────▼──────┐ ┌────────▼────────┐
│  POSTGRESQL   │ │ ELASTICSEARCH│ │     NEO4J       │
│  (Structured) │ │  (Search &   │ │ (Relationships) │
│               │ │   Knowledge) │ │                 │
│ • Customer    │ │ • AML Regs   │ │ • Customer      │
│   Profiles    │ │ • Internal   │ │   Networks      │
│ • Transaction │ │   Policies   │ │ • Entity        │
│   Records     │ │ • Document   │ │   Connections   │
│ • KYC Data    │ │   Content    │ │ • Risk          │
│ • Compliance  │ │ • Search     │ │   Propagation   │
│   Records     │ │   Indexes    │ │ • Pattern       │
│ • Audit Trail │ │              │ │   Discovery     │
└───────────────┘ └─────────────┘ └─────────────────┘
```

## 📋 Component Overview

### Core Agents

#### 1. Master Supervisor (`kyc_workflows.py`)
- **Purpose**: Central orchestration and intelligent routing
- **Capabilities**: Request classification, supervisor selection, ReAct pattern decision making
- **Integration**: Coordinates all sub-supervisors and manages handoff protocols

#### 2. Onboarding Supervisor (`kyc_onboarding_supervisor.py`)
- **Purpose**: Automate customer onboarding process
- **Capabilities**: 
  - Document collection and validation
  - Third-party KYC provider integration (Onfido/Sumsub)
  - Risk assessment and approval decisions
  - Enhanced Due Diligence (EDD) triggering
  - Customer communication generation

#### 3. Monitoring Supervisor (`kyc_monitoring_supervisor.py`)
- **Purpose**: Real-time transaction monitoring and risk detection
- **Capabilities**:
  - Transaction pattern analysis
  - Velocity monitoring and threshold management
  - Suspicious activity detection
  - Account blocking for high-risk activities
  - Alert generation and prioritization

#### 4. Investigation Supervisor (`kyc_investigation_supervisor.py`)
- **Purpose**: Formal investigation management and SAR preparation
- **Capabilities**:
  - Evidence gathering coordination
  - Advanced pattern analysis
  - Network analysis for related entities
  - Suspicious Activity Report (SAR) preparation
  - Case management and quality assurance

#### 5. Swarm Agents (`kyc_swarm_agents.py`)
- **Purpose**: Specialized task processing
- **Agents**:
  - Document Analysis: OCR, validation, fraud detection
  - Network Analysis: Relationship mapping, cluster analysis
  - Risk Assessment: ML-like scoring, pattern recognition
  - Communication Analysis: Sentiment analysis, risk indicators
  - Regulatory Research: Policy lookup, compliance guidance

### Core Services

#### 1. Database Service (`../../services/kyc/kyc_database_service.py`)
- **Purpose**: Comprehensive data access layer
- **Capabilities**: Multi-database operations, transaction management, data synchronization

#### 2. Knowledge Base Service (`../../services/kyc/kyc_knowledge_base.py`)
- **Purpose**: AML regulation and policy search
- **Capabilities**: Elasticsearch integration, document retrieval, query processing

#### 3. HITL Service (`../../services/kyc/kyc_hitl_service.py`)
- **Purpose**: Human-in-the-Loop workflow management
- **Capabilities**: Approval requests, decision support, escalation handling

#### 4. Gmail Service (`../../services/kyc/kyc_gmail_service.py`)
- **Purpose**: Intelligent customer communication
- **Capabilities**: Template-based emails, context-aware generation, response tracking

#### 5. Mock KYC Providers (`../../services/kyc/mock_kyc_providers.py`)
- **Purpose**: Testing integration with external KYC services
- **Capabilities**: Simulated Onfido/Sumsub responses, scenario-based testing

### State Management (`kyc_state_schemas.py`)

Comprehensive state schemas for:
- **Request Management**: ID tracking, type classification, status management
- **Agent Coordination**: Current agent tracking, handoff protocols, decision logging
- **Risk Assessment**: Risk levels, compliance flags, escalation triggers
- **Data Context**: Customer profiles, transaction data, KYC results
- **HITL Integration**: Approval requirements, review status, decision support

## 🚀 Usage Examples

### 1. Customer Onboarding
```python
from src.agents.kyc import create_master_supervisor_workflow, create_kyc_request

# Create workflow
workflow = create_master_supervisor_workflow()

# Create onboarding request
request = create_kyc_request(
    request_type="onboarding",
    customer_id="CUST_001",
    customer_data={
        "customer_type": "individual",
        "risk_indicators": ["high_value_transactions"],
        "documents_provided": True
    }
)

# Process request
result = await workflow.ainvoke(request)
```

### 2. Interactive Compliance Query
```python
# Staff compliance query
query_request = create_kyc_request(
    request_type="query",
    user_query="What are the EDD requirements for PEP customers in high-risk jurisdictions?"
)

result = await workflow.ainvoke(query_request)
print(result["query_response"])
```

### 3. Transaction Monitoring
```python
# Transaction monitoring request
monitoring_request = create_kyc_request(
    request_type="transaction",
    customer_id="CUST_001",
    transaction_data={
        "amount": 15000,
        "currency": "GBP",
        "country_code": "AE",
        "payment_method": "wire_transfer"
    }
)

result = await workflow.ainvoke(monitoring_request)
```

### 4. Specialized Analysis
```python
from src.agents.kyc import KYCSwarmCoordinator

coordinator = KYCSwarmCoordinator()

# Document analysis task
tasks = [{
    "task_type": "document_analysis",
    "document_id": "passport_001",
    "document_type": "passport",
    "document_data": {...}
}]

results = await coordinator.coordinate_swarm_tasks(tasks)
```

## 🔧 Configuration

### Environment Variables
```bash
# Database Configuration
POSTGRES_URL=postgresql://user:pass@localhost/kyc_db
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
ELASTICSEARCH_URL=http://localhost:9200

# API Keys
ANTHROPIC_API_KEY=your_anthropic_key
ONFIDO_API_KEY=your_onfido_key  
SUMSUB_API_KEY=your_sumsub_key

# Email Configuration
GMAIL_CREDENTIALS_PATH=path/to/credentials.json
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

### Workflow Configuration
```python
# Risk thresholds
RISK_THRESHOLDS = {
    "high_value_transaction": 10000,
    "velocity_multiplier": 3.0,
    "suspicious_pattern_score": 0.7,
    "automatic_blocking_threshold": 90
}

# HITL Requirements
HITL_TRIGGERS = [
    "risk_score_above_70",
    "pep_customer",
    "high_risk_jurisdiction",
    "sar_recommended",
    "account_blocking_required"
]
```

## 🧪 Testing

The system includes comprehensive testing capabilities:

- **Unit Tests**: Individual agent testing
- **Integration Tests**: Multi-agent workflow testing  
- **End-to-End Tests**: Complete customer journey testing
- **Performance Tests**: Load and stress testing
- **Compliance Tests**: Regulatory requirement validation

See `../../../tests/kyc_testing_matrix.md` for detailed testing strategy.

## 📊 Monitoring and Observability

### Metrics Tracked
- **Processing Time**: Request completion times by type
- **Decision Accuracy**: Agent decision quality metrics
- **HITL Rate**: Human intervention frequency
- **Risk Detection**: Alert generation and accuracy
- **Compliance Coverage**: Regulatory requirement adherence

### Logging
- **Structured Logging**: JSON format with correlation IDs
- **Decision Audit**: Complete decision trail for compliance
- **Performance Monitoring**: Resource usage and bottlenecks
- **Error Tracking**: Exception handling and recovery

## 🔒 Security and Compliance

### Security Features
- **Data Encryption**: All sensitive data encrypted at rest and in transit
- **Access Control**: Role-based permissions and audit trails
- **API Security**: Rate limiting, authentication, and authorization
- **Secure Communication**: TLS encryption for all external communications

### Compliance Features
- **Regulatory Adherence**: Built-in compliance with UK Money Laundering Regulations
- **Audit Trail**: Complete decision and action logging
- **Data Retention**: Configurable retention policies
- **Privacy Controls**: GDPR-compliant data handling

## 🚀 Future Enhancements

### Planned Features
- **ML Model Integration**: Enhanced pattern detection and risk scoring
- **Advanced Analytics**: Predictive modeling and trend analysis
- **API Expansion**: Additional third-party integrations
- **Mobile Support**: Mobile-first interfaces for field operations
- **Advanced Reporting**: Executive dashboards and regulatory reports

### Scalability Improvements
- **Microservices Architecture**: Service decomposition for cloud deployment
- **Event-Driven Architecture**: Asynchronous processing with message queues
- **Auto-scaling**: Dynamic resource allocation based on demand
- **Global Distribution**: Multi-region deployment capabilities

---

## 📞 Support

For technical support or questions about the KYC Agent System:

- **Documentation**: Check component-specific README files
- **Issues**: Report bugs and feature requests via issue tracker
- **Support**: Contact the development team for assistance

---

*This KYC Agent System represents a comprehensive solution for automated compliance processing with human oversight, designed to meet the complex requirements of modern financial services regulation while maintaining operational efficiency and accuracy.*