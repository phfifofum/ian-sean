-- Execute All Table Creation Scripts for Bullion KYC MVP
-- Run this script to create all tables in the correct order

\echo 'Creating Bullion KYC MVP Database Tables...'

-- 1. Create customers table first (referenced by other tables)
\echo 'Creating customers table...'
\i 01-customers-table.sql

-- 2. Create products table (referenced by sales and purchases)
\echo 'Creating products table...'
\i 02-products-table.sql

-- 3. Create sales table (referenced by cases)
\echo 'Creating sales table...'
\i 03-sales-table.sql

-- 4. Create purchases table (referenced by cases)
\echo 'Creating purchases table...'
\i 04-purchases-table.sql

-- 5. Create cases table (references customers, sales, purchases, products)
\echo 'Creating case management table...'
\i 05-case-management-table.sql

-- 6. Create KYC table (references customers)
\echo 'Creating KYC table...'
\i 06-kyc-table.sql

\echo 'All tables created successfully!'

-- Display table information
\echo 'Table Summary:'
SELECT 
    schemaname,
    tablename,
    tableowner
FROM pg_tables 
WHERE schemaname = 'public'
ORDER BY tablename;