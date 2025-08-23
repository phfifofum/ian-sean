# KYC Compliance Agent System - Technical Requirements Document

## Executive Summary
An intelligent multi-agent compliance system for bullion trading that combines supervisor orchestration for critical decisions with swarm collaboration for specialized tasks. The system leverages third-party verification services (Onfido/Sumsub) with manual fallbacks, automated regulatory updates, and event-driven compliance monitoring.

---

## System Architecture Boundaries

### Traditional Engineering (Outside Agent System)
**Core Infrastructure & Services**:
- **Database operations** (CRUD, indexing, migrations, backups)
- **API gateway** and load balancing
- **Authentication and authorization** (JWT, OAuth, RBAC)
- **File upload/download** and storage management
- **Email/SMS/WhatsApp** service integrations
- **Third-party API connectors** (Onfido/Sumsub wrappers)
- **Cron jobs and scheduled tasks** (regulatory updates, cleanup)
- **System monitoring** and health checks
- **Data validation** and schema enforcement
- **Rate limiting** and circuit breakers
- **Audit logging** infrastructure
- **Session management** and state persistence

### Agent Tool Nodes (LLM-Accessible Functions)
**Agent-Triggered Operations**:
- **Database queries** (customer lookup, transaction search, case retrieval)
- **Document analysis** (OCR, content extraction, validation)
- **Risk score calculations** (using provided business rules)
- **Compliance checks** (sanctions screening, PEP matching)
- **Report generation** (SAR narratives, risk assessments)
- **Communication drafting** (email content, notifications)
- **Case status updates** (workflow transitions, assignments)
- **Alert creation** (compliance flags, investigation triggers)
- **Graph queries** (relationship traversal, pattern detection)
- **Search operations** (document similarity, case matching)

### Pure Agent Reasoning (No Tool Nodes)
**Agent Decision-Making**:
- **Triage and routing** decisions ("What work is needed?")
- **Risk assessment** interpretation ("Is this customer high-risk?")
- **Policy interpretation** ("Does this violate AML requirements?")
- **Investigation strategy** ("What evidence should we collect?")
- **Communication tone** and content decisions
- **Escalation decisions** ("Does this need human review?")
- **Pattern analysis** and anomaly detection reasoning

### Decision Matrix Examples

#### Customer Onboarding Flow:
- **Traditional Engineering**: File upload endpoint, database customer record creation
- **Agent Tool Node**: Document OCR analysis, sanctions screening API call
- **Agent Reasoning**: "Is this customer acceptable based on screening results?"
- **Traditional Engineering**: Send approval/rejection email via email service

#### Transaction Monitoring:
- **Traditional Engineering**: Real-time transaction ingestion, threshold calculations
- **Agent Tool Node**: Query transaction history, check customer risk score
- **Agent Reasoning**: "Does this pattern indicate suspicious activity?"
- **Traditional Engineering**: Create alert record in database

#### Investigation Process:
- **Traditional Engineering**: Evidence file storage, case record updates
- **Agent Tool Node**: Graph traversal queries, document similarity search
- **Agent Reasoning**: "How do these evidence pieces connect?"
- **Traditional Engineering**: Generate and store final investigation report

---

## Claude Code Project Prompt Structure

### CRITICAL: Factual Data Handling Requirements + Latest Best Practices Research
**Agents must NEVER**:
- Make up customer data points or financial information
- Assume missing compliance information
- Extrapolate regulatory requirements without source documentation
- Generate fictional transaction patterns or risk scores
- Create synthetic customer profiles or business relationships
- Invent policy interpretations or regulatory guidance

**Agents must ONLY**:
- Work with explicitly provided data
- Reference documented regulatory requirements
- Use verified third-party service responses
- Indicate when information is missing or unavailable
- Request additional data rather than assume values
- Cite specific sources for all compliance determinations

**Research Requirements for Implementation**:
- **Web search for latest LangGraph tool node best practices** and patterns
- **Research current LangGraph supervisor-worker architectures** and state management
- **Investigation of LangGraph HITL (Human-in-the-Loop) implementations** and approval workflows
- **Analysis of LangGraph structured workflow patterns** vs ReAct implementations
- **Review of LangGraph multi-agent handoff protocols** and state passing
- **LangGraph Open Research Integration**: For complex compliance reports requiring deep analysis, integrate https://github.com/langchain-ai/open_deep_research for comprehensive regulatory research and report generation

### Development Purpose and Scope

**This Technical Requirements Document is designed to provide Claude Code with sufficient instructions to generate modular .md documentation files for each system component.**

**Document Output Goal**:
- Generate separate, detailed .md files for each feature and service
- Each file should contain complete technical specifications for implementation
- Modular structure allows independent development of system components
- Documentation should be implementation-ready without requiring assumptions

**Key Constraint - Factual Data Only**:
- All agent implementations must work exclusively with provided data
- No generation of synthetic customer information, transaction patterns, or risk scores
- Missing data should trigger data collection workflows, not assumptions
- Regulatory interpretations must cite specific source documentation
- System should gracefully handle incomplete data rather than filling gaps

### Primary Instructions for Claude Code
```
Create a comprehensive project plan with MODULAR DOCUMENTATION FILES for a KYC Compliance Agent System. Each component should be documented in separate .md files with sufficient technical detail for implementation.

DOCUMENTATION STRUCTURE - Generate these specific modular files:

1. **Project Planning Document** (`docs/project-plan.md`)
   - Phase-by-phase implementation roadmap
   - Technology stack decisions for each phase
   - Development milestones and deliverables
   - Testing strategies and quality gates

2. **Database Schema Documentation** (`docs/database-schema.md`)
   - Phase 1: SQLite schema with core tables + Neo4j graph structure
   - Phase 2: PostgreSQL schema + enhanced Neo4j + vector database design
   - Phase 3: Production schema with scaling considerations
   - Migration strategies between phases
   - Data validation and integrity requirements
   - NEVER include sample data or fictional records

3. **Agent Architecture Documentation** (`docs/agent-architecture.md`)
   - LangGraph-based agent implementations (Structured + selective ReAct)
   - Supervisor vs swarm responsibilities and boundaries
   - HITL requirements and approval workflows
   - Tool node specifications (read-only vs write operations)
   - Agent communication protocols and handoff patterns
   - Error handling for missing or invalid data

4. **UI Specifications** (`docs/ui-specifications.md`)
   - React component architecture
   - HITL approval interface designs
   - Deterministic UI trigger specifications
   - Dashboard and reporting interface requirements
   - Customer-facing portal specifications
   - Mobile-responsive design patterns

5. **API Integration Specifications** (`docs/api-integrations.md`)
   - Third-party service integration patterns (Onfido/Sumsub)
   - Communication service APIs (Email/SMS/WhatsApp)
   - Database connection and query patterns
   - Error handling and fallback procedures
   - Rate limiting and retry logic

6. **Security and Compliance Specifications** (`docs/security-compliance.md`)
   - Data protection and GDPR compliance requirements
   - Audit trail and logging specifications
   - Access control and permission models
   - Regulatory reporting requirements
   - Data retention and archival policies

Each modular file should include:
- Detailed technical specifications for that specific component
- Integration points with other modules
- Phase-specific implementation requirements (MVP → Full → Production)
- Security and compliance considerations
- Testing and validation approaches
- NEVER include fictional data examples or made-up scenarios
```

---

## Project Structure for Claude Code

### Repository Structure
```
kyc-compliance-system/
├── docs/
│   ├── project-plan.md
│   ├── database-schema.md
│   ├── agent-architecture.md
│   └── ui-specifications.md
├── backend/
│   ├── database/
│   │   ├── migrations/
│   │   └── seeds/
│   ├── agents/
│   │   ├── supervisor/
│   │   ├── swarms/
│   │   └── shared/
│   ├── api/
│   └── config/
├── frontend/
│   ├── components/
│   ├── pages/
│   └── utils/
├── infrastructure/
│   ├── local/
│   ├── development/
│   └── production/
└── tests/
```

### Development Phases

#### Phase 1: Local MVP (Weeks 1-4)
**Goal**: Basic functioning system with simplified features
- **Elasticsearch** for document storage and basic search
- Local Neo4j instance for graph relationships
- Single supervisor agent with basic routing
- Simple React UI for case management
- Mock third-party services
- Email-only communication
- Manual fallback workflows
- **Basic graph queries and relationship traversal**
- **Simple regulatory knowledge navigation**

#### Phase 2: Local Development Full (Weeks 5-12)
**Goal**: Complete feature set for local development
- **Enhanced Elasticsearch** with full-text search, analytics, and vector search capabilities
- PostgreSQL + Redis + Neo4j setup
- Full agent swarm architecture
- Complete UI with all modules
- Real third-party integrations (test mode)
- Multi-channel communication
- Advanced monitoring and logging
- **LangGraph Open Research integration** for complex compliance reports
- **Full semantic search and similarity matching** (via Elasticsearch vector search)
- **Complex graph analytics and traversal**
- **RAG-enabled agent responses**

#### Phase 3: Production Ready (Weeks 13-20)
**Goal**: Scalable, secure, compliant production system
- Cloud infrastructure (AWS/Azure)
- Production-grade security
- High availability setup
- Production third-party integrations
- Comprehensive monitoring
- Compliance audit trails
- Performance optimization
- **Enterprise-scale vector operations**
- **Advanced graph machine learning**
- **Multi-modal semantic search capabilities**

---

## Agent Agency Classification

### High Agency (Unknown Inputs/Processes)
**Use Cases**:
- Staff asking compliance questions about policy interpretation
- "Generate a compliance report on [Company X]" with undefined scope
- "What are the AML requirements for this new business type?"
- Complex investigation queries: "Analyze suspicious patterns for Customer Y"
- Multi-jurisdictional compliance questions with varying requirements
- Ad-hoc regulatory interpretation requests

**Implementation**: 
- **ReAct Agents** with full tool access
- **Supervisor + Worker Architecture** for complex multi-step processes
- **LLM Tool Nodes** for dynamic decision-making and process selection
- **Flexible Tool Selection** based on reasoning

### Low Agency (Known Inputs/Outputs, Generative Content)
**Use Cases**:
- Transaction threshold breaches trigger standard AML workflows
- Customer onboarding status updates → generate appropriate email notifications
- Document rejection → generate explanation letter with specific reasons
- SAR filing requirements met → generate compliant report narrative
- Periodic review due → generate risk assessment summary
- Policy violation detected → generate standard escalation notification

**Implementation**:
- **Structured Workflows** with predefined paths
- **LLM Tool Nodes** for content generation (emails, reports, notifications)
- **Triage Flows** with conditional branching based on business rules
- **Template-based Generation** with dynamic content insertion

### Purely Deterministic (Traditional Software)
**Use Cases**:
- Database CRUD operations (create, read, update, delete)
- API calls to third-party services (Onfido/Sumsub)
- File upload/download and storage operations
- Threshold calculations and rule evaluations
- Status updates and workflow state transitions
- Data validation and format checking
- Scheduled jobs and cron tasks
- Simple notifications without content generation

**Implementation**:
- **Standard Tool Nodes** (no LLM wrapper needed)
- **Direct API Integrations**
- **Database Operations**
- **File System Operations**
- **Workflow State Management**

---

## Multi-Business Flexibility Architecture

### Configuration-Driven Compliance
**Business-Specific Configuration**:
- **Policy Rule Engine**: JSON/YAML configuration files per business type
- **Threshold Matrices**: Configurable risk scores and limits per jurisdiction
- **Workflow Templates**: Customizable process flows per business vertical
- **Communication Templates**: Branded email/SMS templates per organization
- **Regulatory Mapping**: Jurisdiction-specific requirement mappings

**Single KYC Agent, Multiple Contexts**:
- **Context Injection**: Business type and jurisdiction passed with each request
- **Dynamic Policy Loading**: Agent loads relevant rules based on context
- **Flexible Tool Selection**: Same tools, different parameters per business
- **Unified State Management**: Common state schema across all business types

### Implementation Architecture by Agency Level

#### High Agency Implementation
```
Staff Query → Supervisor (Triage) → ReAct Agent → Tool Selection → Multi-Step Reasoning → Report Generation
```
**Example Flow**: "Generate compliance report on Company X"
1. **Supervisor**: Determines this needs investigation and reporting
2. **ReAct Agent**: Reasons through what data to collect, which tools to use
3. **Dynamic Tool Selection**: Customer DB, transaction history, risk scoring, regulatory checks
4. **Multi-Step Analysis**: Connects patterns, assesses compliance gaps
5. **Report Generation**: Creates comprehensive compliance assessment
6. **LangGraph Open Research**: For complex regulatory analysis requiring deep research across multiple sources

**Complex Report Generation**: 
- **Standard Reports**: Use structured workflows with LLM content generation
- **Deep Research Reports**: Integrate LangGraph Open Research (https://github.com/langchain-ai/open_deep_research) for comprehensive regulatory analysis, multi-source research, and detailed compliance assessments

#### Low Agency Implementation  
```
Trigger Event → Triage Flow → Structured Workflow → LLM Content Generation → Delivery
```
**Example Flow**: Transaction exceeds threshold
1. **Trigger**: $15k transaction detected (deterministic)
2. **Triage**: Routes to AML monitoring workflow (rule-based)
3. **Structured Workflow**: Standard enhanced due diligence process
4. **LLM Tool Node**: Generates customer notification email
5. **Delivery**: Sends via configured communication channel

#### Deterministic Implementation
```
Event → Rule Evaluation → Direct Action → State Update → Audit Log
```
**Example Flow**: Document upload
1. **Event**: File uploaded to secure folder
2. **Validation**: File type, size, security scan (traditional code)
3. **Database Update**: Record document metadata
4. **Status Update**: Update customer onboarding progress
5. **Audit Trail**: Log all actions with timestamps

---

## Agent Architecture Strategy

### Human-in-the-Loop (HITL) Requirements
- **ALL database writes affecting customer records**
- **ALL customer communications** (email, SMS, WhatsApp, calls)
- **ALL final compliance decisions** (approvals, rejections, escalations)
- **ALL SAR filings and regulatory submissions**
- **ALL policy exceptions and overrides**
- **ALL physical world verifications and audits**:
  - Document authenticity verification requiring physical inspection
  - Premises visits and location verification
  - Physical inventory checks and vault audits
  - In-person identity verification meetings
  - Physical document collection and courier arrangements
  - Vault access and precious metals inspection
  - Third-party audit coordination and attendance
  - Physical security assessments
  - Any compliance check requiring human presence or physical action

### Supervisor Architecture

#### Decision Authority Matrix

**Supervisor Function** (Triage and State Management):
- Assess incoming requests and determine required actions
- Route to appropriate swarm with complete state context
- Document routing reasoning for audit compliance
- Manage state transitions and updates from swarms

**Handoff Protocol** (System Prompt Driven):
- Supervisor evaluates: "What type of work is needed here?"
- Routes with reasoning: "Routing to [Swarm] because [reason]"
- Passes state: Complete case context and current status
- Receives updates: Modified state and completion status
- **Handoff logic programmed in system prompts for each agent type**

**Primary Compliance Supervisor**:
- **Agent Reasoning**: Triage assessment - "What work is needed?" and "Which swarm can handle this?"
- **Tool Functions**: State management, audit logging, swarm routing
- **Routing Examples**: 
  - "New customer → Route to Onboarding Swarm for verification"
  - "Suspicious transaction → Route to Investigation Swarm for analysis"
  - "Document submitted → Route to Onboarding Swarm for review"

### Specialist Agent Swarms

**Onboarding Swarm** (Mixed Agency):
- **Identity Verification Agent** (Low Agency): 
  - *Traditional Engineering*: File upload endpoints, database record creation
  - *Agent Tool Node*: OCR document analysis, Onfido/Sumsub API calls, sanctions screening
  - *Agent Reasoning*: Document authenticity assessment, risk flag identification
  - *HITL Events*: Physical document inspection requests

- **Document Collection Agent** (Low Agency):
  - *Traditional Engineering*: Email service integration, file storage management
  - *Agent Tool Node*: Document completeness checking, customer record queries
  - *Agent Reasoning*: Follow-up strategy determination, communication content decisions
  - *HITL Events*: Physical document collection arrangements

- **Risk Scoring Agent** (Mixed Agency):
  - *Traditional Engineering*: Risk calculation algorithms, database updates
  - *Agent Tool Node*: Customer data retrieval, external data lookups, score calculations
  - *Agent Reasoning*: Risk factor interpretation, unusual pattern identification
  - *HITL Events*: Physical verification requirements

**Monitoring Swarm** (Pattern Detection and Analysis):
- **Transaction Monitor Agent**: 
  - *Agent Reasoning*: Threshold analysis, pattern recognition, anomaly detection
  - *Tool Functions*: Transaction database queries, real-time data polling, alert creation
  - *HITL Events*: Physical vault reconciliation, inventory audits, precious metals inspection
- **Pattern Detection Agent**: 
  - *Agent Reasoning*: Behavioral trend analysis, suspicious pattern identification
  - *Tool Functions*: Graph database queries, statistical calculations, data aggregation
  - *HITL Events*: Physical surveillance requirements, location monitoring, site visits
- **Alert Generation Agent**: 
  - *Agent Reasoning*: Priority assessment, routing decisions, urgency determination
  - *Tool Functions*: Alert database operations, notification sending, workflow triggers
  - *HITL Events*: Emergency response coordination, physical security alerts

**Investigation Swarm** (High Agency):
- **Evidence Gathering Agent** (High Agency): 
  - *Traditional Engineering*: File storage systems, database indexing, backup procedures
  - *Agent Tool Node*: Multi-database queries, document retrieval, external API lookups
  - *Agent Reasoning*: Investigation scope determination, evidence relevance assessment
  - *HITL Events*: Physical evidence collection requests

- **Analysis Agent** (High Agency):
  - *Traditional Engineering*: Graph database maintenance, statistical computation infrastructure
  - *Agent Tool Node*: Graph traversal queries, pattern correlation analysis, similarity searches
  - *Agent Reasoning*: Evidence connection analysis, multi-step investigation reasoning
  - *Read-Only Access*: No database writes, analysis output only
  - *HITL Events*: Expert analysis requests, forensic examination needs

- **SAR Filing Agent** (Mixed Agency):
  - *Traditional Engineering*: Regulatory submission infrastructure, compliance reporting systems
  - *Agent Tool Node*: Report template processing, regulatory database queries, submission formatting
  - *Agent Reasoning*: Filing necessity determination, regulatory interpretation
  - *HITL Required*: All regulatory submissions
  - *HITL Events*: Physical document submissions, regulatory meetings

**Communication Swarm** (Low Agency):
- **Customer Communication Agent** (Low Agency): 
  - *Traditional Engineering*: Email/SMS/WhatsApp service integrations, delivery tracking, template management
  - *Agent Tool Node*: Customer record queries, communication history retrieval, template selection
  - *Agent Reasoning*: Message tone determination, channel selection, content personalization
  - *HITL Required*: All customer communications must be approved

- **Staff Notification Agent** (Low Agency):
  - *Traditional Engineering*: Internal messaging systems, task management integration, calendar systems
  - *Agent Tool Node*: Staff directory queries, workload assessment, notification routing
  - *Agent Reasoning*: Urgency assessment, recipient selection, escalation timing
  - *HITL Required*: High-priority escalations need approval

- **Follow-up Agent** (Mixed Agency):
  - *Traditional Engineering*: Scheduling systems, reminder infrastructure, status tracking databases
  - *Agent Tool Node*: Response tracking queries, status updates, escalation triggers
  - *Agent Reasoning*: Response evaluation, follow-up strategy, escalation decisions
  - *HITL Required*: Escalation actions and customer follow-ups

---

## Development Implementation Strategy

### Phase 1: Local MVP Implementation

#### Database Setup (Elasticsearch + Neo4j)
**Elasticsearch Indices**:
- `customers` - Customer information with full-text search
- `documents` - Document content and metadata with search capabilities
- `verifications` - Verification attempts and results
- `cases` - Investigation cases with searchable content
- `alerts` - System-generated alerts with filtering
- `communications` - Message tracking with full-text search
- `audit_logs` - Searchable audit trail with time-based indexing

**Neo4j Graph (Local)**:
- **Basic Regulatory Graph**:
  - Core regulation nodes (MLR 2017, FCA key rules)
  - Simple requirement relationships
  - Basic policy hierarchy
- **Customer Network Graph**:
  - Customer nodes with basic attributes
  - Simple beneficial ownership relationships
  - Basic transaction connections
- **Case Graph**:
  - Investigation case nodes
  - Evidence relationship mapping
  - Simple decision pathways

#### Agent Architecture (Simplified)
**Single Supervisor Agent**:
- **Critical Decision Making**: Risk-based routing of cases
- **Policy Enforcement**: Applying compliance rules and thresholds
- **Escalation Management**: Determining when human review is required
- **Exception Handling**: Managing edge cases and system errors
- **Audit Trail Creation**: Logging all decisions for compliance

**Mock Swarm Capabilities** (Single agent simulating):
- Simple document verification workflows
- Basic transaction monitoring alerts
- Standard communication templates
- File-based decision trees

**Core Workflows**:
- **Supervisor-Only**: Customer risk assessment, sanctions screening results, case escalation decisions
- **Simulated Swarm**: Document collection, basic verification checks, standard notifications

#### UI Components (React)
**Essential Interfaces**:
- Customer onboarding portal
- Case management dashboard
- Document review interface
- Alert monitoring screen
- Basic reporting views

#### Mock Services
- Simulated Onfido/Sumsub responses
- Mock email service
- Fake regulatory data feeds
- Test transaction data generators

### Phase 2: Local Development Full Implementation

#### Enhanced Database (Elasticsearch + PostgreSQL + Redis + Neo4j)
**Elasticsearch (Primary Document Store)**:
- **Customer documents** (passports, licenses, certificates) with OCR content
- **Case files** and investigation documentation with full-text search
- **Communication records** (emails, messages) with threading and search
- **Audit logs** with time-based indexing and compliance reporting
- **Alert records** with real-time monitoring and analytics
- **Vector search capabilities** for semantic similarity across documents
- **Custom analyzers** for compliance-specific terminology
- **Time-series data** for transaction monitoring dashboards

**PostgreSQL (Transactional & Master Data)**:
- **Customer master records** (identity, status, risk scores, onboarding progress)
- **Financial transaction tables** (amounts, dates, counterparties, transaction types)
- **Case management** (case status, assignments, workflow states, approvals)
- **User management** (staff accounts, roles, permissions, HITL queues)
- **Configuration tables** (business rules, thresholds, policy parameters)
- **Referential integrity** and ACID compliance for critical business data

**Neo4j Graph Database**:
- **Regulatory Knowledge Graph**:
  - Regulation nodes → requirement nodes → control mappings
  - Policy interpretation chains and compliance hierarchies
- **Customer Relationship Networks**:
  - Beneficial ownership structures and corporate hierarchies
  - Transaction flow networks and fund movement patterns
- **Risk Propagation Analysis**:
  - How risk scores flow through customer networks
  - Suspicious activity pattern recognition
- **Investigation Decision Trees**:
  - Evidence relationship mapping and investigation pathways

**Redis (Performance & Queuing)**:
- **Session management** and user context caching
- **API response caching** for frequently accessed data
- **Message queues** for agent-to-agent communication
- **Real-time counters** for transaction monitoring
- **Background job scheduling** and task management

#### Complete Agent Swarm Architecture
**Supervisor Layer**:
- Intelligent routing algorithms
- Risk-based decision making
- Escalation management
- Policy enforcement engine

**Specialized Swarms**:
- Onboarding swarm (3 agents)
- Monitoring swarm (3 agents)
- Investigation swarm (3 agents)
- Communication swarm (3 agents)

**Agent Infrastructure**:
- LangGraph state management
- Inter-agent handoff protocols
- Memory persistence
- Error handling and recovery

#### Advanced UI Features
**Enhanced Interfaces**:
- Static report generation
- Real-time dashboards
- Advanced search and filtering
- Workflow management
- Configuration interfaces
- Analytics and metrics

**Standard UI Components**:
- Form-based data entry
- Table-based data display
- Chart and graph visualization
- File upload and management

#### Real Integrations (Test Mode)
- Onfido/Sumsub sandbox environments
- Email service providers
- WhatsApp Business API (test)
- Regulatory data feeds (test)
- Document storage services

### Phase 3: Production Ready Implementation

*Note: Production scaling details removed from this roadmap - focus on local development and testing*

**Production Readiness Features**:
- Security hardening and access controls
- Comprehensive audit logging
- Real third-party service integrations
- Performance monitoring and optimization
- Regulatory compliance validation
- Data backup and recovery procedures

---

## Technical Infrastructure

### Data Architecture

#### Elasticsearch (Primary Document & Search Store)
- **Customer documents** and KYC documentation with full-text search
- **Case investigation files** and evidence with search capabilities
- **Communication logs** and message threads with search
- **Audit trails** with time-series indexing and search
- **Transaction monitoring alerts** and compliance flags
- **Vector search for semantic similarity** across all document types
- **Real-time analytics and aggregations** for compliance dashboards

#### PostgreSQL (Transactional & Relational Data)
- **Customer master records** (core identity, status, risk scores)
- **Transaction history tables** (financial transactions, amounts, dates)
- **Case management workflows** (case status, assignments, approvals)
- **User accounts and permissions** (staff access, roles, HITL queues)
- **Configuration and business rules** (thresholds, policies, workflows)
- **Referential integrity** for all relational data

#### Neo4j (Relationships & Graph Analysis)
- **Regulatory framework relationships** (regulations → requirements → controls)
- **Customer network graphs** (beneficial ownership, corporate structures)
- **Risk propagation networks** (how risk flows through relationships)
- **Investigation pathways** (evidence connections, decision trees)
- **Graph-based vector similarity** for relationship pattern matching

#### Redis (Cache/Queue/Session)
- **API response caching** and temporary data
- **Message queuing** for agent communication
- **Session state** and user context
- **Real-time counters** and rate limiting
- **Background job queues** and task management

### Integration Layer

#### API Management
- Onfido/Sumsub orchestration
- Webhook endpoint management
- Rate limiting and retry logic
- Circuit breaker patterns
- API response caching

#### Event Bus
- Transaction event streaming
- Regulatory update propagation
- Agent communication
- State change notifications

#### Message Brokers
- Multi-agent coordination
- Async task processing
- Dead letter queues
- Priority routing

### Agent Infrastructure

#### LangGraph Architecture Pattern
**Hybrid Approach** (Structured Workflows + Selective ReAct):

**Structured Workflow Approach** (For Compliance Operations):
- **Compliance workflows require predictable, auditable decision paths**
- **Regulatory requirements mandate clear reasoning chains**
- **Deterministic state transitions for audit compliance**

**ReAct Agent Pattern** (For Dynamic Analysis Only):
- **Investigation analysis where flexible reasoning is needed**
- **Pattern detection requiring multi-step exploration**
- **Evidence correlation with complex data relationships**
- **NO database writes or customer communication allowed**

**Deterministic Triggers** (For UI Generation):
- **Status changes trigger UI updates** (case opened/closed, document approved/rejected)
- **Data thresholds crossed** (risk score changes, transaction limits exceeded)
- **Workflow state transitions** (verification complete, escalation triggered)
- **Time-based events** (review deadlines, follow-up reminders)

**Agent Implementation Patterns**:

**Supervisor Agents** - **Structured Decision Graph**:
```
Input → Risk Assessment → Policy Check → HITL Decision Gate → Tool Execution → Audit Log
```
- Explicit state transitions
- Mandatory HITL checkpoints for critical actions
- Predictable routing logic
- Human approval workflows

**Swarm Agents** - **Task-Specific Workflows**:
```
Trigger → Analysis → Tool Selection → HITL Gate → Execution → Result Validation → Handoff
```
- Specialized workflow paths per agent type
- HITL gates before any external actions
- Clear tool selection criteria  
- Inter-agent handoff protocols

**Investigation ReAct Agents** - **Analysis Only**:
```
Evidence → Reasoning → Tool Query → Analysis → Reasoning Loop → Report Generation
```
- NO database writes (read-only access)
- NO customer communication
- **NEVER make up missing data points**
- **NEVER assume transaction patterns or customer behaviors**
- Analysis and recommendation output only based on available data
- **Must indicate when data is insufficient for analysis**
- Results passed to structured workflow for HITL approval

**Tool Integration Strategy**:
- **Read-Only Tools**: Database queries, API lookups, file reading (ReAct agents can use)
- **Write Tools**: Database updates, messaging, API submissions (HITL required)
- **UI Generation Tools**: Status updates, report formatting (deterministic triggers)
- **Analysis Tools**: Pattern detection, correlation analysis (ReAct agents can use)
- **Data Validation**: All tools must validate data existence before processing
- **No Synthetic Data**: Tools must never generate or assume missing data points

#### Orchestration Layer
- Workflow state machines
- Parallel processing
- Error handling
- Retry mechanisms
- SLA monitoring

#### Monitoring & Observability
- Agent performance metrics
- Decision audit trails
- LangSmith integration
- Cost tracking
- Latency monitoring

---

## Precious Metals Industry-Specific Requirements

### Responsible Sourcing Compliance

#### Chain of Custody Management
- **Material Origin Tracking**: Document source of all precious metals (LSM, ASM, recycled, grandfathered)
- **Supplier Due Diligence**: Verify all suppliers against LBMA Good Delivery List → **HITL Event**: Physical site visits to suppliers
- **Conflict Minerals Assessment**: CAHRA (Conflict-Affected High-Risk Areas) screening → **HITL Event**: On-ground verification in source regions
- **Recycled Material Verification**: Ensure no mining material enters via recycling stream → **HITL Event**: Physical material inspection and testing
- **Transport Documentation**: Bills of lading, insurance, customs declarations → **HITL Event**: Physical shipment verification and escort

#### LBMA/LPPM Compliance
- **Annual Audit Preparation**: Coordinate third-party ISAE 3000 audits → **HITL Event**: Physical audit attendance and facility access
- **Incident Management**: 11-step incident review process for reputational issues → **HITL Event**: Physical incident investigation and evidence collection
- **Zero Tolerance Lists**: Maintain and check against LBMA zero tolerance lists
- **Multi-Metal Compliance**: Gold, silver, platinum, palladium specific requirements → **HITL Event**: Physical testing and verification of each metal type
- **Assurance Provider Rotation**: Track 10-year rotation requirements → **HITL Event**: Physical handover meetings with new auditors

#### Industry-Specific Monitoring
- **Bullion Trading Patterns**: Monitor for market manipulation, spoofing
- **Vault Allocations**: Verify physical holdings match trading positions
- **Refiner Relationships**: Enhanced due diligence on intermediate refiners
- **ASM Sources**: Special procedures for artisanal small-scale mining
- **Cash Restrictions**: No cash except ASM transactions with approval

### Physical Security & Inventory

#### Vault Management Compliance
- **Segregated Storage**: Ensure proper allocation and segregation
- **Bar List Reconciliation**: Daily matching of physical to records → **HITL Event**: Physical vault audits
- **Weight & Purity Verification**: Assay certificate validation → **HITL Event**: Physical precious metals testing
- **Insurance Coverage**: Verify adequate coverage for holdings
- **Audit Trail**: Complete chain of custody documentation → **HITL Event**: Physical custody transfers

#### Product Authentication
- **Hallmark Verification**: Check refiner stamps and serial numbers → **HITL Event**: Physical examination of bullion
- **Counterfeit Detection**: Procedures for identifying fake products → **HITL Event**: Physical authentication testing
- **Certificate Validation**: Verify assay and origin certificates → **HITL Event**: Physical certificate inspection
- **Good Delivery Standards**: Weight, dimensions, purity compliance → **HITL Event**: Physical measurement and testing

### Market Conduct Compliance

#### Price Manipulation Prevention
- **Benchmark Fixing**: Monitor for attempts to influence LBMA price
- **Spoofing Detection**: Identify false orders to move prices
- **Wash Trading**: Detect circular trading patterns
- **Front Running**: Monitor for trading ahead of large client orders

#### Fair Trading Practices
- **Spread Monitoring**: Ensure fair bid-ask spreads
- **Premium Transparency**: Clear disclosure of premiums over spot
- **Storage Fee Disclosure**: Transparent vault and insurance costs
- **Delivery Terms**: Clear T+2 settlement procedures

---

## Core Functional Components

### 1. Verification Service Orchestration

#### Primary Services (Onfido/Sumsub)
When available, the system leverages:
- **Identity Document Verification**: Passport, driver's license, national ID validation
- **Biometric Verification**: Facial recognition and liveness checks
- **PEP Screening**: Politically exposed persons databases
- **Sanctions Screening**: OFAC, UN, EU, UK sanctions lists
- **Adverse Media Screening**: Negative news monitoring
- **Criminal Watchlist Checks**: Interpol, FBI, local databases

#### Manual Fallback Procedures
When third-party services unavailable:
- **Document Review Queue**: Manual verification interface
- **Checklist Workflows**: Guided manual verification steps
- **Four-eyes Principle**: Dual approval for manual verifications
- **Photo Verification**: Manual comparison of ID photos
- **Document Authentication**: Manual checks for forgery indicators
- **Reference Checks**: Manual verification calls/emails

### 2. Event Triggers and Scheduling

#### External Event Triggers
- **Transaction Events**: Amount thresholds, velocity changes, new patterns
- **Customer Updates**: Profile changes, new products, address changes
- **Regulatory Alerts**: Sanctions list updates, new PEP designations
- **Market Events**: High-risk jurisdiction changes, regulatory updates
- **Third-party Notifications**: Onfido/Sumsub webhooks, bank notifications

#### Scheduled Jobs (Cron)
- **Regulatory Updates**: 
  - Daily: Sanctions list updates
  - Weekly: PEP database refresh
  - Monthly: Regulatory guidance checks
  - Quarterly: Policy review triggers
  
- **Periodic Reviews**:
  - Risk-based customer refresh cycles
  - Portfolio risk assessment
  - Dormant account reviews
  - License/certification expiry checks

- **System Maintenance**:
  - Model retraining schedules
  - False positive analysis
  - Performance metric calculation
  - Audit log archival

#### Self-Learning Updates
- **Regulatory Intelligence Agent** autonomously:
  - Monitors UK government sites for AML/CTF updates
  - Scrapes FCA notices and JMLSG guidance changes
  - Updates internal knowledge graph with new requirements
  - Generates alerts for material regulatory changes
  - Creates draft policy updates for human review

### 3. Decision Framework

#### Risk-Based Approach
All decisions calibrated by risk level:
- **Customer Risk**: Individual vs Corporate, PEP status, Geographic location
- **Product Risk**: Transaction size, Frequency, Complexity
- **Channel Risk**: Face-to-face vs Remote, Direct vs Introduced
- **Jurisdictional Risk**: High-risk countries, Sanctions exposure

#### Automated Decision Rules
- **Green Path**: Automatic approval for low-risk, clear matches
- **Amber Path**: Enhanced checks for medium-risk
- **Red Path**: Manual review required for high-risk
- **Black Path**: Automatic rejection for sanctions matches

### 4. Knowledge Management

#### Regulatory Knowledge Graph (Neo4j)
Structured storage of:
- **UK Regulations**: MLR 2017, Proceeds of Crime Act, Terrorism Act
- **FCA Requirements**: Handbook rules, guidance, notices
- **JMLSG Guidance**: Sector-specific requirements
- **FATF Standards**: 40 Recommendations implementation
- **Company Policies**: Internal procedures and thresholds
- **Case Law**: Relevant enforcement actions and precedents
- **LBMA/LPPM Standards**: Responsible Gold/Silver/Platinum/Palladium Guidance
- **OECD Due Diligence**: Guidance for responsible supply chains
- **Industry Standards**: RMI, RJC, ISO standards for precious metals
- **Trade Regulations**: Import/export requirements, customs procedures

#### Query Capabilities
- Natural language regulatory search
- Requirement mapping to controls
- Policy interpretation engine
- Compliance gap analysis
- Regulatory change impact assessment

### 5. Communication Infrastructure

#### Multi-Channel Support
- **Email Integration**: 
  - Outlook/Gmail via IMAP/SMTP
  - Attachment handling
  - Thread management
  
- **WhatsApp Business**:
  - Verified business messaging
  - Media handling
  - Quick replies
  
- **Platform Messaging**:
  - In-app notifications
  - Secure document upload
  
- **Voice (Future)**:
  - Automated verification calls
  - Voice biometrics

#### Response Management
- **Webhook Handlers**: Real-time response processing
- **Email Monitors**: Periodic inbox checking
- **Message Queues**: Asynchronous processing
- **State Management**: Conversation context tracking
- **Timeout Handling**: Escalation for non-responses

---

## Compliance Capabilities

### Core Compliance Functions

#### Customer Due Diligence
- Identity verification
- Beneficial ownership identification
- Source of funds/wealth checks
- Business purpose understanding
- Risk categorization
- **Precious Metals Specific**: Verify refiner/dealer certifications

#### Ongoing Monitoring
- Transaction surveillance
- Behavioral analysis
- Periodic reviews
- Event-driven reassessment
- Continuous screening
- **Cash Transaction Monitoring**: Flag transactions >$10,000 (CTR requirement)
- **Velocity Monitoring**: Rapid buy/sell patterns indicating layering

#### Screening Services
- Real-time sanctions checking
- PEP identification
- Adverse media monitoring
- Criminal database checks
- Relatives and close associates
- **LBMA Good Delivery List**: Verify counterparty refiners
- **Responsible Sourcing Lists**: RMI, RJC conformant refiners

#### Reporting
- Suspicious Activity Reports (SARs)
- Currency Transaction Reports (CTRs)
- Management Information (MI)
- Regulatory returns
- Internal audit reports
- **LBMA Compliance Reports**: Annual responsible sourcing disclosures
- **Country of Origin Reports**: Track source of precious metals

### Risk Management

#### Risk Assessment
- Customer risk scoring
- Geographic risk evaluation
- Product risk assessment
- Aggregated portfolio risk
- Emerging risk identification

#### Control Framework
- Preventive controls
- Detective controls
- Corrective controls
- Compensating controls
- Control effectiveness testing

#### Quality Assurance
- Sampling methodology
- Review checklists
- Calibration sessions
- Remediation tracking
- Trend analysis

### Regulatory Alignment

#### Data Protection
- GDPR compliance
- Data minimization
- Purpose limitation
- Retention policies
- Subject access requests

#### Record Keeping
- 5-year retention minimum
- Immutable audit logs
- Evidence preservation
- Chain of custody
- Legal hold capabilities

#### Regulatory Engagement
- Examination readiness
- Information requests
- Enforcement response
- Remediation programs
- Relationship management

---

## Success Metrics

### Operational Metrics
- Straight-through processing rate
- False positive reduction
- Average case resolution time
- Agent utilization rates
- System availability

### Compliance Metrics
- Screening coverage percentage
- SAR quality scores
- Regulatory finding count
- Audit pass rates
- Training completion

### Risk Metrics
- High-risk customer percentage
- Suspicious activity detection rate
- Fraud loss prevention
- Concentration risk levels
- Model performance metrics

### Customer Experience
- Onboarding completion rate
- Time to onboard
- Customer satisfaction scores
- Complaint volumes
- Channel preference analytics