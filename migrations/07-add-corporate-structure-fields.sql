-- Migration to add corporate structure fields to customers table
-- These fields capture information extracted from corporate PDFs and entered in the UI

-- Add corporate business information
ALTER TABLE customers ADD COLUMN IF NOT EXISTS nature_of_business TEXT;

-- Add primary contact information (corporate contact person)
ALTER TABLE customers ADD COLUMN IF NOT EXISTS primary_contact_name VARCHAR(200);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS primary_contact_position VARCHAR(100);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS primary_contact_nationality VARCHAR(3);

-- Add corporate structure information
ALTER TABLE customers ADD COLUMN IF NOT EXISTS directors_list TEXT;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS shareholders_list TEXT;

-- Add corporate compliance information
ALTER TABLE customers ADD COLUMN IF NOT EXISTS has_kyc_procedures BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS has_aml_procedures BOOLEAN DEFAULT FALSE;

-- Add additional corporate governance fields
ALTER TABLE customers ADD COLUMN IF NOT EXISTS entity_type VARCHAR(100);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS other_countries_business_transacted TEXT;

-- Add indexes for performance on frequently queried corporate fields
CREATE INDEX IF NOT EXISTS idx_customers_nature_of_business ON customers(nature_of_business);
CREATE INDEX IF NOT EXISTS idx_customers_primary_contact_name ON customers(primary_contact_name);
CREATE INDEX IF NOT EXISTS idx_customers_entity_type ON customers(entity_type);
CREATE INDEX IF NOT EXISTS idx_customers_has_kyc_procedures ON customers(has_kyc_procedures);
CREATE INDEX IF NOT EXISTS idx_customers_has_aml_procedures ON customers(has_aml_procedures);

-- Add comments for documentation
COMMENT ON COLUMN customers.nature_of_business IS 'Primary business activities of the company';
COMMENT ON COLUMN customers.primary_contact_name IS 'Name of the primary contact person for corporate customers';
COMMENT ON COLUMN customers.primary_contact_position IS 'Position/title of the primary contact person (CEO, Director, etc.)';
COMMENT ON COLUMN customers.primary_contact_nationality IS 'Nationality of the primary contact person';
COMMENT ON COLUMN customers.directors_list IS 'List of company directors (Name, Position, Nationality)';
COMMENT ON COLUMN customers.shareholders_list IS 'List of shareholders (Name, Ownership %, Nationality)';
COMMENT ON COLUMN customers.has_kyc_procedures IS 'Whether company has written KYC procedures';
COMMENT ON COLUMN customers.has_aml_procedures IS 'Whether company has written AML procedures';
COMMENT ON COLUMN customers.entity_type IS 'Type of corporate entity (Limited Company, Partnership, etc.)';
COMMENT ON COLUMN customers.other_countries_business_transacted IS 'Other countries where business is conducted';