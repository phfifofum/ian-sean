-- Migration to reorganize customers table with proper individual/corporate separation
-- This replaces the existing structure with properly organized fields

-- First backup existing data
CREATE TABLE customers_backup AS SELECT * FROM customers;

-- Drop existing table and recreate with proper structure
DROP TABLE customers CASCADE;

CREATE TABLE customers (
    -- ========================================
    -- 1. CORE SHARED FIELDS (FIRST)
    -- ========================================
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_number VARCHAR(50) UNIQUE NOT NULL,
    customer_type VARCHAR(20) NOT NULL CHECK (customer_type IN ('individual', 'corporate')),

    -- Contact Information (Both Types)
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    phone_secondary VARCHAR(20),

    -- Primary Address (Both Types)
    address_line1 VARCHAR(200) NOT NULL,
    address_line2 VARCHAR(200),
    city VARCHAR(100) NOT NULL,
    postal_code VARCHAR(20) NOT NULL,
    country VARCHAR(3) NOT NULL, -- ISO 3166-1 alpha-3

    -- Mailing Address (Both Types)
    mailing_same_as_primary BOOLEAN DEFAULT TRUE,
    mailing_address_line1 VARCHAR(200),
    mailing_address_line2 VARCHAR(200),
    mailing_city VARCHAR(100),
    mailing_postal_code VARCHAR(20),
    mailing_country VARCHAR(3), -- ISO 3166-1 alpha-3

    -- ========================================
    -- 2. INDIVIDUAL-ONLY FIELDS
    -- ========================================
    -- Personal Information (NULL for corporate)
    first_name VARCHAR(100),
    middle_name VARCHAR(100),
    last_name VARCHAR(100),
    date_of_birth DATE,
    gender VARCHAR(30) CHECK (gender IN ('male', 'female', 'other', 'prefer_not_to_say')),
    nationality VARCHAR(3), -- ISO 3166-1 alpha-3
    place_of_birth VARCHAR(200),

    -- Individual Identity Documents (NULL for corporate)
    identity_document_type VARCHAR(50), -- passport, driving_license, national_id
    identity_document_number VARCHAR(100),
    identity_document_expiry DATE,
    identity_document_issuing_country VARCHAR(3),

    -- Individual Employment (NULL for corporate)
    occupation VARCHAR(200),
    employer_name VARCHAR(200),
    employer_address TEXT,
    employment_status VARCHAR(50) CHECK (employment_status IN ('employed', 'self_employed', 'unemployed', 'retired', 'student', 'other')),

    -- Individual Financial Profile (NULL for corporate)
    annual_income VARCHAR(100), -- Individual income range
    source_of_income TEXT, -- How individual earns money
    personal_net_worth VARCHAR(100), -- Individual's net worth
    source_of_wealth TEXT, -- How individual acquired wealth

    -- Individual Risk Flags (NULL for corporate - ONLY PEOPLE CAN BE PEPs)
    is_pep BOOLEAN DEFAULT FALSE,
    pep_details TEXT,
    pep_position TEXT,
    pep_country VARCHAR(3),
    pep_start_date DATE,
    pep_end_date DATE,
    family_member_of_pep BOOLEAN DEFAULT FALSE,
    close_associate_of_pep BOOLEAN DEFAULT FALSE,

    -- ========================================
    -- 3. CORPORATE-ONLY FIELDS
    -- ========================================
    -- Corporate Identity (NULL for individual)
    company_name VARCHAR(200),
    legal_entity_name VARCHAR(200), -- Full legal name if different
    incorporation_date DATE,
    jurisdiction_of_incorporation VARCHAR(3), -- ISO 3166-1 alpha-3
    company_registration_number VARCHAR(100),
    tax_identification_number VARCHAR(100), -- Corporate TIN
    vat_registration_number VARCHAR(100), -- VAT number

    -- Corporate Structure (NULL for individual)
    entity_type VARCHAR(100), -- Limited, Partnership, Trust, etc.
    nature_of_business TEXT, -- Primary business activities
    business_sector VARCHAR(100), -- Industry classification
    number_of_employees INTEGER, -- Company size
    stock_exchange_listing VARCHAR(100), -- If publicly listed

    -- Corporate Financial Profile (NULL for individual)
    annual_turnover VARCHAR(100), -- Company revenue range
    corporate_net_worth VARCHAR(100), -- Company's net worth
    source_of_funds TEXT, -- Corporate funding sources
    funding_sources TEXT, -- Detailed funding explanation

    -- Corporate Geography (NULL for individual)
    country_of_operations VARCHAR(3), -- Primary operations country
    other_countries_business_transacted TEXT, -- Additional countries
    has_subsidiaries BOOLEAN DEFAULT FALSE, -- Has subsidiary companies
    subsidiary_details TEXT, -- Subsidiary information

    -- Corporate Compliance & Governance (NULL for individual)
    has_kyc_procedures BOOLEAN DEFAULT FALSE, -- Written KYC policies
    has_aml_procedures BOOLEAN DEFAULT FALSE, -- Written AML policies
    compliance_officer_appointed BOOLEAN DEFAULT FALSE,
    board_of_directors_exists BOOLEAN DEFAULT FALSE,
    regulatory_licenses TEXT, -- Professional licenses
    industry_regulations_applicable TEXT, -- Relevant regulations

    -- Corporate Primary Contact (NULL for individual)
    primary_contact_name VARCHAR(200), -- Main contact person
    primary_contact_position VARCHAR(100), -- Their role/title
    primary_contact_email VARCHAR(255), -- Direct contact email
    primary_contact_phone VARCHAR(20), -- Direct contact phone

    -- Corporate Banking (NULL for individual)
    corporate_bank_name VARCHAR(200), -- Primary bank
    corporate_bank_country VARCHAR(3), -- Bank location
    correspondent_banking_relationships TEXT, -- Additional banking

    -- ========================================
    -- 4. SHARED FIELDS - ACCOUNT & TRADING
    -- ========================================
    -- Account Management
    account_status VARCHAR(20) DEFAULT 'pending' CHECK (account_status IN ('pending', 'active', 'inactive', 'suspended', 'closed', 'rejected')),
    account_open_date TIMESTAMP, -- Relationship start date
    account_close_date TIMESTAMP, -- Relationship end date
    relationship_manager VARCHAR(100),

    -- Trading Profile (Both Individual & Corporate)
    trading_experience VARCHAR(50) CHECK (trading_experience IN ('novice', 'intermediate', 'experienced', 'professional')),
    investment_objectives TEXT,
    storage_preferences VARCHAR(100) CHECK (storage_preferences IN ('allocated', 'unallocated', 'home_delivery', 'vault_storage')),
    expected_trading_frequency INTEGER, -- Times per month
    expected_monthly_volume DECIMAL(15,2),
    annual_trading_limit DECIMAL(15,2),
    single_transaction_limit DECIMAL(15,2),

    -- Communication Preferences
    communication_method VARCHAR(50) DEFAULT 'email' CHECK (communication_method IN ('email', 'phone', 'whatsapp', 'post')),
    marketing_consent BOOLEAN DEFAULT FALSE,
    price_alert_consent BOOLEAN DEFAULT TRUE,
    last_contact_date TIMESTAMP,
    preferred_language VARCHAR(10) DEFAULT 'en',

    -- ========================================
    -- 5. SHARED FIELDS - KYC & COMPLIANCE
    -- ========================================
    -- KYC Status (Both Types)
    kyc_status VARCHAR(50) DEFAULT 'pending' CHECK (kyc_status IN ('pending', 'initiated', 'in_progress', 'pending_documents', 'under_review', 'additional_info_required', 'approved', 'rejected', 'expired')),
    identity_verified BOOLEAN DEFAULT FALSE,
    address_verified BOOLEAN DEFAULT FALSE,
    source_verification_status VARCHAR(50) DEFAULT 'pending',

    -- Screening Status (Both Types)
    sanctions_screened BOOLEAN DEFAULT FALSE,
    sanctions_check_date TIMESTAMP,
    watchlist_screened BOOLEAN DEFAULT FALSE,
    watchlist_check_date TIMESTAMP,
    adverse_media_screened BOOLEAN DEFAULT FALSE,
    adverse_media_check_date TIMESTAMP,

    -- Risk Assessment (Both Types)
    compliance_risk_level VARCHAR(20) DEFAULT 'medium' CHECK (compliance_risk_level IN ('low', 'medium', 'high')),
    compliance_status VARCHAR(50) DEFAULT 'pending' CHECK (compliance_status IN ('pending', 'compliant', 'non_compliant', 'under_review')),
    compliance_notes TEXT,
    risk_assessment_notes TEXT,

    -- Enhanced Due Diligence (Both Types)
    edd_required BOOLEAN DEFAULT FALSE,
    edd_completed BOOLEAN DEFAULT FALSE,
    edd_completion_date TIMESTAMP,
    edd_notarized_documents_required BOOLEAN DEFAULT FALSE,
    edd_additional_verification_required BOOLEAN DEFAULT FALSE,
    edd_approval_authority VARCHAR(100),

    -- ========================================
    -- 6. AUDIT & SYSTEM FIELDS
    -- ========================================
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    kyc_last_reviewed TIMESTAMP,
    kyc_next_review_date TIMESTAMP,

    -- User Tracking
    created_by VARCHAR(100),
    updated_by VARCHAR(100),
    last_modified_by UUID,

    -- Soft Delete
    deleted_at TIMESTAMP,
    deleted_by UUID,

    -- Data Source Tracking
    data_source VARCHAR(50) DEFAULT 'manual', -- manual, api, import
    external_reference_id VARCHAR(100) -- Reference to external systems
);

-- Performance Indexes
CREATE INDEX idx_customers_customer_number ON customers(customer_number);
CREATE INDEX idx_customers_customer_type ON customers(customer_type);
CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_account_status ON customers(account_status);
CREATE INDEX idx_customers_kyc_status ON customers(kyc_status);
CREATE INDEX idx_customers_compliance_risk_level ON customers(compliance_risk_level);
CREATE INDEX idx_customers_compliance_status ON customers(compliance_status);
CREATE INDEX idx_customers_is_pep ON customers(is_pep);
CREATE INDEX idx_customers_identity_verified ON customers(identity_verified);
CREATE INDEX idx_customers_address_verified ON customers(address_verified);
CREATE INDEX idx_customers_sanctions_screened ON customers(sanctions_screened);
CREATE INDEX idx_customers_created_at ON customers(created_at);
CREATE INDEX idx_customers_deleted_at ON customers(deleted_at) WHERE deleted_at IS NOT NULL;

-- Composite indexes
CREATE INDEX idx_customers_kyc_compliance ON customers(kyc_status, compliance_status);
CREATE INDEX idx_customers_verification_status ON customers(identity_verified, address_verified);
CREATE INDEX idx_customers_active_customers ON customers(account_status, deleted_at) WHERE deleted_at IS NULL;
CREATE INDEX idx_customers_individual_pep ON customers(customer_type, is_pep) WHERE customer_type = 'individual';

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

-- Validation constraints to ensure proper field usage
CREATE OR REPLACE FUNCTION validate_customer_fields()
RETURNS TRIGGER AS $$
BEGIN
    -- Individual customers must have personal fields
    IF NEW.customer_type = 'individual' THEN
        IF NEW.first_name IS NULL OR NEW.last_name IS NULL THEN
            RAISE EXCEPTION 'Individual customers must have first_name and last_name';
        END IF;
        -- Corporate fields should be NULL for individuals
        IF NEW.company_name IS NOT NULL OR NEW.incorporation_date IS NOT NULL THEN
            RAISE EXCEPTION 'Individual customers cannot have corporate fields';
        END IF;
    END IF;

    -- Corporate customers must have company fields
    IF NEW.customer_type = 'corporate' THEN
        IF NEW.company_name IS NULL THEN
            RAISE EXCEPTION 'Corporate customers must have company_name';
        END IF;
        -- Personal fields should be NULL for corporates
        IF NEW.first_name IS NOT NULL OR NEW.last_name IS NOT NULL OR NEW.is_pep IS NOT NULL THEN
            RAISE EXCEPTION 'Corporate customers cannot have individual personal fields or PEP status';
        END IF;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER validate_customer_fields_trigger
    BEFORE INSERT OR UPDATE ON customers
    FOR EACH ROW EXECUTE FUNCTION validate_customer_fields();

-- Comments
COMMENT ON TABLE customers IS 'Reorganized customer table with proper individual/corporate field separation';
COMMENT ON COLUMN customers.customer_type IS 'Determines which fields are used: individual or corporate';
COMMENT ON COLUMN customers.is_pep IS 'PEP status - ONLY for individual customers (NULL for corporate)';
COMMENT ON COLUMN customers.company_name IS 'Company name - ONLY for corporate customers (NULL for individual)';
COMMENT ON COLUMN customers.first_name IS 'First name - ONLY for individual customers (NULL for corporate)';