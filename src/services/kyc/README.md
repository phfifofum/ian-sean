# KYC Services Layer

Core service components for the KYC Agent System, providing comprehensive data access, knowledge management, human workflow integration, and external service coordination.

## 🏗️ Service Architecture

### Service Layer Pattern
The KYC services implement a layered architecture with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           KYC SERVICES LAYER                               │
│                    (Core Business Logic & Data Access)                     │
└─────────────────────────┬───────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌──────▼──────┐ ┌────────▼────────┐
│   DATABASE    │ │ KNOWLEDGE   │ │      HITL       │
│   SERVICE     │ │    BASE     │ │    SERVICE      │
│               │ │  SERVICE    │ │                 │
│ • Multi-DB    │ │ • AML Regs  │ │ • Approval      │
│   Operations  │ │ • Internal  │ │   Workflows     │
│ • Transaction │ │   Policies  │ │ • Decision      │
│   Management  │ │ • Search &  │ │   Support       │
│ • Data Sync   │ │   Retrieval │ │ • Escalation    │
│ • Audit Logs  │ │ • Query     │ │   Management    │
│               │ │   Processing│ │                 │
└───────────────┘ └─────────────┘ └─────────────────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────────────────────┐
│                    EXTERNAL INTEGRATION SERVICES                           │
│                                                                             │
│  Gmail Service           │  Mock KYC Providers                              │
│  • Intelligent Email    │  • Onfido Integration Simulation                 │
│    Generation           │  • Sumsub Integration Simulation                 │
│  • Template Management  │  • Scenario-Based Response Testing               │
│  • Context-Aware        │  • Dynamic Risk Scoring                          │
│    Content              │  • Document Verification Simulation              │
│  • Response Tracking    │  • Compliance Testing Support                    │
│  • Follow-up Scheduling │                                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 📋 Service Components

### 1. KYC Database Service (`kyc_database_service.py`)

**Purpose**: Comprehensive data access layer for all KYC operations

**Key Capabilities**:
- **Multi-Database Operations**: PostgreSQL, Neo4j, Elasticsearch integration
- **Customer Management**: Complete customer lifecycle data access
- **Transaction Analysis**: Pattern detection, velocity monitoring, risk assessment
- **Compliance Tracking**: KYC records, alerts, audit trails
- **Network Analysis**: Customer relationships, entity connections
- **Data Synchronization**: Cross-database consistency and UUID tracking

**Core Methods**:
```python
class KYCDatabaseService:
    # Customer Operations
    async def get_customer_profile(self, customer_id: str) -> CustomerProfile
    async def update_customer_risk_level(self, customer_id: str, risk_level: RiskLevel)
    async def get_customer_network(self, customer_id: str, depth: int) -> Dict
    
    # Transaction Operations  
    async def get_customer_transactions(self, customer_id: str, **filters) -> List[Dict]
    async def analyze_transaction_patterns(self, customer_id: str) -> Dict
    async def get_transaction_velocity_metrics(self, customer_id: str) -> Dict
    
    # Compliance Operations
    async def create_kyc_record(self, record_data: Dict) -> str
    async def get_customer_alerts(self, customer_id: str) -> List[Dict]
    async def create_monitoring_alert(self, alert_data: Dict) -> str
    
    # Investigation Support
    async def create_investigation_case(self, case_data: Dict) -> str
    async def store_evidence_item(self, evidence_data: Dict) -> str
    async def check_sanctions_list(self, customer_id: str) -> bool
```

**Database Integration**:
- **PostgreSQL**: Structured data (customers, transactions, KYC records)
- **Neo4j**: Relationship graphs (networks, entity connections)
- **Elasticsearch**: Search indexes (documents, alerts, investigations)
- **Redis**: Session management and caching

### 2. KYC Knowledge Base Service (`kyc_knowledge_base.py`)

**Purpose**: AML regulation and internal policy search with intelligent query processing

**Key Capabilities**:
- **Elasticsearch Integration**: Advanced search and retrieval
- **Regulatory Content**: UK Money Laundering Regulations 2017
- **Internal Policies**: Company-specific compliance procedures
- **Query Classification**: Intelligent query type detection
- **Context-Aware Search**: Relevance-based result ranking

**Content Structure**:
```json
{
  "aml_regulations": {
    "uk_money_laundering_regs_2017": {
      "regulation_5": {
        "title": "Customer Due Diligence Requirements",
        "content": "Detailed regulatory text...",
        "sections": ["5.1", "5.2", "5.3"],
        "keywords": ["due_diligence", "customer_identification"],
        "compliance_requirements": [...]
      }
    }
  },
  "internal_policies": {
    "kyc_procedures": {
      "title": "Internal KYC Compliance Procedures",
      "sections": {
        "onboarding": "Step-by-step onboarding process...",
        "monitoring": "Ongoing monitoring requirements...",
        "escalation": "When and how to escalate issues..."
      }
    }
  }
}
```

**Search Methods**:
```python
class KYCKnowledgeBaseService:
    async def search_knowledge_base(
        self, 
        query: str, 
        document_types: Optional[List[str]] = None,
        max_results: int = 10
    ) -> Dict[str, Any]
    
    async def get_compliance_guidance(
        self, 
        scenario: str
    ) -> Dict[str, Any]
    
    async def search_aml_regulations(
        self, 
        query: str
    ) -> List[Dict[str, Any]]
    
    async def search_internal_policies(
        self, 
        query: str
    ) -> List[Dict[str, Any]]
```

### 3. KYC HITL Service (`kyc_hitl_service.py`)

**Purpose**: Human-in-the-Loop workflow management with decision support

**Key Capabilities**:
- **Approval Workflows**: Structured human review processes
- **Decision Support**: Comprehensive context and recommendations
- **Escalation Management**: Automatic routing based on risk and complexity
- **Staff Query Processing**: Compliance question answering
- **Review Queue Management**: Priority-based task assignment

**Workflow Types**:
- **Onboarding Approval**: High-risk customer review
- **Investigation Review**: SAR preparation and case review
- **Transaction Approval**: Large or suspicious transaction review
- **Policy Clarification**: Staff compliance questions
- **Exception Handling**: Non-standard case resolution

**Core Methods**:
```python
class KYCHITLService:
    async def create_approval_request(
        self,
        request_type: str,
        customer_id: str,
        context_data: Dict[str, Any],
        priority: str = "medium",
        reviewer_type: str = "compliance_officer"
    ) -> Dict[str, Any]
    
    async def process_compliance_query(
        self,
        query_text: str,
        user_id: str
    ) -> Dict[str, Any]
    
    async def generate_decision_support(
        self,
        case_data: Dict[str, Any]
    ) -> Dict[str, Any]
```

### 4. KYC Gmail Service (`kyc_gmail_service.py`)

**Purpose**: Intelligent customer communication with context-aware content generation

**Key Capabilities**:
- **Template-Based Emails**: Pre-defined templates for common scenarios
- **Intelligent Content Generation**: Context-aware email content creation
- **Multi-Scenario Support**: EDD requests, annual reviews, transaction queries
- **HITL Integration**: All communications require human approval
- **Response Tracking**: Follow-up scheduling and response monitoring

**Communication Templates**:
- **EDD Request**: Enhanced due diligence documentation requests
- **Annual Review**: Periodic KYC information updates
- **Transaction Query**: Suspicious transaction inquiries
- **PEP Notification**: Politically exposed person status updates
- **Account Restriction**: Account limitation notifications
- **Compliance Update**: Regulatory requirement changes

**Template Structure**:
```python
class EmailTemplate:
    template_id: str
    subject_template: str
    body_template: str
    required_context: List[str]
    approval_required: bool = True
    follow_up_days: Optional[int] = None
    escalation_criteria: List[str] = []
```

**Core Methods**:
```python
class KYCGmailService:
    async def generate_intelligent_communication(
        self,
        customer_profile: CustomerProfile,
        trigger_scenario: str,
        context_data: Dict[str, Any],
        template_id: Optional[str] = None
    ) -> GmailCommunication
    
    async def send_email_with_approval(
        self,
        communication: GmailCommunication
    ) -> Dict[str, Any]
    
    async def schedule_follow_up(
        self,
        original_communication_id: str,
        follow_up_days: int
    ) -> str
```

### 5. Mock KYC Providers (`mock_kyc_providers.py`)

**Purpose**: Testing integration with external KYC services (Onfido/Sumsub)

**Key Capabilities**:
- **Realistic Response Simulation**: Mimic actual KYC provider APIs
- **Scenario-Based Testing**: Predictable responses based on input data
- **Dynamic Risk Scoring**: Intelligent risk assessment based on customer data
- **Document Verification**: Simulated document validation processes
- **Configurable Outcomes**: Control pass/fail rates for testing

**Provider Simulations**:

#### Mock Onfido Service
```python
class MockOnfidoService:
    async def create_verification_session(
        self, 
        customer_data: Dict[str, Any]
    ) -> Dict[str, Any]
    
    async def get_verification_results(
        self, 
        session_id: str
    ) -> Dict[str, Any]
    
    async def simulate_document_check(
        self, 
        document_data: Dict[str, Any]
    ) -> Dict[str, Any]
```

#### Mock Sumsub Service  
```python
class MockSumsubService:
    async def create_verification_session(
        self, 
        customer_data: Dict[str, Any]
    ) -> Dict[str, Any]
    
    async def get_verification_status(
        self, 
        session_id: str
    ) -> Dict[str, Any]
    
    async def simulate_enhanced_verification(
        self, 
        customer_data: Dict[str, Any]
    ) -> Dict[str, Any]
```

## 🔄 Data Flow Architecture

### 1. Service Interaction Flow

```mermaid
graph TD
    A[Agent Layer] --> B[Service Layer]
    
    B --> C[Database Service]
    B --> D[Knowledge Base Service]  
    B --> E[HITL Service]
    B --> F[Gmail Service]
    B --> G[Mock KYC Providers]
    
    C --> H[PostgreSQL]
    C --> I[Neo4j]
    C --> J[Elasticsearch]
    C --> K[Redis]
    
    D --> J
    E --> C
    E --> D
    F --> L[Gmail API]
    G --> M[Simulated Responses]
    
    H --> N[Structured Data]
    I --> O[Graph Relationships]
    J --> P[Search & Documents]
    K --> Q[Cache & Sessions]
```

### 2. Cross-Service Data Synchronization

```mermaid
sequenceDiagram
    participant Agent as KYC Agent
    participant DB as Database Service
    participant KB as Knowledge Base Service
    participant HITL as HITL Service
    participant Email as Gmail Service
    
    Agent->>DB: Store customer data
    DB->>DB: Sync to multiple databases
    
    Agent->>KB: Query regulations
    KB->>KB: Search Elasticsearch
    KB-->>Agent: Return guidance
    
    Agent->>HITL: Request approval
    HITL->>DB: Get customer context
    HITL->>KB: Get compliance guidance
    HITL-->>Agent: Approval decision
    
    Agent->>Email: Generate communication
    Email->>DB: Get customer details
    Email->>HITL: Submit for approval
    Email-->>Agent: Communication ready
```

## 🔧 Configuration

### Database Configuration
```python
# PostgreSQL
POSTGRES_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "kyc_system",
    "user": "kyc_user",
    "password": "secure_password"
}

# Neo4j
NEO4J_CONFIG = {
    "uri": "bolt://localhost:7687",
    "user": "neo4j", 
    "password": "neo4j_password"
}

# Elasticsearch
ELASTICSEARCH_CONFIG = {
    "hosts": ["http://localhost:9200"],
    "index_prefix": "kyc_",
    "max_results": 100
}
```

### Service Configuration
```python
# Knowledge Base Settings
KNOWLEDGE_BASE_CONFIG = {
    "aml_regulations_index": "kyc_aml_regulations",
    "internal_policies_index": "kyc_internal_policies", 
    "search_timeout": 30,
    "max_results_per_type": 10
}

# HITL Configuration
HITL_CONFIG = {
    "approval_timeout_hours": 24,
    "escalation_timeout_hours": 48,
    "priority_levels": ["low", "medium", "high", "critical"],
    "reviewer_types": ["compliance_officer", "senior_compliance", "manager"]
}

# Gmail Configuration
GMAIL_CONFIG = {
    "credentials_path": "gmail_credentials.json",
    "sender_email": "compliance@company.com",
    "require_approval": True,
    "follow_up_enabled": True
}
```

## 🧪 Testing

### Service Testing Strategy
- **Unit Tests**: Individual service method testing
- **Integration Tests**: Cross-service interaction testing
- **Database Tests**: Data consistency and transaction testing
- **Mock Tests**: External service integration testing
- **Performance Tests**: Load and stress testing

### Mock Service Testing
```python
# Test KYC provider integration
mock_onfido = MockOnfidoService()
result = await mock_onfido.create_verification_session({
    "customer_id": "test_001",
    "customer_type": "individual",
    "risk_level": "high"
})

# Predictable test outcomes based on input
assert result["status"] == "requires_review"  # High risk customer
assert result["confidence_score"] < 0.8       # Lower confidence
```

## 📊 Monitoring and Observability

### Service Metrics
- **Response Time**: Service method execution times
- **Error Rate**: Service failure percentages
- **Database Performance**: Query execution times and resource usage
- **Cache Hit Rate**: Redis cache effectiveness
- **External Service Latency**: Mock provider response times

### Health Checks
```python
async def health_check():
    """Comprehensive service health monitoring"""
    return {
        "database_service": await check_database_connections(),
        "knowledge_base_service": await check_elasticsearch_connection(),
        "hitl_service": await check_workflow_queue_status(),
        "gmail_service": await check_email_service_status(),
        "mock_providers": await check_mock_service_status()
    }
```

## 🔒 Security and Compliance

### Data Security
- **Encryption at Rest**: All sensitive data encrypted in databases
- **Encryption in Transit**: TLS for all service communications
- **Access Control**: Role-based permissions for service operations
- **Audit Logging**: Complete audit trail for all service operations

### Compliance Features
- **Data Retention**: Configurable retention policies per data type
- **GDPR Compliance**: Personal data handling and deletion capabilities  
- **Regulatory Reporting**: Automated compliance report generation
- **Access Logging**: Complete audit trail of data access and modifications

---

## 📞 Support

For technical support or questions about KYC services:

- **Service Documentation**: Individual service method documentation
- **Database Schema**: Database design and relationship documentation
- **API Reference**: Complete service API documentation
- **Integration Guide**: Service integration best practices

---

*The KYC Services Layer provides robust, scalable, and compliant data access and business logic for the complete KYC Agent System, ensuring reliable operations while maintaining regulatory adherence.*