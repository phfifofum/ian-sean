# KYC Compliance Agent System

## Project Overview

An intelligent multi-agent compliance system for bullion trading that combines supervisor orchestration for critical decisions with swarm collaboration for specialized tasks. The system leverages third-party verification services (Onfido/Sumsub) with manual fallbacks, automated regulatory updates, and event-driven compliance monitoring.

## Architecture Philosophy

### Agent-Driven vs Traditional Software Boundaries

**Traditional Engineering** (Outside Agent System):
- Database operations, API gateways, authentication
- File upload/download, email/SMS services
- Third-party API connectors, cron jobs
- System monitoring, data validation

**Agent Tool Nodes** (LLM-Accessible Functions):
- Database queries, document analysis, risk calculations
- Compliance checks, report generation, communication drafting
- Case status updates, alert creation, graph queries

**Pure Agent Reasoning** (No Tool Nodes):
- Triage and routing decisions
- Risk assessment interpretation
- Policy interpretation, investigation strategy
- Communication tone, escalation decisions

### Multi-Business Flexibility

Single KYC Agent system serving multiple business contexts through:
- **Configuration-Driven Compliance**: JSON/YAML policy rules per business type
- **Context Injection**: Business type and jurisdiction passed with requests
- **Dynamic Policy Loading**: Agent loads relevant rules based on context
- **Unified State Management**: Common state schema across business types

## System Components

### Core Services
- [Customer Onboarding](./services/customer-onboarding.md) - Complete onboarding workflow management
- [Identity Verification](./services/identity-verification.md) - Document and biometric verification
- [Risk Scoring](./services/risk-scoring.md) - Dynamic risk assessment engine
- [Sanctions Screening](./services/sanctions-screening.md) - Real-time sanctions and PEP checks
- [Transaction Monitoring](./services/transaction-monitoring.md) - Automated transaction surveillance
- [Case Management](./services/case-management.md) - Investigation case lifecycle
- [Communication](./services/communication.md) - Multi-channel customer communication
- [Reporting](./services/reporting.md) - Regulatory and management reporting

### Agent Architecture
- [Supervisor Agent](./agents/supervisor-agent.md) - Central triage and routing
- [Onboarding Swarm](./agents/onboarding-swarm.md) - Customer verification specialists
- [Monitoring Swarm](./agents/monitoring-swarm.md) - Transaction pattern detection
- [Investigation Swarm](./agents/investigation-swarm.md) - Evidence analysis and SAR filing
- [Communication Swarm](./agents/communication-swarm.md) - Customer and staff notifications

### Data Architecture
- [Customer Schema](./database/customer-schema.md) - Customer master data structure
- [Transaction Schema](./database/transaction-schema.md) - Financial transaction records
- [Case Schema](./database/case-schema.md) - Investigation case management
- [Neo4j Graph Schema](./database/neo4j-graph-schema.md) - Relationship and regulatory graphs
- [Elasticsearch Schema](./database/elasticsearch-schema.md) - Document storage and search

### User Interfaces
- [Customer Portal](./ui/customer-portal.md) - Self-service onboarding interface
- [Case Dashboard](./ui/case-dashboard.md) - Staff case management interface
- [Document Review](./ui/document-review.md) - Document verification interface
- [Alert Monitoring](./ui/alert-monitoring.md) - Real-time alert management
- [HITL Approval](./ui/hitl-approval.md) - Human-in-the-loop approval interface

### Third-Party Integrations
- [Onfido Integration](./integrations/onfido.md) - Identity verification service
- [Sumsub Integration](./integrations/sumsub.md) - Alternative verification service
- [WhatsApp Business](./integrations/whatsapp.md) - WhatsApp communication channel
- [Email Service](./integrations/email.md) - Email communication integration
- [Regulatory Feeds](./integrations/regulatory-feeds.md) - Automated regulatory updates

### Compliance Framework
- [Precious Metals Compliance](./compliance/precious-metals.md) - LBMA/LPPM requirements
- [AML/CTF Compliance](./compliance/aml-ctf.md) - Anti-money laundering framework
- [GDPR Compliance](./compliance/gdpr.md) - Data protection requirements
- [Audit Trail](./compliance/audit-trail.md) - Complete audit logging system

### Workflow Management
- [Workflow Definitions](./workflows/workflow-definitions.md) - Core business processes
- [HITL Workflows](./workflows/hitl-workflows.md) - Human approval processes
- [Escalation Workflows](./workflows/escalation-workflows.md) - Issue escalation procedures

### Development Phases
- [Phase 1: Local MVP](./phases/phase1-local-mvp.md) - Basic functioning system (Weeks 1-4)
- [Phase 2: Full Local](./phases/phase2-full-local.md) - Complete feature set (Weeks 5-12)
- [Phase 3: Production](./phases/phase3-production.md) - Scalable production system (Weeks 13-20)

## Critical Constraints

### Factual Data Handling
**Agents must NEVER**:
- Make up customer data points or financial information
- Assume missing compliance information
- Extrapolate regulatory requirements without source documentation
- Generate fictional transaction patterns or risk scores

**Agents must ONLY**:
- Work with explicitly provided data
- Reference documented regulatory requirements
- Use verified third-party service responses
- Indicate when information is missing or unavailable

### Human-in-the-Loop Requirements
**ALL of the following require human approval**:
- Database writes affecting customer records
- Customer communications (email, SMS, WhatsApp, calls)
- Final compliance decisions (approvals, rejections, escalations)
- SAR filings and regulatory submissions
- Policy exceptions and overrides
- Physical world verifications and audits

## Technology Stack

### Development Environment
- **Framework**: LangGraph for agent orchestration
- **Language**: Python 3.11+ with FastAPI
- **Databases**: PostgreSQL, Neo4j, Elasticsearch, Redis
- **Frontend**: React with TypeScript
- **Testing**: pytest with asyncio support

### Production Infrastructure
- **Cloud**: AWS/Azure with high availability
- **Security**: Enterprise-grade access controls
- **Monitoring**: Comprehensive observability
- **Compliance**: Complete audit trails

## Getting Started

1. Review the [Phase 1 Local MVP](./phases/phase1-local-mvp.md) for initial setup
2. Examine service specifications in the `/services` directory
3. Study agent architecture in the `/agents` directory
4. Understand database design in the `/database` directory
5. Plan UI implementation using `/ui` specifications

## Success Metrics

### Operational Metrics
- Straight-through processing rate >80%
- False positive reduction >50%
- Average case resolution time <72 hours
- System availability >99.9%

### Compliance Metrics
- Screening coverage 100%
- SAR quality scores >95%
- Regulatory findings = 0
- Audit pass rates 100%

### Customer Experience
- Onboarding completion rate >90%
- Time to onboard <24 hours
- Customer satisfaction >4.5/5
- Complaint volumes <1%