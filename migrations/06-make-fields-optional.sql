-- Migration to make customer fields optional for demo purposes
-- This removes or modifies CHECK constraints that prevent empty/null values

-- Remove CHECK constraints for optional fields
ALTER TABLE customers DROP CONSTRAINT IF EXISTS customers_employment_status_check;
ALTER TABLE customers DROP CONSTRAINT IF EXISTS customers_trading_experience_check;
ALTER TABLE customers DROP CONSTRAINT IF EXISTS customers_storage_preferences_check;
ALTER TABLE customers DROP CONSTRAINT IF EXISTS customers_gender_check;

-- Recreate constraints that allow NULL values (more permissive)
ALTER TABLE customers ADD CONSTRAINT customers_employment_status_check
    CHECK (employment_status IS NULL OR employment_status IN ('employed', 'self_employed', 'unemployed', 'retired', 'student', 'other'));

ALTER TABLE customers ADD CONSTRAINT customers_trading_experience_check
    CHECK (trading_experience IS NULL OR trading_experience IN ('novice', 'intermediate', 'experienced', 'professional'));

ALTER TABLE customers ADD CONSTRAINT customers_storage_preferences_check
    CHECK (storage_preferences IS NULL OR storage_preferences IN ('allocated', 'unallocated', 'home_delivery', 'vault_storage'));

ALTER TABLE customers ADD CONSTRAINT customers_gender_check
    CHECK (gender IS NULL OR gender IN ('male', 'female', 'other', 'prefer_not_to_say'));

-- Also handle empty strings by converting them to NULL in the application layer
-- The customer service will need to handle empty string -> NULL conversion