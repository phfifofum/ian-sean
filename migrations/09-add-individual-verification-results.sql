-- Migration to add individual verification results field for corporate customers
-- This field stores the detailed individual KYC results for directors, shareholders, and UBOs

-- Add JSONB field to store individual verification results
ALTER TABLE customers ADD COLUMN IF NOT EXISTS individual_verification_results JSONB;

-- Add index for JSON queries (for performance when querying individual results)
CREATE INDEX IF NOT EXISTS idx_customers_individual_verification_results ON customers USING GIN (individual_verification_results);

-- Add comment for documentation
COMMENT ON COLUMN customers.individual_verification_results IS 'JSON object containing individual KYC verification results for directors, shareholders, and UBOs within corporate structures';

-- Example structure of the JSONB data:
-- {
--   "directors": [
--     {
--       "name": "Ian",
--       "role": "director",
--       "position": "CEO",
--       "nationality": "UK",
--       "identity_verified": true,
--       "pep_status": false,
--       "sanctions_match": false,
--       "kyc_status": "approved",
--       "edd_required": false,
--       "risk_level": "LOW"
--     }
--   ],
--   "shareholders": [
--     {
--       "name": "Juliana",
--       "role": "shareholder",
--       "nationality": "UAE",
--       "ownership_percentage": 50.0,
--       "identity_verified": true,
--       "kyc_status": "approved",
--       "edd_required": false
--     }
--   ],
--   "primary_contact": []
-- }