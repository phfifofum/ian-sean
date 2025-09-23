-- Migration to add enhanced EDD (Enhanced Due Diligence) fields for corporate and individual customers
-- These fields track the new 4-level corporate due diligence structure

-- Individual Customer Enhanced EDD Fields
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_labor_contract_required BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_wage_slips_required BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_character_references_obtained BOOLEAN DEFAULT FALSE;

-- Corporate Customer Enhanced EDD Fields - Company Level
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_company_business_verification_completed BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_company_regulatory_approvals_obtained BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_board_resolution_obtained BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_audited_financials_required BOOLEAN DEFAULT FALSE;

-- Corporate Customer Enhanced EDD Fields - Director Level (individuals within corporate structure)
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_directors_background_screening_completed BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_directors_pep_screening_completed BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_directors_sanctions_screening_completed BOOLEAN DEFAULT FALSE;

-- Corporate Customer Enhanced EDD Fields - Shareholder Level (individuals within corporate structure)
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_shareholders_source_of_wealth_verified BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_shareholders_ongoing_monitoring_enabled BOOLEAN DEFAULT FALSE;

-- Corporate Customer Enhanced EDD Fields - UBO Level (ultimate beneficial owners - individuals)
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_ubo_interviews_completed BOOLEAN DEFAULT FALSE;
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_ubo_enhanced_monitoring_enabled BOOLEAN DEFAULT FALSE;

-- Common Enhanced EDD Fields
ALTER TABLE customers ADD COLUMN IF NOT EXISTS edd_enhanced_source_verification_completed BOOLEAN DEFAULT FALSE;

-- Add indexes for performance on EDD fields that will be queried frequently
CREATE INDEX IF NOT EXISTS idx_customers_edd_labor_contract ON customers(edd_labor_contract_required);
CREATE INDEX IF NOT EXISTS idx_customers_edd_ubo_interviews ON customers(edd_ubo_interviews_completed);
CREATE INDEX IF NOT EXISTS idx_customers_edd_directors_screening ON customers(edd_directors_background_screening_completed);
CREATE INDEX IF NOT EXISTS idx_customers_edd_company_verification ON customers(edd_company_business_verification_completed);

-- Add comments for documentation
COMMENT ON COLUMN customers.edd_labor_contract_required IS 'Individual EDD: Employment contract verification required';
COMMENT ON COLUMN customers.edd_wage_slips_required IS 'Individual EDD: Wage slip verification required';
COMMENT ON COLUMN customers.edd_character_references_obtained IS 'Individual EDD: Character references obtained for high-risk individuals';

COMMENT ON COLUMN customers.edd_company_business_verification_completed IS 'Corporate EDD Company Level: Business operations verified';
COMMENT ON COLUMN customers.edd_company_regulatory_approvals_obtained IS 'Corporate EDD Company Level: Regulatory approvals/licenses obtained';
COMMENT ON COLUMN customers.edd_board_resolution_obtained IS 'Corporate EDD Company Level: Board resolution authorizing precious metals trading';
COMMENT ON COLUMN customers.edd_audited_financials_required IS 'Corporate EDD Company Level: Audited financial statements required for high-risk companies';

COMMENT ON COLUMN customers.edd_directors_background_screening_completed IS 'Corporate EDD Director Level: Enhanced background screening of all directors';
COMMENT ON COLUMN customers.edd_directors_pep_screening_completed IS 'Corporate EDD Director Level: PEP screening completed for all directors';
COMMENT ON COLUMN customers.edd_directors_sanctions_screening_completed IS 'Corporate EDD Director Level: Sanctions screening completed for all directors';

COMMENT ON COLUMN customers.edd_shareholders_source_of_wealth_verified IS 'Corporate EDD Shareholder Level: Source of wealth verified for major shareholders';
COMMENT ON COLUMN customers.edd_shareholders_ongoing_monitoring_enabled IS 'Corporate EDD Shareholder Level: Ongoing monitoring enabled for major shareholders';

COMMENT ON COLUMN customers.edd_ubo_interviews_completed IS 'Corporate EDD UBO Level: Identity verification interviews completed for ultimate beneficial owners';
COMMENT ON COLUMN customers.edd_ubo_enhanced_monitoring_enabled IS 'Corporate EDD UBO Level: Enhanced ongoing monitoring enabled for UBOs';

COMMENT ON COLUMN customers.edd_enhanced_source_verification_completed IS 'Common EDD: Enhanced source of funds/wealth verification completed';