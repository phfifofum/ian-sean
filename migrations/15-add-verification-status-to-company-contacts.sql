-- Migration 15: Add verification_status column to company_contacts table
-- This adds a general verification status field to track overall verification state

BEGIN;

-- Add verification_status column with constraint
ALTER TABLE company_contacts
ADD COLUMN verification_status VARCHAR(50) DEFAULT 'pending' NOT NULL;

-- Add check constraint for valid verification status values
ALTER TABLE company_contacts
ADD CONSTRAINT company_contacts_verification_status_check
CHECK (verification_status IN ('pending', 'approved', 'rejected', 'requires_review', 'requires_edd'));

-- Create index for verification status queries
CREATE INDEX idx_company_contacts_verification_status
ON company_contacts (verification_status);

-- Create composite index for customer verification status queries
CREATE INDEX idx_company_contacts_customer_verification
ON company_contacts (customer_id, verification_status);

-- Update existing records to have appropriate verification status
-- Set to 'approved' if identity and address are verified
UPDATE company_contacts
SET verification_status = 'approved'
WHERE identity_verified = true AND address_verified = true;

-- Set to 'requires_edd' if EDD is required
UPDATE company_contacts
SET verification_status = 'requires_edd'
WHERE edd_required = true;

-- Set to 'requires_review' if high risk but not EDD required
UPDATE company_contacts
SET verification_status = 'requires_review'
WHERE individual_risk_level = 'high' AND edd_required = false;

COMMIT;