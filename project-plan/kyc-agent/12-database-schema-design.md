# Database Schema Design

## Overview

The KYC compliance system uses a multi-database architecture optimized for different data types and access patterns. PostgreSQL handles transactional data, Neo4j manages relationships and regulatory knowledge, Elasticsearch provides document storage and search, while Redis handles caching and real-time operations.

## Multi-Database Strategy

### Database Selection Rationale
**PostgreSQL**: ACID compliance for critical customer and transaction data
**Neo4j**: Graph relationships for regulatory knowledge and customer networks
**Elasticsearch**: Document storage with full-text search capabilities
**Redis**: High-performance caching, sessions, and real-time data

### Data Distribution Pattern
- **Master Records**: PostgreSQL (customers, transactions, cases)
- **Relationships**: Neo4j (regulatory rules, customer networks, investigation paths)
- **Documents**: Elasticsearch (verification results, communications, reports)
- **Ephemeral Data**: Redis (sessions, caches, real-time metrics)

## PostgreSQL Schema Design

### Core Customer Management

#### Customers Table
```sql
CREATE TABLE customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_number VARCHAR(50) UNIQUE NOT NULL,
    customer_type VARCHAR(20) NOT NULL CHECK (customer_type IN ('individual', 'corporate')),
    
    -- Personal Information (Individuals)
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    date_of_birth DATE,
    nationality VARCHAR(3), -- ISO 3166-1 alpha-3
    
    -- Corporate Information
    company_name VARCHAR(200),
    incorporation_date DATE,
    jurisdiction_of_incorporation VARCHAR(3),
    company_registration_number VARCHAR(100),
    
    -- Contact Information
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    address_line1 VARCHAR(200) NOT NULL,
    address_line2 VARCHAR(200),
    city VARCHAR(100) NOT NULL,
    postal_code VARCHAR(20) NOT NULL,
    country VARCHAR(3) NOT NULL,
    
    -- KYC Status
    onboarding_status VARCHAR(50) DEFAULT 'initiated',
    verification_status VARCHAR(50) DEFAULT 'pending',
    risk_score INTEGER CHECK (risk_score >= 1 AND risk_score <= 100),
    risk_category VARCHAR(20) DEFAULT 'medium',
    
    -- Verification Integration
    onfido_applicant_id VARCHAR(100),
    sumsub_applicant_id VARCHAR(100),
    primary_verification_service VARCHAR(20),
    
    -- Compliance Flags
    pep_status BOOLEAN DEFAULT FALSE,
    sanctions_checked BOOLEAN DEFAULT FALSE,
    adverse_media_checked BOOLEAN DEFAULT FALSE,
    
    -- Account Management
    account_status VARCHAR(20) DEFAULT 'active',
    relationship_start_date TIMESTAMP DEFAULT NOW(),
    relationship_end_date TIMESTAMP,
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100)
);

-- Indexes for Performance
CREATE INDEX idx_customers_customer_number ON customers(customer_number);
CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_onboarding_status ON customers(onboarding_status);
CREATE INDEX idx_customers_risk_score ON customers(risk_score);
CREATE INDEX idx_customers_onfido_applicant ON customers(onfido_applicant_id);
CREATE INDEX idx_customers_sumsub_applicant ON customers(sumsub_applicant_id);
```

#### Customer Risk Assessments
```sql
CREATE TABLE customer_risk_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id),
    assessment_version INTEGER NOT NULL,
    
    -- Risk Score Components
    total_risk_score INTEGER NOT NULL CHECK (total_risk_score >= 1 AND total_risk_score <= 100),
    geographic_risk_score DECIMAL(5,2),
    customer_type_risk_score DECIMAL(5,2),
    product_risk_score DECIMAL(5,2),
    channel_risk_score DECIMAL(5,2),
    occupation_risk_score DECIMAL(5,2),
    verification_risk_score DECIMAL(5,2),
    
    -- Risk Multipliers Applied
    pep_multiplier DECIMAL(3,2),
    volume_adjustment INTEGER,
    adverse_media_adjustment INTEGER,
    
    -- Assessment Context
    assessment_trigger VARCHAR(100),
    assessment_reason TEXT,
    assessment_date TIMESTAMP DEFAULT NOW(),
    assessed_by VARCHAR(100),
    
    -- Verification Integration
    onfido_check_id VARCHAR(100),
    sumsub_check_id VARCHAR(100),
    verification_results_hash VARCHAR(64),
    
    -- Audit and Approval
    approved_by UUID,
    approval_date TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_risk_assessments_customer ON customer_risk_assessments(customer_id);
CREATE INDEX idx_risk_assessments_score ON customer_risk_assessments(total_risk_score);
CREATE INDEX idx_risk_assessments_date ON customer_risk_assessments(assessment_date);
```

### Transaction Management

#### Transactions Table
```sql
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_reference VARCHAR(100) UNIQUE NOT NULL,
    customer_id UUID NOT NULL REFERENCES customers(id),
    
    -- Transaction Details
    transaction_type VARCHAR(50) NOT NULL, -- buy, sell, storage, delivery, exchange
    transaction_date TIMESTAMP NOT NULL,
    value_date TIMESTAMP,
    
    -- Financial Information
    transaction_amount DECIMAL(15,2) NOT NULL,
    currency VARCHAR(3) NOT NULL,
    exchange_rate DECIMAL(10,6),
    base_currency_amount DECIMAL(15,2),
    
    -- Precious Metals Specific
    metal_type VARCHAR(20), -- gold, silver, platinum, palladium
    metal_quantity DECIMAL(12,4),
    metal_purity VARCHAR(10), -- 999.9, 925, etc.
    product_form VARCHAR(50), -- bar, coin, allocated, unallocated
    
    -- Counterparty Information
    counterparty_id UUID,
    counterparty_name VARCHAR(200),
    counterparty_type VARCHAR(50),
    
    -- Payment Information
    payment_method VARCHAR(50) NOT NULL, -- bank_transfer, cash, check, crypto
    payment_reference VARCHAR(100),
    
    -- Geographic and Delivery
    transaction_location VARCHAR(100),
    delivery_address TEXT,
    storage_location VARCHAR(100),
    
    -- Risk and Compliance
    risk_flags JSONB,
    monitoring_alerts JSONB,
    compliance_checked BOOLEAN DEFAULT FALSE,
    
    -- Processing Status
    transaction_status VARCHAR(50) DEFAULT 'pending',
    settlement_date TIMESTAMP,
    
    -- Source System
    source_platform VARCHAR(50),
    external_reference VARCHAR(100),
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    processed_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_transactions_customer ON transactions(customer_id);
CREATE INDEX idx_transactions_date ON transactions(transaction_date);
CREATE INDEX idx_transactions_amount ON transactions(transaction_amount);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_currency ON transactions(currency);
CREATE INDEX idx_transactions_metal_type ON transactions(metal_type);
CREATE INDEX idx_transactions_payment_method ON transactions(payment_method);
CREATE INDEX idx_transactions_status ON transactions(transaction_status);

-- Composite Indexes for Common Queries
CREATE INDEX idx_transactions_customer_date ON transactions(customer_id, transaction_date);
CREATE INDEX idx_transactions_monitoring ON transactions(customer_id, transaction_date, transaction_amount);
```

### Case Management

#### Cases Table
```sql
CREATE TABLE cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_number VARCHAR(50) UNIQUE NOT NULL,
    
    -- Case Classification
    case_type VARCHAR(50) NOT NULL, -- onboarding, monitoring, investigation, regulatory
    case_category VARCHAR(100),
    case_title VARCHAR(200) NOT NULL,
    case_description TEXT,
    
    -- Priority and Status
    priority_level VARCHAR(20) NOT NULL DEFAULT 'medium', -- critical, high, medium, low
    case_status VARCHAR(50) NOT NULL DEFAULT 'created',
    
    -- Customer and Context
    primary_customer_id UUID REFERENCES customers(id),
    related_customers UUID[],
    related_transactions UUID[],
    
    -- Assignment and Ownership
    assigned_to UUID,
    assigned_team VARCHAR(100),
    case_owner UUID,
    
    -- Timeline and Deadlines
    regulatory_deadline TIMESTAMP,
    internal_deadline TIMESTAMP,
    estimated_completion TIMESTAMP,
    
    -- Investigation Context
    investigation_type VARCHAR(50),
    suspected_activity TEXT,
    initial_alert_id UUID,
    
    -- Related Cases
    parent_case_id UUID REFERENCES cases(id),
    related_case_ids UUID[],
    
    -- Outcomes
    case_outcome VARCHAR(50),
    outcome_reason TEXT,
    sar_required BOOLEAN DEFAULT FALSE,
    sar_submitted_date TIMESTAMP,
    
    -- Audit Trail
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    closed_at TIMESTAMP,
    closed_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_cases_number ON cases(case_number);
CREATE INDEX idx_cases_customer ON cases(primary_customer_id);
CREATE INDEX idx_cases_status ON cases(case_status);
CREATE INDEX idx_cases_priority ON cases(priority_level);
CREATE INDEX idx_cases_assigned ON cases(assigned_to);
CREATE INDEX idx_cases_deadline ON cases(regulatory_deadline);
CREATE INDEX idx_cases_created ON cases(created_at);
```

#### Case Activities Table
```sql
CREATE TABLE case_activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id UUID NOT NULL REFERENCES cases(id),
    
    -- Activity Details
    activity_type VARCHAR(50) NOT NULL, -- created, assigned, evidence_added, status_changed
    activity_description TEXT NOT NULL,
    activity_data JSONB,
    
    -- Actor Information
    actor_type VARCHAR(20) NOT NULL, -- agent, staff, system
    actor_id VARCHAR(100) NOT NULL,
    actor_name VARCHAR(200),
    
    -- State Changes
    previous_state VARCHAR(100),
    new_state VARCHAR(100),
    
    -- Timing
    activity_timestamp TIMESTAMP DEFAULT NOW(),
    
    -- Audit
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_case_activities_case ON case_activities(case_id);
CREATE INDEX idx_case_activities_timestamp ON case_activities(activity_timestamp);
CREATE INDEX idx_case_activities_type ON case_activities(activity_type);
```

### Monitoring and Alerts

#### Monitoring Alerts Table
```sql
CREATE TABLE monitoring_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_reference VARCHAR(100) UNIQUE NOT NULL,
    
    -- Alert Classification
    alert_type VARCHAR(50) NOT NULL,
    alert_severity VARCHAR(20) NOT NULL, -- critical, high, medium, low
    alert_category VARCHAR(100),
    
    -- Related Entities
    customer_id UUID REFERENCES customers(id),
    transaction_id UUID REFERENCES transactions(id),
    related_transactions UUID[],
    
    -- Alert Content
    alert_title VARCHAR(200) NOT NULL,
    alert_description TEXT NOT NULL,
    alert_details JSONB,
    
    -- Threshold Information
    rule_triggered VARCHAR(100) NOT NULL,
    threshold_value DECIMAL(15,2),
    actual_value DECIMAL(15,2),
    threshold_period VARCHAR(50),
    
    -- Processing Status
    alert_status VARCHAR(20) DEFAULT 'open', -- open, investigating, closed, false_positive
    false_positive BOOLEAN DEFAULT FALSE,
    
    -- Assignment
    assigned_to UUID,
    assigned_team VARCHAR(100),
    
    -- Resolution
    resolution_reason TEXT,
    resolution_action VARCHAR(100),
    investigation_case_id UUID REFERENCES cases(id),
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    reviewed_at TIMESTAMP,
    closed_at TIMESTAMP,
    reviewed_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_alerts_customer ON monitoring_alerts(customer_id);
CREATE INDEX idx_alerts_severity ON monitoring_alerts(alert_severity);
CREATE INDEX idx_alerts_status ON monitoring_alerts(alert_status);
CREATE INDEX idx_alerts_created ON monitoring_alerts(created_at);
CREATE INDEX idx_alerts_assigned ON monitoring_alerts(assigned_to);
```

### Communication Management

#### Communications Table
```sql
CREATE TABLE communications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    communication_reference VARCHAR(100) UNIQUE NOT NULL,
    
    -- Communication Context
    customer_id UUID REFERENCES customers(id),
    case_id UUID REFERENCES cases(id),
    related_alert_id UUID REFERENCES monitoring_alerts(id),
    
    -- Message Details
    communication_type VARCHAR(50) NOT NULL, -- email, sms, whatsapp, in_app, phone
    message_direction VARCHAR(10) NOT NULL, -- inbound, outbound
    
    -- Content
    subject VARCHAR(200),
    message_content TEXT NOT NULL,
    template_used VARCHAR(100),
    
    -- Channel Information
    sender_address VARCHAR(255),
    recipient_address VARCHAR(255),
    channel_reference VARCHAR(100), -- provider message ID
    
    -- Status Tracking
    message_status VARCHAR(50) DEFAULT 'draft', -- draft, pending_approval, approved, sent, delivered, read, failed
    delivery_status VARCHAR(50),
    delivery_timestamp TIMESTAMP,
    read_timestamp TIMESTAMP,
    
    -- Approval Workflow
    approval_required BOOLEAN DEFAULT TRUE,
    approved_by UUID,
    approval_timestamp TIMESTAMP,
    approval_notes TEXT,
    
    -- Response Tracking
    response_required BOOLEAN DEFAULT FALSE,
    response_deadline TIMESTAMP,
    response_received BOOLEAN DEFAULT FALSE,
    response_timestamp TIMESTAMP,
    
    -- Metadata
    priority_level VARCHAR(20) DEFAULT 'medium',
    language VARCHAR(10) DEFAULT 'en',
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_communications_customer ON communications(customer_id);
CREATE INDEX idx_communications_case ON communications(case_id);
CREATE INDEX idx_communications_status ON communications(message_status);
CREATE INDEX idx_communications_type ON communications(communication_type);
CREATE INDEX idx_communications_created ON communications(created_at);
CREATE INDEX idx_communications_approval ON communications(approved_by, approval_timestamp);
```

### Verification Integration

#### Verification Sessions Table
```sql
CREATE TABLE verification_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id),
    
    -- Service Information
    verification_service VARCHAR(20) NOT NULL, -- onfido, sumsub
    service_applicant_id VARCHAR(100) NOT NULL,
    service_session_id VARCHAR(100),
    
    -- Session Details
    session_type VARCHAR(50) NOT NULL, -- document, biometric, full
    session_status VARCHAR(50) NOT NULL,
    
    -- Configuration
    verification_level VARCHAR(50), -- standard, enhanced
    required_documents JSONB,
    additional_checks JSONB,
    
    -- Results Summary
    overall_result VARCHAR(50),
    document_verification_result VARCHAR(50),
    biometric_verification_result VARCHAR(50),
    screening_result VARCHAR(50),
    
    -- Service Integration
    webhook_received BOOLEAN DEFAULT FALSE,
    webhook_data JSONB,
    service_callback_url VARCHAR(500),
    
    -- Processing
    results_processed BOOLEAN DEFAULT FALSE,
    risk_score_updated BOOLEAN DEFAULT FALSE,
    
    -- Timeline
    session_started TIMESTAMP DEFAULT NOW(),
    session_completed TIMESTAMP,
    results_received TIMESTAMP,
    
    -- Audit
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_verification_customer ON verification_sessions(customer_id);
CREATE INDEX idx_verification_service ON verification_sessions(verification_service, service_applicant_id);
CREATE INDEX idx_verification_status ON verification_sessions(session_status);
```

#### Verification Results Table
```sql
CREATE TABLE verification_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    verification_session_id UUID NOT NULL REFERENCES verification_sessions(id),
    customer_id UUID NOT NULL REFERENCES customers(id),
    
    -- Result Classification
    result_type VARCHAR(50) NOT NULL, -- document, biometric, screening, identity
    result_category VARCHAR(100),
    
    -- Service Details
    verification_service VARCHAR(20) NOT NULL,
    service_check_id VARCHAR(100),
    service_report_id VARCHAR(100),
    
    -- Result Data
    result_status VARCHAR(50) NOT NULL, -- passed, failed, warning, error
    result_confidence DECIMAL(5,2), -- 0.00 to 100.00
    result_details JSONB NOT NULL,
    
    -- Risk Indicators
    risk_flags JSONB,
    warning_flags JSONB,
    
    -- Document Specific
    document_type VARCHAR(50),
    document_country VARCHAR(3),
    document_quality VARCHAR(50),
    
    -- Screening Specific
    pep_matches JSONB,
    sanctions_matches JSONB,
    adverse_media_matches JSONB,
    
    -- Processing
    processed_for_risk_scoring BOOLEAN DEFAULT FALSE,
    contributed_to_decision BOOLEAN DEFAULT FALSE,
    
    -- Audit
    created_at TIMESTAMP DEFAULT NOW(),
    result_timestamp TIMESTAMP NOT NULL
);

CREATE INDEX idx_verification_results_session ON verification_results(verification_session_id);
CREATE INDEX idx_verification_results_customer ON verification_results(customer_id);
CREATE INDEX idx_verification_results_type ON verification_results(result_type);
CREATE INDEX idx_verification_results_status ON verification_results(result_status);
```

## Data Relationships and Integrity

### Foreign Key Constraints
```sql
-- Ensure referential integrity across core tables
ALTER TABLE customer_risk_assessments ADD CONSTRAINT fk_risk_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE;

ALTER TABLE transactions ADD CONSTRAINT fk_transaction_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT;

ALTER TABLE cases ADD CONSTRAINT fk_case_customer 
    FOREIGN KEY (primary_customer_id) REFERENCES customers(id) ON DELETE RESTRICT;

ALTER TABLE monitoring_alerts ADD CONSTRAINT fk_alert_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT;

ALTER TABLE communications ADD CONSTRAINT fk_communication_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT;
```

### Audit Triggers
```sql
-- Automated audit trail for critical tables
CREATE OR REPLACE FUNCTION update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply to all tables with updated_at column
CREATE TRIGGER update_customers_timestamp 
    BEFORE UPDATE ON customers FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_transactions_timestamp 
    BEFORE UPDATE ON transactions FOR EACH ROW EXECUTE FUNCTION update_timestamp();

CREATE TRIGGER update_cases_timestamp 
    BEFORE UPDATE ON cases FOR EACH ROW EXECUTE FUNCTION update_timestamp();
```

## Performance Optimization

### Partitioning Strategy
```sql
-- Partition large tables by date for performance
CREATE TABLE transactions_partitioned (
    LIKE transactions INCLUDING ALL
) PARTITION BY RANGE (transaction_date);

-- Create monthly partitions
CREATE TABLE transactions_202501 PARTITION OF transactions_partitioned
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

-- Automated partition management
CREATE OR REPLACE FUNCTION create_monthly_partitions()
RETURNS void AS $$
DECLARE
    start_date date;
    end_date date;
    table_name text;
BEGIN
    start_date := date_trunc('month', CURRENT_DATE + interval '1 month');
    end_date := start_date + interval '1 month';
    table_name := 'transactions_' || to_char(start_date, 'YYYYMM');
    
    EXECUTE format('CREATE TABLE %I PARTITION OF transactions_partitioned 
                    FOR VALUES FROM (%L) TO (%L)',
                   table_name, start_date, end_date);
END;
$$ LANGUAGE plpgsql;
```

### Query Optimization
```sql
-- Materialized views for common aggregations
CREATE MATERIALIZED VIEW customer_transaction_summary AS
SELECT 
    customer_id,
    COUNT(*) as transaction_count,
    SUM(transaction_amount) as total_amount,
    MAX(transaction_date) as last_transaction_date,
    MIN(transaction_date) as first_transaction_date
FROM transactions 
GROUP BY customer_id;

CREATE INDEX idx_customer_summary_customer ON customer_transaction_summary(customer_id);

-- Refresh strategy
CREATE OR REPLACE FUNCTION refresh_customer_summary()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY customer_transaction_summary;
END;
$$ LANGUAGE plpgsql;
```

## Data Security and Compliance

### Encryption at Rest
```sql
-- Sensitive data encryption using PostgreSQL's built-in functions
ALTER TABLE customers ADD COLUMN encrypted_ssn BYTEA;
ALTER TABLE customers ADD COLUMN encrypted_phone BYTEA;

-- Encryption functions (use proper key management in production)
CREATE OR REPLACE FUNCTION encrypt_sensitive_data(data TEXT, key TEXT)
RETURNS BYTEA AS $$
BEGIN
    RETURN pgp_sym_encrypt(data, key);
END;
$$ LANGUAGE plpgsql;
```

### Row Level Security
```sql
-- Enable RLS for sensitive tables
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;

-- Policy for staff access based on role
CREATE POLICY customer_access_policy ON customers
    FOR ALL TO kyc_staff
    USING (true); -- Define appropriate access rules

-- Policy for agent access (read-only for analysis agents)
CREATE POLICY customer_readonly_policy ON customers  
    FOR SELECT TO analysis_agents
    USING (true);
```

### Audit Logging
```sql
-- Comprehensive audit trail table
CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name VARCHAR(100) NOT NULL,
    record_id UUID NOT NULL,
    operation VARCHAR(10) NOT NULL, -- INSERT, UPDATE, DELETE
    old_values JSONB,
    new_values JSONB,
    user_name VARCHAR(100) NOT NULL,
    timestamp TIMESTAMP DEFAULT NOW(),
    ip_address INET,
    user_agent TEXT
);

-- Audit trigger function
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log(table_name, record_id, operation, new_values, user_name)
        VALUES (TG_TABLE_NAME, NEW.id, TG_OP, to_jsonb(NEW), current_user);
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_log(table_name, record_id, operation, old_values, new_values, user_name)
        VALUES (TG_TABLE_NAME, NEW.id, TG_OP, to_jsonb(OLD), to_jsonb(NEW), current_user);
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO audit_log(table_name, record_id, operation, old_values, user_name)
        VALUES (TG_TABLE_NAME, OLD.id, TG_OP, to_jsonb(OLD), current_user);
        RETURN OLD;
    END IF;
END;
$$ LANGUAGE plpgsql;
```

## Integration Points

### Agent System Integration
```sql
-- Views optimized for agent queries
CREATE VIEW agent_customer_context AS
SELECT 
    c.id,
    c.customer_number,
    c.risk_score,
    c.onboarding_status,
    c.verification_status,
    c.pep_status,
    vs.overall_result as verification_result,
    COUNT(t.id) as transaction_count,
    MAX(t.transaction_date) as last_transaction
FROM customers c
LEFT JOIN verification_sessions vs ON c.id = vs.customer_id
LEFT JOIN transactions t ON c.id = t.customer_id
GROUP BY c.id, vs.overall_result;

-- API-friendly functions
CREATE OR REPLACE FUNCTION get_customer_risk_profile(customer_uuid UUID)
RETURNS TABLE(
    customer_id UUID,
    current_risk_score INTEGER,
    risk_category VARCHAR,
    verification_status VARCHAR,
    recent_alerts INTEGER
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.id,
        c.risk_score,
        c.risk_category,
        c.verification_status,
        (SELECT COUNT(*)::INTEGER FROM monitoring_alerts ma 
         WHERE ma.customer_id = c.id AND ma.created_at > NOW() - INTERVAL '30 days')
    FROM customers c
    WHERE c.id = customer_uuid;
END;
$$ LANGUAGE plpgsql;
```

This comprehensive database schema provides the foundation for the entire KYC compliance system with proper performance optimization, security controls, and agent integration support.