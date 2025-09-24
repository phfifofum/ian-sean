-- Create company_contacts table for corporate customer personnel
-- Links to customers table when customer_type = 'corporate'

CREATE TABLE company_contacts (
    -- Core Identification
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,

    -- Contact Type (ONLY 4 OPTIONS)
    contact_type VARCHAR(50) NOT NULL CHECK (contact_type IN (
        'ubo',                    -- Ultimate Beneficial Owner
        'shareholder',            -- Shareholder
        'director',              -- Director
        'operational_contact'     -- Operational Contact
    )),

    -- Role Details
    specific_role_title VARCHAR(100),        -- CEO, Finance Director, Managing Director, etc.
    appointment_date DATE,
    resignation_date DATE,
    is_current BOOLEAN DEFAULT TRUE,

    -- Personal Information
    title VARCHAR(20),                       -- Mr, Mrs, Dr, Prof, etc.
    first_name VARCHAR(100) NOT NULL,
    middle_name VARCHAR(100),
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE,
    nationality VARCHAR(3),                  -- ISO 3166-1 alpha-3
    place_of_birth VARCHAR(200),

    -- Contact Details
    email VARCHAR(255),
    phone VARCHAR(20),
    phone_secondary VARCHAR(20),

    -- Residential Address
    address_line1 VARCHAR(200),
    address_line2 VARCHAR(200),
    city VARCHAR(100),
    postal_code VARCHAR(20),
    country VARCHAR(3),                      -- ISO 3166-1 alpha-3

    -- Identity Documents
    identity_document_type VARCHAR(50),      -- passport, national_id, driving_license
    identity_document_number VARCHAR(100),
    identity_document_expiry DATE,
    identity_document_issuing_country VARCHAR(3),

    -- Ownership Details (For UBO/Shareholders)
    ownership_percentage DECIMAL(8,4),       -- 0.0000 to 100.0000%
    voting_rights_percentage DECIMAL(8,4),   -- May differ from ownership
    share_class VARCHAR(50),                 -- Ordinary, Preference, etc.
    number_of_shares BIGINT,
    share_value_currency VARCHAR(3),         -- ISO 4217 currency code
    share_value_per_share DECIMAL(15,2),

    -- UBO Specific Fields
    ubo_control_method TEXT,                 -- How UBO exercises control
    ubo_ownership_chain TEXT,                -- Ownership structure path
    ubo_control_percentage DECIMAL(8,4),     -- Total control percentage

    -- Individual Risk Assessment (PERSON-SPECIFIC)
    is_pep BOOLEAN DEFAULT FALSE,            -- This person is a PEP
    pep_position TEXT,                       -- Political role held
    pep_country VARCHAR(3),                  -- Country of political exposure
    pep_start_date DATE,                     -- When PEP status started
    pep_end_date DATE,                       -- When PEP status ended
    family_member_of_pep BOOLEAN DEFAULT FALSE,
    close_associate_of_pep BOOLEAN DEFAULT FALSE,

    -- Individual Screening (PERSON-SPECIFIC)
    sanctions_check_status VARCHAR(50) DEFAULT 'pending' CHECK (sanctions_check_status IN ('pending', 'cleared', 'match_found', 'under_review')),
    sanctions_check_date TIMESTAMP,
    sanctions_match_details TEXT,
    watchlist_check_status VARCHAR(50) DEFAULT 'pending' CHECK (watchlist_check_status IN ('pending', 'cleared', 'match_found', 'under_review')),
    watchlist_check_date TIMESTAMP,
    watchlist_match_details TEXT,
    adverse_media_check_status VARCHAR(50) DEFAULT 'pending' CHECK (adverse_media_check_status IN ('pending', 'cleared', 'findings_identified', 'under_review')),
    adverse_media_check_date TIMESTAMP,
    adverse_media_findings TEXT,

    -- Verification Status
    identity_verified BOOLEAN DEFAULT FALSE,
    address_verified BOOLEAN DEFAULT FALSE,
    verification_date TIMESTAMP,
    verification_method VARCHAR(100),        -- document_check, video_call, in_person, etc.
    verification_notes TEXT,

    -- Enhanced Due Diligence
    edd_required BOOLEAN DEFAULT FALSE,
    edd_completed BOOLEAN DEFAULT FALSE,
    edd_completion_date TIMESTAMP,
    edd_notes TEXT,

    -- Status & Control
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'resigned', 'deceased')),
    requires_ongoing_monitoring BOOLEAN DEFAULT FALSE,
    monitoring_frequency VARCHAR(50),        -- monthly, quarterly, annually
    last_review_date TIMESTAMP,
    next_review_date TIMESTAMP,

    -- Compliance Risk
    individual_risk_level VARCHAR(20) DEFAULT 'medium' CHECK (individual_risk_level IN ('low', 'medium', 'high')),
    risk_notes TEXT,

    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100),
    deleted_at TIMESTAMP,
    deleted_by UUID
);

-- Performance Indexes
CREATE INDEX idx_company_contacts_customer_id ON company_contacts(customer_id);
CREATE INDEX idx_company_contacts_contact_type ON company_contacts(contact_type);
CREATE INDEX idx_company_contacts_is_pep ON company_contacts(is_pep);
CREATE INDEX idx_company_contacts_status ON company_contacts(status, deleted_at) WHERE deleted_at IS NULL;
CREATE INDEX idx_company_contacts_verification_status ON company_contacts(identity_verified, address_verified);
CREATE INDEX idx_company_contacts_screening_status ON company_contacts(sanctions_check_status, watchlist_check_status);
CREATE INDEX idx_company_contacts_ownership ON company_contacts(ownership_percentage) WHERE ownership_percentage IS NOT NULL;
CREATE INDEX idx_company_contacts_current ON company_contacts(customer_id, is_current, status) WHERE is_current = TRUE;

-- Composite indexes for common queries
CREATE INDEX idx_company_contacts_ubo_search ON company_contacts(customer_id, contact_type) WHERE contact_type = 'ubo';
CREATE INDEX idx_company_contacts_directors ON company_contacts(customer_id, contact_type) WHERE contact_type = 'director';
CREATE INDEX idx_company_contacts_shareholders ON company_contacts(customer_id, contact_type) WHERE contact_type = 'shareholder';

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_company_contacts_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_company_contacts_timestamp
    BEFORE UPDATE ON company_contacts FOR EACH ROW EXECUTE FUNCTION update_company_contacts_timestamp();

-- Validation trigger for company contacts
CREATE OR REPLACE FUNCTION validate_company_contact()
RETURNS TRIGGER AS $$
BEGIN
    -- Ensure the linked customer is corporate type
    IF NOT EXISTS (
        SELECT 1 FROM customers
        WHERE id = NEW.customer_id
        AND customer_type = 'corporate'
    ) THEN
        RAISE EXCEPTION 'Company contacts can only be linked to corporate customers';
    END IF;

    -- UBO ownership should be >= 25%
    IF NEW.contact_type = 'ubo' AND NEW.ownership_percentage IS NOT NULL AND NEW.ownership_percentage < 25.0000 THEN
        RAISE WARNING 'UBO ownership percentage is less than 25%% threshold';
    END IF;

    -- Shareholders should have ownership details
    IF NEW.contact_type = 'shareholder' AND NEW.ownership_percentage IS NULL THEN
        RAISE WARNING 'Shareholders should have ownership percentage specified';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER validate_company_contact_trigger
    BEFORE INSERT OR UPDATE ON company_contacts
    FOR EACH ROW EXECUTE FUNCTION validate_company_contact();

-- Comments for documentation
COMMENT ON TABLE company_contacts IS 'Personnel associated with corporate customers: UBOs, shareholders, directors, operational contacts';
COMMENT ON COLUMN company_contacts.contact_type IS 'Type of contact: ubo, shareholder, director, operational_contact';
COMMENT ON COLUMN company_contacts.customer_id IS 'Links to customers table - must be corporate customer type';
COMMENT ON COLUMN company_contacts.ownership_percentage IS 'Ownership percentage (0.0000 to 100.0000) - required for UBOs and shareholders';
COMMENT ON COLUMN company_contacts.is_pep IS 'PEP status for this individual person';
COMMENT ON COLUMN company_contacts.ubo_control_method IS 'How the UBO exercises control over the company';
COMMENT ON COLUMN company_contacts.specific_role_title IS 'Specific role like CEO, Finance Director, Managing Director';
COMMENT ON COLUMN company_contacts.requires_ongoing_monitoring IS 'Whether this person requires enhanced ongoing monitoring';