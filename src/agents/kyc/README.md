# KYC Compliance Agent System

A comprehensive LangGraph-based multi-agent system for Know Your Customer (KYC) compliance, anti-money laundering (AML) monitoring, and regulatory compliance in precious metals trading.

## System Overview

The KYC Agent System implements a hierarchical multi-supervisor architecture with intelligent decision-making, human-in-the-loop (HITL) approval workflows, and specialized analysis capabilities. Built using LangGraph and Claude Sonnet 4, the system provides automated compliance monitoring, risk assessment, and regulatory reporting capabilities.

## Architecture

### 🎯 Core Components

```
📁 kyc/
├── README.md                      # This comprehensive documentation
├── kyc_workflows.py              # Master supervisor orchestration and routing
├── kyc_state_schemas.py          # Complete Pydantic state models and schemas  
├── kyc_onboarding_supervisor.py  # Customer onboarding workflow with KYC verification
├── kyc_monitoring_supervisor.py  # Real-time transaction monitoring and risk assessment
├── kyc_edd_supervisor.py         # Enhanced Due Diligence (EDD) workflow supervisor
├── kyc_investigation_supervisor.py # Complex compliance investigations and SAR preparation
├── kyc_communication_supervisor.py # Query processing and knowledge retrieval
├── kyc_search_tools.py           # Elasticsearch and Neo4j search integration
├── kyc_query_expander.py         # Query enhancement and expansion utilities
└── onboarding_state.py           # Legacy onboarding state definitions
```

### 🏗️ Current System Architecture (Updated)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                   KYC COMPLIANCE SYSTEM - ACTUAL IMPLEMENTATION           │
│                          Master Supervisor Router                          │
│                              (kyc_workflows.py)                            │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│                          SUB-SUPERVISOR LAYER                              │
├──────────────────┬──────────────────┬──────────────────┬─────────────────────┤
│   ONBOARDING     │    MONITORING    │  INVESTIGATION   │   COMMUNICATION     │
│  Sub-Supervisor  │  Sub-Supervisor  │ Sub-Supervisor   │   Sub-Supervisor    │
└──────────────────┼──────────────────┼──────────────────┼─────────────────────┘
                   │                  │                  │
┌─────────────────────────────────────────────────────────────────────────────┐
│                              SWARM AGENTS                                  │
├─────────────────┬─────────────────┬─────────────────┬──────────────────────┤
│ Document        │ Risk Assessment │ Pattern         │ Network Analysis     │
│ Analysis        │ Agent           │ Detection       │ Agent                │
│ Agent           │                 │ Agent           │                      │
└─────────────────┼─────────────────┼─────────────────┼──────────────────────┘
                  │                 │                 │
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INTEGRATION & DATA LAYER                           │
├─────────────────┬─────────────────┬─────────────────┬──────────────────────┤
│ KYC Database    │ Knowledge Base  │ Mock KYC        │ HITL Approval        │
│ Service         │ Service         │ Services        │ Workflows            │
└─────────────────┴─────────────────┴─────────────────┴──────────────────────┘
```

## Current Implementation (Actual System)

### 🎯 Master Supervisor (`kyc_workflows.py`)
The master supervisor implements intelligent request routing with LLM-driven decision making:

- **Request Classification**: Automatically determines request type (onboarding, monitoring, investigation)
- **State Coordination**: Manages shared state between specialized supervisors
- **Sequential Processing**: Routes requests through appropriate supervisor workflows
- **Completion Assessment**: Determines when complex multi-stage requests are fully addressed
- **HITL Integration**: Coordinates human-in-the-loop approval workflows

### 🏗️ Current Supervisor Architecture

#### 1. **Onboarding Supervisor** (`kyc_onboarding_supervisor.py`)
**Purpose**: New customer verification and approval workflow

**Key Features**:
- Document assessment worker for KYC document collection
- Third-party KYC verification (Onfido/Sumsub simulation)
- Risk evaluation using LLM-powered assessment
- Auto-approval for LOW risk customers (≤70 risk score)
- EDD routing for MEDIUM/HIGH risk customers (>70 risk score)
- Complete customer data updates with verification flags

**Current Risk Assessment Logic**:
- LOW risk → Standard KYC complete, customer approved
- MEDIUM/HIGH risk → Route to EDD Supervisor for enhanced verification

#### 2. **Enhanced Due Diligence (EDD) Supervisor** (`kyc_edd_supervisor.py`)
**Purpose**: Enhanced verification for high-risk customers flagged by onboarding

**Key Features**:
- Document collection worker for additional verification materials
- Enhanced KYC re-verification with stricter standards
- Source of wealth/funds verification
- Compliance assessment and policy checking
- Comprehensive EDD field updates (7 new EDD-specific fields)
- Risk-based EDD requirements (notarized docs, labor contracts, etc.)

**EDD Field Management** (New Implementation):
- `edd_notarized_documents_required`: High-risk customers only
- `edd_labor_contract_required`: All EDD cases
- `edd_wage_slips_required`: All EDD cases
- `edd_quarterly_funds_proof_required`: High-risk customers only
- `edd_ubo_interviews_completed`: Corporate customers only
- `edd_character_references_obtained`: High-risk customers only
- `edd_professional_references_obtained`: All EDD cases

#### 3. **Monitoring Supervisor** (`kyc_monitoring_supervisor.py`)
**Purpose**: Real-time transaction monitoring and compliance analysis

**Current Architecture** (Completely Revised):
- **Transaction Risk Analysis Worker**: LLM-powered transaction risk assessment
- **Customer History Analysis Worker**: Pattern detection and volume analysis
- **Policy Compliance Worker**: Regulatory policy search and compliance checking
- **Risk Scoring Engine**: Final qualitative risk determination (LOW/HIGH only)
- **No Fallbacks**: System fails fast with clear error messages rather than defaulting

**Risk Assessment Model**:
- Uses Claude Sonnet 4 for all risk determinations
- Structured output with PolicyComplianceDecision schema
- Two-stage LLM process: natural language analysis → structured data extraction
- Binary decision model: LOW risk (standard processing) vs HIGH risk (EDD required)

#### 4. **Investigation Supervisor** (`kyc_investigation_supervisor.py`)
**Purpose**: Complex compliance investigations and SAR preparation

**Capabilities**:
- Evidence collection and case management
- Network analysis for related entity discovery
- SAR preparation and regulatory reporting
- Comprehensive investigation documentation

#### 5. **Communication Supervisor** (`kyc_communication_supervisor.py`)
**Purpose**: Knowledge retrieval and query processing

**Features**:
- Elasticsearch integration for fast document retrieval
- Neo4j Graph RAG for relationship-based knowledge discovery
- Policy and regulation lookup
- Staff query processing and guidance generation

### 🔧 Supporting Services

#### Search & Knowledge Integration (`kyc_search_tools.py`)
- **Elasticsearch Integration**: Fast full-text search across compliance documents
- **Neo4j Graph RAG**: Relationship-based knowledge discovery
- **Query Expansion** (`kyc_query_expander.py`): Intelligent query enhancement for better search results
- **Unified Search Interface**: Combined search across multiple knowledge sources

#### State Management (`kyc_state_schemas.py`)
**Comprehensive Pydantic schemas for type-safe workflows**:
- `KYCMasterState`: Master supervisor state with shared keys across all sub-supervisors
- `OnboardingState`: Customer onboarding workflow state
- `EDDState`: Enhanced Due Diligence workflow state
- `MonitoringState`: Transaction monitoring state
- `InvestigationState`: Investigation workflow state
- Complete enum definitions for risk levels, request types, and workflow statuses

### 🕸️ Neo4j Graph RAG Integration

The KYC system leverages Neo4j Graph RAG for intelligent relationship-based knowledge discovery:

#### Graph Schema for KYC Compliance
```
📋 REGULATION_NODES
├─ UK MLR 2017 articles
├─ FCA guidance documents
├─ FATF recommendations
└─ EU AML directives

🏢 CUSTOMER_TYPE_NODES          💰 TRANSACTION_NODES
├─ Individual customers         ├─ Purchase transactions
├─ Corporate entities          ├─ Sale transactions  
├─ PEP classifications         ├─ Storage transfers
└─ High-risk categories        └─ Delivery requests

⚖️ COMPLIANCE_RULE_NODES        🚨 RISK_SCENARIO_NODES
├─ KYC verification rules      ├─ Suspicious patterns
├─ Transaction limits          ├─ Velocity thresholds
├─ EDD requirements           ├─ Geographic risks
└─ SAR triggers               └─ Sanctions matches

🔍 INVESTIGATION_CASE_NODES     👥 HITL_APPROVAL_NODES
├─ Historical investigations   ├─ Manager approvals
├─ Evidence patterns          ├─ Risk officer reviews
├─ Resolution outcomes        ├─ Legal consultations
└─ Learning cases             └─ Board escalations
```

#### Relationship Types
```cypher
// Regulatory relationships
(regulation)-[:APPLIES_TO]->(customer_type)
(rule)-[:REQUIRES]->(edd_process)
(scenario)-[:TRIGGERS]->(investigation)

// Risk assessment relationships  
(customer)-[:HAS_RISK_LEVEL]->(risk_score)
(transaction)-[:EXCEEDS]->(threshold)
(pattern)-[:INDICATES]->(suspicious_activity)

// Investigation relationships
(case)-[:SIMILAR_TO]->(historical_case)
(evidence)-[:SUPPORTS]->(conclusion)
(precedent)-[:GUIDES]->(current_decision)

// Approval workflows
(decision)-[:REQUIRES_APPROVAL]->(hitl_level)
(case)-[:ESCALATES_TO]->(senior_review)
(outcome)-[:INFORMS]->(future_policy)
```

#### Graph-Enhanced Query Examples

**Query**: "What are the EDD requirements for high-risk PEP customers?"

**Graph Traversal**:
```cypher
MATCH (pep:CustomerType {name: 'PEP'})-[:HAS_RISK_LEVEL]->(risk:RiskLevel {level: 'High'})
MATCH (risk)-[:TRIGGERS]->(edd:EDDRequirement)
MATCH (edd)-[:INCLUDES]->(procedure:Procedure)
MATCH (procedure)-[:REQUIRES_APPROVAL]->(hitl:HITLLevel)
RETURN pep, edd, procedure, hitl
```

**Enhanced Response**: Provides not just the basic EDD requirements, but also:
- Related compliance rules and regulatory citations
- Historical case outcomes for similar customer profiles
- Required approval levels and escalation paths
- Connected risk factors and monitoring requirements
- Precedent cases and resolution strategies

This graph-enhanced approach transforms simple document searches into comprehensive compliance guidance that understands the interconnected nature of KYC regulations and requirements.

### 📋 Dynamic Todo Management System

The Master Supervisor implements a Claude Code-style todo management system for complex inquiries requiring multi-stage processing:

#### Todo Tool Node Integration
```python
class KYCTodoItem(BaseModel):
    """Individual todo item for KYC workflow tracking"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str = Field(description="Clear, actionable task description")
    active_form: str = Field(description="Present continuous form for in-progress display")
    status: Literal["pending", "in_progress", "completed"] = "pending"
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    assigned_supervisor: Optional[str] = None
    created_timestamp: datetime = Field(default_factory=datetime.now)
    completed_timestamp: Optional[datetime] = None
    dependencies: List[str] = Field(default_factory=list)
    findings: List[str] = Field(default_factory=list)

class KYCTodoManagement(BaseModel):
    """Master Supervisor todo list management"""
    original_inquiry: str
    inquiry_complexity: Literal["simple", "moderate", "complex", "critical"]
    todos: List[KYCTodoItem] = Field(default_factory=list)
    completion_criteria: List[str] = Field(default_factory=list)
    inquiry_status: Literal["planning", "executing", "reviewing", "completed"] = "planning"
    overall_progress_percentage: float = 0.0
```

#### Dynamic Todo Orchestration Flow
```
📥 Complex Inquiry Received
         ↓
🧠 Master Supervisor LLM Analysis:
   • Break down inquiry into actionable tasks
   • Identify required sub-supervisors
   • Establish completion criteria
   • Create initial todo list
         ↓
📋 Initial Todo List Created:
   ✅ pending - Gather customer profile data
   ✅ pending - Route to Monitoring for pattern analysis
   ✅ pending - Route to Investigation for evidence collection
   ✅ pending - Determine EDD requirements
   ✅ pending - Generate compliance report
         ↓
🔄 Sequential Execution:
   ✅ completed - Gather customer profile data
   🔄 in_progress - Route to Monitoring for pattern analysis
   ✅ pending - Route to Investigation for evidence collection
         ↓
🔍 Sub-Supervisor Reports Back:
   "Suspicious patterns detected, network analysis required"
         ↓
🧠 Master Supervisor Updates Todos:
   ✅ completed - Route to Monitoring for pattern analysis
   + ✅ pending - [NEW] Network analysis of related entities
   + ✅ pending - [NEW] Cross-reference with sanctions database
   🔄 in_progress - Route to Investigation for evidence collection
         ↓
♻️  Continue until all todos completed and inquiry fully addressed
```

#### Todo Management Examples

**Simple Compliance Query**:
```python
# "What are AML requirements for £15k gold purchases?"
todos = [
    KYCTodoItem(
        content="Search regulatory knowledge base for transaction limits",
        active_form="Searching regulatory knowledge base",
        assigned_supervisor="communication_supervisor"
    ),
    KYCTodoItem(
        content="Generate formatted compliance response",
        active_form="Generating compliance response", 
        dependencies=["search_task_id"]
    )
]
```

**Complex Investigation**:
```python
# "Investigate PEP customer with suspicious transaction patterns"
todos = [
    KYCTodoItem(
        content="Gather complete customer profile and transaction history",
        active_form="Gathering customer data",
        priority="high"
    ),
    KYCTodoItem(
        content="Analyze transaction patterns for velocity and structuring",
        active_form="Analyzing transaction patterns",
        assigned_supervisor="monitoring_supervisor"
    ),
    KYCTodoItem(
        content="Conduct network analysis for related entities",
        active_form="Conducting network analysis",
        assigned_supervisor="investigation_supervisor"
    ),
    KYCTodoItem(
        content="Determine EDD requirements and triggers",
        active_form="Assessing EDD requirements"
    ),
    KYCTodoItem(
        content="Evaluate SAR filing requirements",
        active_form="Evaluating SAR requirements",
        dependencies=["pattern_analysis_id", "network_analysis_id"]
    ),
    KYCTodoItem(
        content="Generate comprehensive investigation report",
        active_form="Generating investigation report",
        dependencies=["all_analysis_complete"]
    )
]
```

#### Completion Criteria Intelligence
The Master Supervisor uses LLM reasoning to determine when the original inquiry is fully addressed:

```python
def evaluate_inquiry_completion(state: KYCAgentState) -> bool:
    """LLM-powered completion assessment"""
    
    completion_analysis = llm_with_structured_output.invoke({
        "original_inquiry": state["original_inquiry"],
        "completed_todos": [t for t in state["todos"] if t.status == "completed"],
        "findings_collected": state["investigation_findings"],
        "compliance_requirements": state["compliance_flags"],
        "risk_assessment": state["risk_level"]
    })
    
    return completion_analysis.inquiry_fully_addressed
```

#### Benefits of Todo System:
- **Transparency**: Users see Master Supervisor's planning and progress
- **Adaptability**: Todo list evolves as sub-supervisors provide new information
- **Persistence**: Maintains context across multiple handoffs and sessions
- **Completion Control**: Master Supervisor determines when inquiry is satisfied
- **Audit Trail**: Complete record of task progression and decision points

### 🔬 LangChain Open Deep Research Integration

For complex, high-risk, or novel compliance scenarios, the KYC system integrates LangChain's Open Deep Research framework to provide comprehensive multi-source investigation capabilities:

#### Deep Research Triggers
- **Automatic Triggers**: High-risk customers, multi-jurisdictional cases, novel risk patterns, investigation escalations
- **Manual Selection**: User-requested comprehensive reports, board presentations, policy development
- **Risk-Based**: System intelligence determines when standard search is insufficient

#### Research Capabilities
```python
# Deep Research Pipeline
deep_research_query = {
    "primary_question": "Cross-jurisdictional PEP compliance requirements",
    "research_depth": "comprehensive",
    "sources": [
        "regulatory_databases",
        "legal_precedents", 
        "expert_opinions",
        "cross_reference_jurisdictions",
        "historical_cases"
    ],
    "analysis_requirements": [
        "risk_matrix_generation",
        "compliance_timeline",
        "regulatory_citations",
        "precedent_analysis",
        "expert_synthesis"
    ]
}
```

#### Output Enhancement
- **Standard Query**: 1-2 page response with basic citations
- **Deep Research**: 10-20 page comprehensive report with:
  - Multi-source regulatory analysis
  - Cross-jurisdictional compliance matrix  
  - Historical precedent review
  - Expert opinion synthesis
  - Risk assessment with probability scoring
  - Detailed implementation guidance
  - Regulatory submission templates

#### Performance Considerations
- **Standard Queries**: < 30 seconds (immediate staff support)
- **Deep Research**: 5-15 minutes (comprehensive analysis)
- **Async Processing**: Non-blocking for other system operations
- **Caching**: Results cached for similar future queries

### 📊 State Management (`kyc_state_schemas.py`)

Comprehensive Pydantic models for type-safe agent workflows:

```python
class KYCAgentState(BaseModel):
    # Request identification
    request_id: str
    request_type: RequestType  # onboarding, transaction, query, investigation
    
    # Workflow management
    current_supervisor: str
    workflow_status: WorkflowStatus
    risk_level: RiskLevel
    
    # Intelligence and decisions
    decisions_made: List[AgentDecision]
    actions_taken: List[AgentAction]
    reasoning_chain: List[str]
    
    # Compliance context
    customer_profile: Optional[CustomerProfile]
    compliance_flags: ComplianceFlags
    hitl_required: bool
```

## Workflow Types

### 🆕 Customer Onboarding
```python
# Create onboarding request
state = create_kyc_request(
    request_type="onboarding",
    customer_data={
        "name": "John Doe",
        "email": "john@example.com", 
        "high_risk_jurisdiction": False
    }
)

# Execute workflow
result = workflow.invoke(state)
```

### 💰 Transaction Processing
```python
# Monitor transaction
state = create_kyc_request(
    request_type="transaction",
    customer_id="cust_123",
    transaction_data={
        "amount": 15000,
        "metal_type": "gold",
        "transaction_type": "purchase"
    }
)

result = workflow.invoke(state)
```

### ❓ Staff Queries

#### Standard Query (Fast Response)
```python
# Basic compliance question
state = create_kyc_request(
    request_type="query",
    user_query="What are the AML requirements for gold purchases over £10,000?"
)

result = workflow.invoke(state)
```

#### Deep Research Query (Comprehensive Analysis)
```python
# Complex compliance scenario requiring detailed research
state = create_kyc_request(
    request_type="query",
    user_query="What are the cross-jurisdictional compliance requirements for a UK PEP customer purchasing gold through a Swiss intermediary with US dollar funding?",
    research_mode="deep",  # Triggers LangChain Open Deep Research
    research_options={
        "include_historical_precedents": True,
        "cross_reference_jurisdictions": ["UK", "Switzerland", "US"],
        "include_expert_opinions": True,
        "generate_risk_matrix": True,
        "compliance_timeline": True
    }
)

result = workflow.invoke(state)
# Expected processing time: 5-15 minutes
# Output: Comprehensive 10-20 page research report
```

#### Auto-Triggered Deep Research
```python
# High-risk customer investigation automatically triggers deep research
state = create_kyc_request(
    request_type="investigation",
    customer_id="high_risk_pep_123",
    investigation_context={
        "sanctions_match_detected": True,
        "multi_jurisdictional": True,
        "novel_risk_pattern": True
    }
)
# System automatically escalates to deep research mode
result = workflow.invoke(state)
```

### 🔍 Investigation Requests
```python
# Trigger investigation
state = create_kyc_request(
    request_type="investigation", 
    customer_id="cust_456"
)

result = workflow.invoke(state)
```

## Request Flow Patterns

### 🔄 Standard Processing Flow
1. **Request Ingestion** → Master Supervisor receives request
2. **Classification** → Determines request type (transaction/onboarding/query/investigation)
3. **Routing** → Routes to appropriate sub-supervisor
4. **Processing** → Sub-supervisor coordinates specialized agents
5. **Decision Making** → Agent analysis and recommendations
6. **HITL Checkpoint** → Human approval if required
7. **Execution** → Actions taken (approve/block/escalate)
8. **Completion** → Results returned and logged

### 🚨 High-Risk Escalation Flow
1. **Risk Detection** → Automated risk indicators identified
2. **Immediate Flagging** → Account restrictions applied
3. **Investigation Initiation** → Investigation supervisor activated
4. **Evidence Gathering** → Swarm agents collect evidence
5. **Human Review** → Mandatory compliance team review
6. **Action Decision** → SAR filing, account closure, or continuation

## Human-in-the-Loop (HITL) Integration

### ✅ Automatic HITL Triggers
- High-risk customer onboarding
- SAR-worthy suspicious activity
- Account blocking decisions
- Policy exception requests
- Critical compliance violations

### 📋 HITL Request Structure
```python
class HITLRequest(BaseModel):
    request_id: str
    priority: Literal["low", "medium", "high", "critical"]
    case_description: str
    recommended_action: str
    agent_reasoning: List[str]
    supporting_evidence: Dict[str, Any]
    required_approval_level: str
```

## Integration Points

### 🔌 Mock KYC Services
- **Onfido Simulator**: Dynamic verification results based on customer patterns
- **Sumsub Simulator**: Screening results with realistic risk indicators
- **Testing-Friendly**: Deterministic responses for automated testing

### 📧 Gmail Integration
- Customer follow-up communications
- Staff notification emails
- Compliance reporting delivery
- Annual review reminders

### 🗄️ Database Integration
- Customer profile management
- Transaction history analysis
- Compliance audit trails
- Agent decision logging

### 📚 Knowledge Base Integration
- AML regulation lookup
- Internal policy search
- Regulatory guidance retrieval
- Best practice recommendations

## Usage Examples

### Initialize the System
```python
from src.agents.kyc.kyc_workflows import create_master_supervisor_workflow

# Create workflow
workflow = create_master_supervisor_workflow()

# Process different request types
onboarding_result = workflow.invoke(onboarding_state)
monitoring_result = workflow.invoke(transaction_state)  
query_result = workflow.invoke(query_state)
```

### Monitor Workflow State
```python
# Check workflow status
if result["workflow_status"] == "pending_hitl":
    print(f"Human approval required: {result['explanation']}")
    
# Review agent decisions
for decision in result["decisions_made"]:
    print(f"{decision['agent_name']}: {decision['decision_outcome']}")
    print(f"Reasoning: {decision['reasoning']}")
```

### Access Results
```python
# Get final recommendations
recommendations = result.get("next_actions", [])
compliance_flags = result.get("compliance_flags", [])
risk_level = result.get("risk_level", "medium")

# Check if investigation needed
investigation_required = result.get("sar_recommended", False)
account_blocked = result.get("account_blocked", False)
```

## Security & Compliance

### 🔐 Security Features
- Role-based agent permissions
- Immutable audit trails
- Encrypted sensitive data handling
- Secure API communications

### 📋 Compliance Standards
- UK Money Laundering Regulations
- FCA compliance requirements
- GDPR data protection
- Audit trail requirements

### 🔍 Monitoring & Logging
- Complete agent decision logging
- Human approval tracking
- Performance metrics
- Error tracking and alerting

## Testing

The system includes comprehensive test coverage for:
- Individual agent behavior
- Workflow orchestration
- HITL integration
- Mock service responses
- State management
- Error handling

See the main project test suite for KYC agent testing patterns.

## Dependencies

- **LangGraph**: Agent workflow orchestration
- **LangChain Open Deep Research**: Multi-source comprehensive investigation
- **Claude Sonnet 4**: LLM intelligence and reasoning
- **Todo Management System**: Claude Code-style dynamic task tracking
- **Pydantic**: Type-safe data models
- **AsyncIO**: Concurrent agent processing
- **FastAPI**: Integration with main application
- **Neo4j**: Graph RAG relationship discovery
- **Elasticsearch**: Fast document retrieval

## Configuration

The KYC system integrates with the main application configuration:
- Database connection settings
- LLM provider configuration  
- Gmail integration credentials
- Mock service toggles
- Human approval workflow settings

## 🔄 Comprehensive Workflow Schematics

### Master Supervisor Decision Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            INCOMING REQUESTS                                │
│  📥 Transactions  │  ❓ Staff Queries  │  🆕 Onboarding  │  🚨 Alerts       │
└─────────────────┬───────────────────┬───────────────────┬───────────────────┘
                  │                   │                   │
                  ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        MASTER SUPERVISOR AGENT                             │
│                    🧠 ReAct Intelligence + 📋 Todo Management              │
│                                                                             │
│  🤔 THINK: Analyze request type, risk indicators, context                   │
│  📋 PLAN: Create dynamic todo list for complex inquiries                   │
│  ⚡ ACT: Route to appropriate sub-supervisor sequentially                  │
│  👀 OBSERVE: Collect results, update todos, assess completion              │
│  ✅ CONTROL: Determine when original inquiry is fully addressed            │
│                                                                             │
│  Todo-Driven Decision Matrix:                                               │
│  • Simple Query → Direct routing + basic todo tracking                     │
│  • Complex Investigation → Multi-stage todo orchestration                  │
│  • Sub-supervisor completion → Todo updates + completion assessment        │
│  • New findings discovered → Dynamic todo list expansion                   │
│  • All todos complete → Final inquiry resolution                           │
└─────────────────┬───────────────────┬───────────────────┬───────────────────┘
                  │                   │                   │
                  ▼                   ▼                   ▼
         ONBOARDING           MONITORING            INVESTIGATION
         SUPERVISOR           SUPERVISOR            SUPERVISOR
```

### 🆕 Onboarding Supervisor Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ONBOARDING SUPERVISOR                              │
│                    Customer Verification Pipeline                          │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ STAGE 1: DOCUMENT COLLECTION                                               │
│ ├─ Identity Documents (Passport/License)                                   │
│ ├─ Proof of Address (Utility Bill/Bank Statement)                          │
│ ├─ Corporate Documents (if applicable)                                      │
│ └─ Source of Wealth/Funds Declaration                                       │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ STAGE 2: KYC PROVIDER VERIFICATION                                         │
│ ┌─────────────────────┐    ┌─────────────────────┐                        │
│ │   ONFIDO SERVICE    │    │   SUMSUB SERVICE    │                        │
│ │                     │    │                     │                        │
│ │ • ID Verification   │    │ • PEP Screening     │                        │
│ │ • Document OCR      │    │ • Sanctions Check   │                        │
│ │ • Liveness Check    │    │ • Adverse Media     │                        │
│ │ • Address Verify    │    │ • Risk Scoring      │                        │
│ └─────────────────────┘    └─────────────────────┘                        │
│              │                           │                                 │
│              └─────────┬───────────────┘                                   │
│                        │                                                   │
│ 📊 MOCK SIMULATION: Returns realistic results based on:                    │
│    • High-risk jurisdictions → Failed checks                              │
│    • PEP names → Positive matches                                          │
│    • Invalid documents → Verification failures                             │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ STAGE 3: RISK ASSESSMENT & DECISION                                        │
│                                                                             │
│ 🎯 Risk Scoring Algorithm:                                                  │
│ ├─ Document Quality Score (0-100)                                          │
│ ├─ Verification Confidence (0-1.0)                                         │
│ ├─ Geographic Risk Factor                                                   │
│ ├─ PEP/Sanctions Hits                                                       │
│ ├─ Source of Wealth Verification                                            │
│ └─ Adverse Media Mentions                                                   │
│                                                                             │
│ 🤖 Decision Logic:                                                          │
│ • Score < 30: AUTO-REJECT                                                  │
│ • Score 30-70: MANUAL REVIEW                                               │
│ • Score 70-85: AUTO-APPROVE (Standard Limits)                             │
│ • Score > 85: AUTO-APPROVE (Enhanced Limits)                              │
│                                                                             │
│ 🚨 EDD Triggers:                                                            │
│ • PEP Status Confirmed                                                      │
│ • High-Risk Jurisdiction                                                    │
│ • Sanctions Match (False Positive Review)                                  │
│ • Source of Wealth Unclear                                                  │
│ • Previous Compliance Issues                                                │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
                  ┌───────────┴───────────┐
                  │                       │
                  ▼                       ▼
         🟢 STANDARD APPROVAL      🟡 ENHANCED DUE DILIGENCE
                  │                       │
                  ▼                       ▼
         📧 Welcome Email          🔍 EDD Investigation
         🏦 Account Setup          📋 Additional Documentation
         💰 Trading Limits         👥 Human Review Required
         ✅ COMPLETE              📞 Customer Interview
                                   🕐 Extended Timeline
```

### 💰 Monitoring Supervisor Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          MONITORING SUPERVISOR                             │
│                     Real-Time Transaction Analysis                         │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ PHASE 1: TRANSACTION INGESTION                                             │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Transaction Data:                                                       │ │
│ │ • Amount: £15,000 • Metal: Gold • Type: Purchase                       │ │
│ │ • Customer: John Doe • Payment: Bank Transfer                          │ │
│ │ • Location: UK • Cross-border: No                                      │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ PHASE 2: PATTERN ANALYSIS & RISK DETECTION                                 │
│                                                                             │
│ 🔍 Swarm Agent Coordination:                                                │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐              │
│ │ Pattern Agent   │ │ Risk Agent      │ │ Network Agent   │              │
│ │                 │ │                 │ │                 │              │
│ │ • Velocity      │ │ • Amount vs     │ │ • Related       │              │
│ │   Analysis      │ │   Profile       │ │   Accounts      │              │
│ │ • Frequency     │ │ • Unusual       │ │ • Connection    │              │
│ │   Patterns      │ │   Timing        │ │   Mapping       │              │
│ │ • Structuring   │ │ • Risk Score    │ │ • Cluster       │              │
│ │   Detection     │ │   Update        │ │   Analysis      │              │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘              │
│                                                                             │
│ 🚨 Alert Generation:                                                        │
│ • Transaction > Customer Limit                                             │
│ • Unusual Pattern Detected                                                  │
│ • Velocity Threshold Breach                                                 │
│ • Geographic Risk Flag                                                      │
│ • Source of Funds Mismatch                                                  │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ PHASE 3: DECISION MATRIX                                                    │
│                                                                             │
│ 🎯 Risk-Based Routing:                                                      │
│                                                                             │
│ Low Risk (Score 0-30):        Medium Risk (Score 31-70):                   │
│ ✅ AUTO-APPROVE               🟡 ENHANCED MONITORING                        │
│ • Process immediately         • Additional checks                           │
│ • Standard reporting          • Pattern analysis                            │
│ • No manual review            • Senior review                               │
│                                                                             │
│ High Risk (Score 71-90):      Critical Risk (Score 91-100):               │
│ 🔴 INVESTIGATION TRIGGER      🚨 IMMEDIATE BLOCK                           │
│ • Block pending review        • Account suspension                          │
│ • Investigation supervisor    • Legal notification                          │
│ • Evidence collection         • Regulatory reporting                        │
│ • SAR consideration           • Law enforcement alert                       │
└─────────────────┬───────────────┬───────────────┬───────────────────────────┘
                  │               │               │
                  ▼               ▼               ▼
            ✅ APPROVE      🔍 INVESTIGATE    🚫 BLOCK
```

### 🔍 Investigation Supervisor Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INVESTIGATION SUPERVISOR                            │
│                   Complex Case Management System                           │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ PHASE 1: CASE INITIATION & CLASSIFICATION                                  │
│                                                                             │
│ 📋 Case Types:                                                              │
│ ├─ Suspicious Transaction Activity                                          │
│ ├─ Customer Behavior Investigation                                          │
│ ├─ Enhanced Due Diligence (EDD)                                            │
│ ├─ Sanctions/PEP Investigation                                              │
│ ├─ Network Analysis Investigation                                           │
│ └─ Regulatory Compliance Review                                             │
│                                                                             │
│ 🎯 Priority Assignment:                                                     │
│ • CRITICAL: Sanctions hit, terrorism financing                             │
│ • HIGH: Large suspicious transactions, PEP activity                        │
│ • MEDIUM: Pattern anomalies, compliance violations                          │
│ • LOW: Routine EDD, annual reviews                                          │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ PHASE 2: EVIDENCE GATHERING & ANALYSIS                                     │
│                                                                             │
│ 🤖 Multi-Agent Evidence Collection:                                         │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐              │
│ │ Document Agent  │ │ Network Agent   │ │ Pattern Agent   │              │
│ │                 │ │                 │ │                 │              │
│ │ • Transaction   │ │ • Relationship  │ │ • Behavior      │              │
│ │   Records       │ │   Mapping       │ │   Analysis      │              │
│ │ • Communication │ │ • Fund Flows    │ │ • Timeline      │              │
│ │   Logs          │ │ • Entity        │ │   Reconstruction│              │
│ │ • KYC History   │ │   Connections   │ │ • Risk Scoring  │              │
│ │ • External Data │ │ • Shell Company │ │ • Probability   │              │
│ │   Sources       │ │   Detection     │ │   Assessment    │              │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘              │
│                                                                             │
│ 📊 Evidence Synthesis:                                                      │
│ • Timeline Construction                                                     │
│ • Risk Factor Correlation                                                   │
│ • Supporting Document Assembly                                              │
│ • Contradiction Identification                                              │
│ • Confidence Score Calculation                                              │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ PHASE 3: INVESTIGATION OUTCOMES & ACTIONS                                  │
│                                                                             │
│ 🎯 Decision Framework:                                                      │
│                                                                             │
│ Evidence Score < 30:          Evidence Score 30-70:                        │
│ ✅ INSUFFICIENT EVIDENCE      🟡 CONTINUE MONITORING                        │
│ • Close investigation         • Enhanced surveillance                       │
│ • Return to monitoring        • Periodic review                             │
│ • Document findings           • Additional data collection                  │
│                                                                             │
│ Evidence Score 70-85:         Evidence Score > 85:                         │
│ 🟠 SAR PREPARATION            🚨 IMMEDIATE ACTION                          │
│ • Draft SAR report            • Account freezing                           │
│ • Legal review required       • Law enforcement notification               │
│ • Compliance approval         • Asset seizure coordination                  │
│ • Regulatory filing           • Criminal referral                           │
│                                                                             │
│ 📋 Mandatory Outcomes:                                                      │
│ • Investigation Report Generation                                           │
│ • Risk Profile Updates                                                      │
│ • Regulatory Filing (if required)                                          │
│ • Customer Notification (if appropriate)                                    │
│ • Internal Training Case Study                                              │
└─────────────────┬───────────────┬───────────────┬───────────────────────────┘
                  │               │               │
                  ▼               ▼               ▼
         📋 CASE CLOSED    📊 SAR FILED    🚔 LAW ENFORCEMENT
```

### 💬 Communication Supervisor Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       COMMUNICATION SUPERVISOR                             │
│                    Query Processing & Response System                      │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ INPUT CLASSIFICATION                                                        │
│                                                                             │
│ 📥 Query Types:                                                             │
│ ├─ 🏛️ AML/Regulatory Questions                                             │
│ ├─ 📋 Internal Policy Queries                                              │
│ ├─ 👤 Customer-Specific Reports                                            │
│ ├─ ⚖️ Legal Guidance Requests                                              │
│ └─ 🤔 General Compliance Questions                                          │
│                                                                             │
│ 🧠 Query Intelligence & Research Routing:                                   │
│ • Intent Analysis                                                           │
│ • Entity Extraction                                                         │
│ • Complexity Assessment                                                     │
│ • Risk Level Determination                                                  │
│ • Research Depth Selection                                                  │
│ • Source Requirements                                                       │
│ • Response Format Determination                                             │
│                                                                             │
│ 🔬 Research Mode Selection:                                                 │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ STANDARD SEARCH (Default):                                              │ │
│ │ • Basic knowledge base lookup                                           │ │
│ │ • Graph RAG relationship discovery                                      │ │
│ │ • Fast response (< 30 seconds)                                          │ │
│ │ • Suitable for routine compliance questions                             │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ DEEP RESEARCH MODE (High-Risk/Complex Cases):                           │ │
│ │ • Multi-source investigation using LangChain Open Deep Research         │ │
│ │ • Comprehensive regulatory analysis                                     │ │
│ │ • Cross-jurisdictional compliance review                                │ │
│ │ • Historical precedent analysis                                         │ │
│ │ • Expert consultation synthesis                                         │ │
│ │ • Detailed risk assessment with citations                               │ │
│ │ • Extended processing time (5-15 minutes)                               │ │
│ │                                                                         │ │
│ │ 🎯 Auto-Triggered For:                                                   │ │
│ │ • High-risk customer queries                                            │ │
│ │ • Multi-jurisdictional compliance questions                             │ │
│ │ • Novel regulatory scenarios                                            │ │
│ │ • Investigation-related research                                        │ │
│ │ • PEP/sanctions complex cases                                           │ │
│ │                                                                         │ │
│ │ 👤 User-Requested For:                                                   │ │
│ │ • Detailed compliance reports                                           │ │
│ │ • Board-level presentations                                             │ │
│ │ • Regulatory submission support                                         │ │
│ │ • Training material development                                         │ │
│ │ • Policy development guidance                                           │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ KNOWLEDGE RETRIEVAL & PROCESSING                                           │
│                                                                             │
│ 🔍 Hybrid Multi-Source Search Architecture:                                │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │                    ELASTICSEARCH KNOWLEDGE BASE                        │ │
│ ├─────────────────┬─────────────────┬─────────────────┬─────────────────┤ │
│ │   Regulations   │  Internal       │  Case Studies   │  Best           │ │
│ │   & Statutes    │  Policies       │  & Precedents   │  Practices      │ │
│ │                 │                 │                 │                 │ │
│ │ • UK MLR 2017   │ • KYC Procedures│ • Investigation │ • Industry      │ │
│ │ • FCA Guidance  │ • Risk Policies │   Reports       │   Standards     │ │
│ │ • EU Directives │ • HITL Rules    │ • SAR Examples  │ • Training      │ │
│ │ • FATF Standards│ • Escalation    │ • Court Cases   │   Materials     │ │
│ └─────────────────┴─────────────────┴─────────────────┴─────────────────┘ │
│                                                                             │
│                                    ↕                                       │
│                          🔗 ENHANCED WITH                                  │
│                                                                             │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │                      NEO4J GRAPH RAG SYSTEM                            │ │
│ │                                                                         │ │
│ │ 🕸️ Relationship-Based Knowledge Discovery:                              │ │
│ │                                                                         │ │
│ │   📋 REGULATION NODES ────APPLIES_TO───→ 🏢 CUSTOMER_TYPE              │ │
│ │        │                                      │                        │ │
│ │        │                                      ↓                        │ │
│ │        ↓                                 💰 TRANSACTION_LIMIT           │ │
│ │   ⚖️ COMPLIANCE_RULE ←──TRIGGERS──── 🚨 RISK_SCENARIO                  │ │
│ │        │                                      │                        │ │
│ │        ↓                                      ↓                        │ │
│ │   🔍 EDD_REQUIREMENT ────LEADS_TO───→ 👥 HITL_APPROVAL                │ │
│ │                                                                         │ │
│ │ 🎯 Intelligent Query Expansion:                                         │ │
│ │ • Topic Relationships: "PEP" → "Enhanced Due Diligence" → "HITL"       │ │
│ │ • Entity Connections: "High Risk Country" → "Additional Checks"        │ │
│ │ • Rule Chains: "Large Transaction" → "Source of Funds" → "SAR"         │ │
│ │ • Case Precedents: Similar investigations → Applied solutions           │ │
│ │                                                                         │ │
│ │ 📊 Graph Traversal Patterns:                                            │ │
│ │ ├─ 2-hop: Direct rule applications and immediate consequences           │ │
│ │ ├─ 3-hop: Secondary effects and related compliance requirements         │ │
│ │ ├─ Pattern matching: Similar case characteristics and outcomes          │ │
│ │ └─ Anomaly detection: Unusual relationship combinations                  │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ 🧠 Hybrid Search Process:                                                   │
│ 1️⃣ Elasticsearch: Fast text matching + document retrieval                  │
│ 2️⃣ Neo4j Graph: Relationship discovery + context expansion                 │
│ 3️⃣ Claude Analysis: Synthesis + reasoning + response generation            │
│                                                                             │
│ 📊 Customer Data Integration (if customer-specific):                        │
│ • Profile Analysis • Transaction History • Compliance Records              │
│ • Risk Assessment • Alert History • Investigation Status                   │
│ • Graph Connections • Related Cases • Pattern Matches                      │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────────────────┐
│ RESPONSE GENERATION & VALIDATION                                           │
│                                                                             │
│ 📝 Response Assembly:                                                       │
│ ├─ Executive Summary                                                        │
│ ├─ Detailed Analysis                                                        │
│ ├─ Regulatory References                                                    │
│ ├─ Action Recommendations                                                   │
│ ├─ Risk Considerations                                                      │
│ └─ Follow-up Requirements                                                   │
│                                                                             │
│ ✅ Quality Assurance:                                                       │
│ • Accuracy Verification                                                     │
│ • Completeness Check                                                        │
│ • Regulatory Compliance                                                     │
│ • Source Citation Validation                                                │
│ • Confidentiality Review                                                    │
│                                                                             │
│ 👥 HITL Approval Gate:                                                      │
│ • Internal Staff Queries: Direct delivery (no HITL required)               │
│ • External Customer Communications: Mandatory human review before delivery  │
└─────────────────────────────┬───────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        RESPONSE EXAMPLES                                   │
│                                                                             │
│ 🏛️ AML Query: "What are requirements for gold purchases over £10k?"        │
│ Response: "Under UK MLR 2017, Regulation 33-35..."                         │
│ + Source citations + Internal procedures + Risk factors                     │
│                                                                             │
│ 👤 Customer Report: "Generate KYC report for Customer #12345"              │
│ Response: Comprehensive report with:                                        │
│ • Customer profile • Risk assessment • Transaction summary                  │
│ • Compliance status • Outstanding requirements • Next review date          │
│                                                                             │
│ 📋 Policy Query: "How do we handle PEP customers?"                          │
│ Response: "Internal PEP Policy v2.1 specifies..."                          │
│ + EDD requirements + Approval workflows + Monitoring procedures             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 🤝 Human-in-the-Loop (HITL) Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           HITL TRIGGER MATRIX                              │
│                                                                             │
│ 🔴 MANDATORY HITL (Cannot proceed without human approval):                  │
│ ├─ 🚨 Account Blocking Decisions                                           │
│ ├─ 📋 SAR Filing Recommendations                                           │
│ ├─ 🏛️ Law Enforcement Notifications                                        │
│ ├─ 💰 High-Value Transaction Approvals (>£50k)                            │
│ ├─ 👤 PEP Customer Onboarding                                              │
│ ├─ 🌍 High-Risk Jurisdiction Customers                                     │
│ └─ 📧 External Customer Communications Only                                │
│                                                                             │
│ 🟡 CONDITIONAL HITL (Risk-based triggers):                                 │
│ ├─ 📊 Medium-High Risk Scores (70-85)                                      │
│ ├─ 🔍 EDD Investigation Results                                            │
│ ├─ ⚖️ Policy Exception Requests                                           │
│ ├─ 🤖 Agent Confidence < 80%                                               │
│ ├─ 📈 Unusual Pattern Detection                                            │
│ └─ 🔗 Network Analysis Findings                                            │
│                                                                             │
│ 🟢 OPTIONAL HITL (Best practice reviews):                                  │
│ ├─ 📋 Quarterly Case Reviews                                               │
│ ├─ 🎓 Training Case Studies                                                │
│ ├─ 📊 Performance Optimization                                             │
│ └─ 🔧 System Calibration                                                   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 🌊 Complete System Data Flow

```
                            🌐 EXTERNAL TRIGGERS
    ┌─────────────┬─────────────┬─────────────┬─────────────┬─────────────┐
    │ Transaction │ New Customer│ Staff Query │ Regulatory  │ System Alert│
    │ Submitted   │ Application │ Posted      │ Change      │ Generated   │
    └──────┬──────┴──────┬──────┴──────┬──────┴──────┬──────┴──────┬──────┘
           │             │             │             │             │
           ▼             ▼             ▼             ▼             ▼
    ┌─────────────────────────────────────────────────────────────────────────┐
    │                    🧠 MASTER SUPERVISOR                                 │
    │                 Intelligent Request Router                             │
    │ ┌─ Request Classification  ┌─ Risk Assessment  ┌─ Priority Assignment   │
    │ │                         │                   │                       │
    │ ├─ Context Analysis        ├─ Resource Planning├─ Workflow Selection    │
    │ │                         │                   │                       │
    │ └─ Supervisor Selection    └─ HITL Prediction  └─ Success Probability  │
    └──────┬─────────┬─────────┬─────────┬─────────┬─────────┬──────────────┘
           │         │         │         │         │         │
           ▼         ▼         ▼         ▼         ▼         ▼
    ┌─────────┐ ┌────────┐ ┌──────────┐ ┌────────┐ 📚 SWARM 🤖 SPECIALIZED
    │ONBOARDING│ │MONITOR-│ │INVESTIGA-│ │COMMUNIC-│    AGENTS    SERVICES
    │SUPERVISOR│ │ING     │ │TION      │ │ATION   │              
    │          │ │SUPER-  │ │SUPERVISOR│ │SUPER-  │ ┌──────────┐ ┌──────────┐
    │🔍 KYC    │ │VISOR   │ │          │ │VISOR   │ │Document  │ │Database  │
    │📋 Docs   │ │        │ │🕵️ Cases │ │        │ │Analysis  │ │Service   │
    │⚖️ Risk   │ │💰 Trans│ │📊 Evidence│ │💬 Query│ │Agent     │ │Layer     │
    │✅ Approve│ │🚨 Alerts│ │📋 SAR    │ │📚 KB   │ └──────────┘ └──────────┘
    └─────────┘ └────────┘ └──────────┘ └────────┘ ┌──────────┐ ┌──────────┐
           │         │         │         │        │Network   │ │Gmail     │
           ▼         ▼         ▼         ▼        │Analysis  │ │Service   │
    ┌─────────────────────────────────────────────┐ │Agent     │ │          │
    │           🎯 DECISION AGGREGATION           │ └──────────┘ └──────────┘
    │                                             │ ┌──────────┐ ┌──────────┐
    │ ├─ Multi-Agent Consensus                    │ │Risk      │ │HITL      │
    │ ├─ Risk Score Calculation                   │ │Assessment│ │Service   │
    │ ├─ Compliance Flag Resolution               │ │Agent     │ │          │
    │ ├─ HITL Requirement Assessment              │ └──────────┘ └──────────┘
    │ └─ Action Recommendation Generation         │
    └─────────────────┬───────────────────────────┘
                      │
              ┌───────┴───────┐
              │               │
              ▼               ▼
    🟢 AUTOMATED ACTIONS    👥 HUMAN REVIEW REQUIRED
    ├─ Account Approval     ├─ Compliance Manager Review
    ├─ Transaction Process  ├─ Senior Risk Officer Input  
    ├─ Standard Response    ├─ Legal Department Consult
    ├─ Monitoring Update    ├─ External Expert Opinion
    └─ System Notification  └─ Board Level Escalation
              │                          │
              ▼                          ▼
    ┌─────────────────────────────────────────────────────────────┐
    │                    📊 AUDIT & COMPLIANCE                    │
    │                                                             │
    │ ├─ Complete Decision Logging                                │
    │ ├─ Agent Reasoning Capture                                  │
    │ ├─ Human Approval Tracking                                  │
    │ ├─ Regulatory Report Generation                             │
    │ ├─ Performance Metrics                                      │
    │ └─ Continuous Learning Integration                          │
    └─────────────────────────────────────────────────────────────┘
```

---

*This comprehensive KYC Agent System provides enterprise-grade compliance automation with full human oversight, regulatory compliance, and audit capabilities for precious metals trading operations.*