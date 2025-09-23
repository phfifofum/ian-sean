-- Create Bullion KYC Database and Setup
-- Run this first to create the database and enable required extensions

-- Create database (run as superuser)
-- CREATE DATABASE bullion_kyc_mvp;

-- Connect to the database and enable extensions
\c saas_agents;

-- Enable required PostgreSQL extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create application roles
CREATE ROLE kyc_app_user LOGIN PASSWORD 'secure_password_here';
CREATE ROLE kyc_readonly_user LOGIN PASSWORD 'readonly_password_here';

-- Grant permissions
GRANT CONNECT ON DATABASE saas_agents TO kyc_app_user;
GRANT CONNECT ON DATABASE saas_agents TO kyc_readonly_user;

-- Set default privileges
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO kyc_app_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE ON SEQUENCES TO kyc_app_user;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO kyc_readonly_user;