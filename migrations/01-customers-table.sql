-- Clear all existing data
DELETE FROM customers;

-- Comprehensive Customers Table for Bullion Trading Platform
-- Matches EXACTLY the CustomerData BaseModel schema

CREATE TABLE customers (
    -- Core Identifiers - EXACT MATCH to schema
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_number VARCHAR(50) UNIQUE NOT NULL,
    customer_type VARCHAR(20) NOT NULL CHECK (customer_type IN ('individual', 'corporate')),
    
    -- Personal Information (Individuals) - EXACT MATCH to schema
    first_name VARCHAR(100),
    middle_name VARCHAR(100),
    last_name VARCHAR(100),
    date_of_birth DATE,
    gender VARCHAR(30) CHECK (gender IN ('male', 'female', 'other', 'prefer_not_to_say')),
    nationality VARCHAR(3), -- ISO 3166-1 alpha-3
    place_of_birth VARCHAR(200),
    
    -- Corporate Information - EXACT MATCH to schema
    company_name VARCHAR(200),
    incorporation_date DATE,
    jurisdiction_of_incorporation VARCHAR(3), -- ISO 3166-1 alpha-3
    company_registration_number VARCHAR(100),
    
    -- Contact Information - EXACT MATCH to schema
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    phone_secondary VARCHAR(20),
    address_line1 VARCHAR(200) NOT NULL,
    address_line2 VARCHAR(200),
    city VARCHAR(100) NOT NULL,
    postal_code VARCHAR(20) NOT NULL,
    country VARCHAR(3) NOT NULL, -- ISO 3166-1 alpha-3
    
    -- Mailing Address (if different) - EXACT MATCH to schema
    mailing_same_as_primary BOOLEAN DEFAULT TRUE,
    mailing_address_line1 VARCHAR(200),
    mailing_address_line2 VARCHAR(200),
    mailing_city VARCHAR(100),
    mailing_postal_code VARCHAR(20),
    mailing_country VARCHAR(3), -- ISO 3166-1 alpha-3
    
    -- Employment & Financial Information - EXACT MATCH to schema
    occupation VARCHAR(200),
    employer_name VARCHAR(200),
    employer_address TEXT,
    employment_status VARCHAR(50) CHECK (employment_status IN ('employed', 'self_employed', 'unemployed', 'retired', 'student', 'other')),
    annual_income VARCHAR(100), -- Store as text range (e.g., "£50,000 - £100,000")
    source_of_wealth TEXT,
    source_of_funds TEXT,
    
    -- Trading Profile - EXACT MATCH to schema
    trading_experience VARCHAR(50) CHECK (trading_experience IN ('novice', 'intermediate', 'experienced', 'professional')),
    investment_objectives TEXT,
    storage_preferences VARCHAR(100) CHECK (storage_preferences IN ('allocated', 'unallocated', 'home_delivery', 'vault_storage')),
    expected_trading_frequency INTEGER, -- Times per month
    expected_monthly_volume DECIMAL(15,2),
    annual_trading_limit DECIMAL(15,2),
    single_transaction_limit DECIMAL(15,2),
    
    -- Communication Preferences & History - EXACT MATCH to schema
    communication_method VARCHAR(50) DEFAULT 'email' CHECK (communication_method IN ('email', 'phone', 'whatsapp', 'post')),
    marketing_consent BOOLEAN DEFAULT FALSE,
    price_alert_consent BOOLEAN DEFAULT TRUE,
    last_contact_date TIMESTAMP,
    
    -- Account Management - EXACT MATCH to schema
    account_status VARCHAR(20) DEFAULT 'pending' CHECK (account_status IN ('pending', 'active', 'inactive', 'suspended', 'closed', 'rejected')),
    account_open_date TIMESTAMP, -- Relationship start date
    account_close_date TIMESTAMP, -- Relationship end date
    
    -- Standard KYC Process Status - EXACT MATCH to schema
    kyc_status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (kyc_status IN ('pending', 'initiated', 'in_progress', 'pending_documents', 'under_review', 'additional_info_required', 'approved', 'rejected', 'expired')),
    identity_verified BOOLEAN DEFAULT FALSE,
    address_verified BOOLEAN DEFAULT FALSE,
    source_verification_status VARCHAR(50) DEFAULT 'pending',
    is_pep BOOLEAN DEFAULT FALSE,
    sanctions_screened BOOLEAN DEFAULT FALSE,
    watchlist_screened BOOLEAN DEFAULT FALSE,
    adverse_media_screened BOOLEAN DEFAULT FALSE,
    
    -- Enhanced Due Diligence (EDD) Fields - EXACT MATCH to schema
    edd_completed BOOLEAN DEFAULT FALSE,
    edd_notarized_documents_required BOOLEAN DEFAULT FALSE,
    edd_labor_contract_required BOOLEAN DEFAULT FALSE,
    edd_wage_slips_required BOOLEAN DEFAULT FALSE,
    edd_quarterly_funds_proof_required BOOLEAN DEFAULT FALSE,
    edd_ubo_interviews_completed BOOLEAN DEFAULT FALSE,
    edd_character_references_obtained BOOLEAN DEFAULT FALSE,
    edd_professional_references_obtained BOOLEAN DEFAULT FALSE,
    
    -- Compliance & Regulatory - EXACT MATCH to schema
    compliance_risk_level VARCHAR(20) DEFAULT 'medium' CHECK (compliance_risk_level IN ('low', 'medium', 'high')),
    compliance_status VARCHAR(50) DEFAULT 'pending' CHECK (compliance_status IN ('pending', 'compliant', 'non_compliant', 'under_review')),
    compliance_notes TEXT,
    
    -- Audit Fields - EXACT MATCH to schema
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100),
    last_modified_by UUID,
    
    -- Soft Delete - EXACT MATCH to schema
    deleted_at TIMESTAMP,
    deleted_by UUID
);

-- Performance Indexes for CustomerData schema fields
CREATE INDEX idx_customers_customer_number ON customers(customer_number);
CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_account_status ON customers(account_status);
CREATE INDEX idx_customers_trading_experience ON customers(trading_experience);
CREATE INDEX idx_customers_kyc_status ON customers(kyc_status);
CREATE INDEX idx_customers_compliance_risk_level ON customers(compliance_risk_level);
CREATE INDEX idx_customers_compliance_status ON customers(compliance_status);
CREATE INDEX idx_customers_is_pep ON customers(is_pep);
CREATE INDEX idx_customers_identity_verified ON customers(identity_verified);
CREATE INDEX idx_customers_address_verified ON customers(address_verified);
CREATE INDEX idx_customers_sanctions_screened ON customers(sanctions_screened);
CREATE INDEX idx_customers_created_at ON customers(created_at);
CREATE INDEX idx_customers_deleted_at ON customers(deleted_at) WHERE deleted_at IS NOT NULL;

-- Composite indexes for common CustomerData queries
CREATE INDEX idx_customers_kyc_compliance ON customers(kyc_status, compliance_status);
CREATE INDEX idx_customers_verification_status ON customers(identity_verified, address_verified);
CREATE INDEX idx_customers_active_customers ON customers(account_status, deleted_at) WHERE deleted_at IS NULL;

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_customers_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_customers_timestamp 
    BEFORE UPDATE ON customers FOR EACH ROW EXECUTE FUNCTION update_customers_timestamp();

-- Comments for CustomerData schema documentation
COMMENT ON TABLE customers IS 'Customer table matching exactly the CustomerData BaseModel schema for bullion trading platform';
COMMENT ON COLUMN customers.customer_number IS 'Unique customer identifier (UNIX timestamp based)';
COMMENT ON COLUMN customers.customer_type IS 'Customer type: individual or corporate';
COMMENT ON COLUMN customers.expected_trading_frequency IS 'Expected trading frequency as integer (times per month)';
COMMENT ON COLUMN customers.annual_income IS 'Annual income stored as text range (e.g., "£50,000 - £100,000")';
COMMENT ON COLUMN customers.compliance_risk_level IS 'Compliance risk assessment: low, medium, high';
COMMENT ON COLUMN customers.communication_method IS 'Preferred communication method: email, phone, whatsapp, post';
COMMENT ON COLUMN customers.account_open_date IS 'Relationship start date';
COMMENT ON COLUMN customers.account_close_date IS 'Relationship end date';