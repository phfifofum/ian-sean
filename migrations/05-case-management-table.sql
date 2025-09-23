-- Case Management Table for Bullion Customer Issues and Investigations
-- Tracks customer service cases, compliance investigations, and dispute resolution

CREATE TABLE cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_number VARCHAR(50) UNIQUE NOT NULL,
    
    -- Case Classification
    case_type VARCHAR(50) NOT NULL CHECK (case_type IN ('customer_service', 'compliance', 'dispute', 'investigation', 'onboarding', 'technical')),
    case_category VARCHAR(100), -- payment_issue, delivery_problem, quality_concern, aml_investigation, etc.
    case_priority VARCHAR(20) NOT NULL DEFAULT 'medium' CHECK (case_priority IN ('critical', 'high', 'medium', 'low')),
    
    -- Case Content
    case_title VARCHAR(200) NOT NULL,
    case_description TEXT NOT NULL,
    customer_reported_issue TEXT,
    
    -- Customer Information
    customer_id UUID NOT NULL REFERENCES customers(id),
    customer_account_number VARCHAR(50),
    customer_contact_method VARCHAR(50), -- phone, email, whatsapp, in_person
    
    -- Related Transactions
    related_sale_id UUID REFERENCES sales(id),
    related_purchase_id UUID REFERENCES purchases(id),
    related_product_id UUID REFERENCES products(id),
    transaction_references TEXT[], -- Array of transaction references
    
    -- Case Status and Workflow
    case_status VARCHAR(50) NOT NULL DEFAULT 'open' CHECK (case_status IN ('open', 'in_progress', 'pending_customer', 'pending_internal', 'escalated', 'resolved', 'closed')),
    resolution_status VARCHAR(50), -- resolved, partially_resolved, unresolved, duplicate
    
    -- Assignment and Ownership
    assigned_to VARCHAR(100),
    assigned_team VARCHAR(50), -- customer_service, compliance, operations, management
    case_owner VARCHAR(100),
    escalated_to VARCHAR(100),
    
    -- Timeline and Deadlines
    reported_date TIMESTAMP DEFAULT NOW(),
    first_response_target TIMESTAMP,
    resolution_target TIMESTAMP,
    escalation_date TIMESTAMP,
    
    -- Financial Impact
    disputed_amount DECIMAL(15,2),
    resolution_cost DECIMAL(15,2),
    refund_amount DECIMAL(15,2),
    credit_issued DECIMAL(15,2),
    financial_impact VARCHAR(50), -- none, minor, moderate, significant
    
    -- Resolution Details
    resolution_summary TEXT,
    resolution_action VARCHAR(100), -- refund, replacement, credit, apology, policy_change
    customer_satisfaction_rating INTEGER CHECK (customer_satisfaction_rating >= 1 AND customer_satisfaction_rating <= 5),
    
    -- Compliance and Risk
    compliance_risk_level VARCHAR(20), -- low, medium, high, critical
    regulatory_reporting_required BOOLEAN DEFAULT FALSE,
    sar_filing_required BOOLEAN DEFAULT FALSE,
    legal_review_required BOOLEAN DEFAULT FALSE,
    
    -- Communication Tracking
    customer_communications_count INTEGER DEFAULT 0,
    internal_communications_count INTEGER DEFAULT 0,
    last_customer_contact TIMESTAMP,
    last_internal_update TIMESTAMP,
    
    -- Product Quality Issues
    product_defect_reported BOOLEAN DEFAULT FALSE,
    quality_issue_type VARCHAR(100), -- weight_discrepancy, purity_issue, damage, counterfeit
    supplier_notification_required BOOLEAN DEFAULT FALSE,
    
    -- Document and Evidence
    supporting_documents TEXT[], -- Array of document references
    photo_evidence TEXT[], -- Array of photo URLs/paths
    expert_assessment_required BOOLEAN DEFAULT FALSE,
    
    -- Follow-up Actions
    follow_up_required BOOLEAN DEFAULT FALSE,
    follow_up_date TIMESTAMP,
    preventive_actions TEXT,
    process_improvements TEXT,
    
    -- System Integration
    crm_case_id VARCHAR(100),
    support_ticket_id VARCHAR(100),
    external_case_reference VARCHAR(100),
    
    -- Audit and Closure
    closed_date TIMESTAMP,
    closed_by VARCHAR(100),
    closure_reason TEXT,
    lessons_learned TEXT,
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_cases_number ON cases(case_number);
CREATE INDEX idx_cases_customer ON cases(customer_id);
CREATE INDEX idx_cases_type ON cases(case_type);
CREATE INDEX idx_cases_status ON cases(case_status);
CREATE INDEX idx_cases_priority ON cases(case_priority);
CREATE INDEX idx_cases_assigned ON cases(assigned_to);
CREATE INDEX idx_cases_team ON cases(assigned_team);
CREATE INDEX idx_cases_reported_date ON cases(reported_date);
CREATE INDEX idx_cases_resolution_target ON cases(resolution_target);

-- Composite indexes for common queries
CREATE INDEX idx_cases_customer_status ON cases(customer_id, case_status);
CREATE INDEX idx_cases_type_priority ON cases(case_type, case_priority);
CREATE INDEX idx_cases_assigned_status ON cases(assigned_to, case_status);
CREATE INDEX idx_cases_team_date ON cases(assigned_team, reported_date);

-- Foreign key constraints
ALTER TABLE cases ADD CONSTRAINT fk_cases_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT;

ALTER TABLE cases ADD CONSTRAINT fk_cases_sale 
    FOREIGN KEY (related_sale_id) REFERENCES sales(id) ON DELETE SET NULL;

ALTER TABLE cases ADD CONSTRAINT fk_cases_purchase 
    FOREIGN KEY (related_purchase_id) REFERENCES purchases(id) ON DELETE SET NULL;

ALTER TABLE cases ADD CONSTRAINT fk_cases_product 
    FOREIGN KEY (related_product_id) REFERENCES products(id) ON DELETE SET NULL;

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_cases_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_cases_timestamp 
    BEFORE UPDATE ON cases FOR EACH ROW EXECUTE FUNCTION update_cases_timestamp();