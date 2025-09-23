-- Sample Data for All Tables
-- Populate tables with realistic bullion customer data

-- Insert Customers
INSERT INTO customers (
    customer_number, customer_type, first_name, last_name, date_of_birth, nationality,
    email, phone, address_line1, city, postal_code, country,
    trading_experience, investment_objectives, preferred_metals, storage_preferences,
    account_tier, annual_trading_limit, single_transaction_limit
) VALUES
('CUST-001', 'individual', 'John', 'Smith', '1978-03-15', 'USA',
 'john.smith@email.com', '+1-555-0101', '123 Main Street', 'New York', '10001', 'USA',
 'intermediate', 'Wealth preservation', '["gold", "silver"]', 'vault_storage',
 'premium', 100000.00, 25000.00),
('CUST-002', 'individual', 'Sarah', 'Johnson', '1985-07-22', 'CAN', 
 'sarah.johnson@email.com', '+1-416-555-0102', '456 Oak Avenue', 'Toronto', 'M5H 2N2', 'CAN',
 'novice', 'Getting started with precious metals', '["gold"]', 'home_delivery',
 'standard', 50000.00, 10000.00),
('CORP-001', 'corporate', NULL, NULL, NULL, NULL,
 'treasury@goldmininginc.com', '+1-555-0201', '1000 Mining Plaza', 'Denver', '80202', 'USA',
 'professional', 'Hedging operations', '["gold"]', 'allocated',
 'vip', 5000000.00, 1000000.00);

-- Update corporate details
UPDATE customers SET 
    company_name = 'Gold Mining Inc.',
    incorporation_date = '2010-05-15'::DATE,
    jurisdiction_of_incorporation = 'USA',
    company_registration_number = 'DE-123456789'
WHERE customer_number = 'CORP-001';

-- Insert Products
INSERT INTO products (
    product_code, product_name, metal_type, metal_purity, purity_decimal,
    product_form, weight_troy_oz, weight_grams, manufacturer,
    current_premium_percentage, buy_back_percentage, minimum_order_quantity
) VALUES
('GOLD-BAR-1OZ', '1 oz Gold Bar', 'gold', '999.9', 0.9999,
 'bar', 1.0000, 31.1035, 'PAMP Suisse', 3.5, 98.5, 1),
('GOLD-COIN-AGE', '1 oz American Gold Eagle', 'gold', '916.7', 0.9167,
 'coin', 1.0000, 31.1035, 'U.S. Mint', 4.0, 97.0, 1),
('SILVER-BAR-1OZ', '1 oz Silver Bar', 'silver', '999.9', 0.9999,
 'bar', 1.0000, 31.1035, 'PAMP Suisse', 5.5, 95.0, 1),
('SILVER-COIN-ASE', '1 oz American Silver Eagle', 'silver', '999.0', 0.9990,
 'coin', 1.0000, 31.1035, 'U.S. Mint', 6.0, 94.5, 1);

-- Insert KYC Records
INSERT INTO kyc (
    customer_id, kyc_status, verification_level, overall_risk_score, risk_category,
    identity_verification_status, address_verification_status, 
    pep_screening_status, pep_screening_result,
    sanctions_screening_status, sanctions_screening_result,
    approved_by, approval_date
) VALUES
((SELECT id FROM customers WHERE customer_number = 'CUST-001'),
 'approved', 'standard', 25, 'low', 'verified', 'verified',
 'complete', 'clear', 'complete', 'clear',
 'compliance_officer_001', '2025-01-15 10:30:00'),
((SELECT id FROM customers WHERE customer_number = 'CUST-002'),
 'under_review', 'standard', 35, 'medium', 'verified', 'pending',
 'pending', NULL, 'pending', NULL, NULL, NULL),
((SELECT id FROM customers WHERE customer_number = 'CORP-001'),
 'approved', 'enhanced', 40, 'medium', 'verified', 'verified',
 'complete', 'clear', 'complete', 'clear',
 'senior_compliance_manager', '2025-01-08 11:00:00');

-- Insert Sales
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity,
    unit_price_usd, total_product_value, spot_price_at_sale, premium_percentage,
    subtotal, total_amount, payment_method, sale_status, payment_status
) VALUES
('SALE-001', 
 (SELECT id FROM customers WHERE customer_number = 'CUST-001'),
 (SELECT id FROM products WHERE product_code = 'GOLD-COIN-AGE'),
 '2025-01-15 10:30:00', 5, 2080.00, 10400.00, 2000.00, 4.0,
 10400.00, 10400.00, 'bank_transfer', 'delivered', 'cleared'),
('SALE-002',
 (SELECT id FROM customers WHERE customer_number = 'CUST-002'),
 (SELECT id FROM products WHERE product_code = 'GOLD-BAR-1OZ'),
 '2025-01-18 14:20:00', 2, 2070.00, 4140.00, 2000.00, 3.5,
 4140.00, 4140.00, 'bank_transfer', 'shipped', 'cleared');

-- Insert Purchases  
INSERT INTO purchases (
    purchase_reference, customer_id, product_id, purchase_date, 
    metal_type, troy_ounces, quantity, spot_price_at_purchase,
    buyback_percentage, unit_price_usd, total_purchase_value,
    net_payment_amount, payment_method, purchase_status
) VALUES
('PURCH-001',
 (SELECT id FROM customers WHERE customer_number = 'CUST-001'),
 (SELECT id FROM products WHERE product_code = 'SILVER-COIN-ASE'),
 '2025-02-10 14:30:00', 'silver', 1.0000, 10, 30.50, 94.5,
 28.82, 288.20, 273.20, 'bank_transfer', 'completed');

-- Insert Cases
INSERT INTO cases (
    case_number, case_type, case_priority, case_title, case_description,
    customer_id, related_sale_id, case_status, assigned_to
) VALUES
('CASE-001', 'customer_service', 'medium', 'Delivery Inquiry',
 'Customer asking about delivery status for recent gold purchase',
 (SELECT id FROM customers WHERE customer_number = 'CUST-002'),
 (SELECT id FROM sales WHERE sale_reference = 'SALE-002'),
 'open', 'support_agent_001'),
('CASE-002', 'compliance', 'high', 'Enhanced Due Diligence Review',
 'Periodic review for high-value corporate customer',
 (SELECT id FROM customers WHERE customer_number = 'CORP-001'),
 NULL, 'in_progress', 'compliance_team');