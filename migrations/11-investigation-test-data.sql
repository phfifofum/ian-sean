-- Investigation Test Data
-- Comprehensive test data for different risk profiles and investigation scenarios

-- High-Risk Investigation Customers
INSERT INTO customers (
    customer_number, customer_type, first_name, last_name, date_of_birth, nationality,
    email, phone, address_line1, city, postal_code, country,
    trading_experience, annual_income_range, source_of_wealth, source_of_funds,
    account_tier, annual_trading_limit, single_transaction_limit, account_status,
    kyc_status, risk_level, risk_score,
    sanctions_screening_result, sanctions_match_found, pep_screening_result
) VALUES
-- HIGH RISK: Potential sanctions exposure + large transactions
('HIGH-001', 'individual', 'Viktor', 'Petrov', '1975-12-10', 'RUS',
 'viktor.petrov@email.com', '+7-555-0301', '123 Red Square', 'Moscow', '101000', 'RUS',
 'professional', '$500,000-$1,000,000', 'Business investments', 'Trading profits',
 'vip', 2000000.00, 500000.00, 'active',
 'approved', 'high', 85,
 'potential_match', TRUE, 'cleared'),

-- HIGH RISK: Structuring behavior + offshore connections
('HIGH-002', 'individual', 'Maria', 'Santos', '1980-06-25', 'BRA',
 'maria.santos@offshore.com', '+55-11-555-0302', '456 Beach Avenue', 'Rio de Janeiro', '20000-000', 'BRA',
 'experienced', '$200,000-$500,000', 'Inheritance', 'Family business',
 'premium', 1500000.00, 300000.00, 'active',
 'approved', 'high', 78,
 'cleared', FALSE, 'cleared'),

-- MEDIUM RISK: Higher volume but legitimate
('MED-001', 'individual', 'David', 'Chen', '1982-09-12', 'SGP',
 'david.chen@business.com', '+65-555-0201', '789 Business District', 'Singapore', '018956', 'SGP',
 'intermediate', '$100,000-$200,000', 'Business ownership', 'Company profits',
 'premium', 800000.00, 150000.00, 'active',
 'approved', 'medium', 55,
 'cleared', FALSE, 'cleared'),

-- MEDIUM RISK: Frequent small transactions
('MED-002', 'individual', 'Emma', 'Wilson', '1988-04-18', 'AUS',
 'emma.wilson@trader.com', '+61-2-555-0202', '321 Trading Street', 'Sydney', '2000', 'AUS',
 'experienced', '$75,000-$100,000', 'Investment returns', 'Trading profits',
 'standard', 500000.00, 75000.00, 'active',
 'approved', 'medium', 48,
 'cleared', FALSE, 'cleared'),

-- LOW RISK: Normal retail customers
('LOW-001', 'individual', 'Michael', 'Brown', '1990-01-30', 'USA',
 'michael.brown@gmail.com', '+1-555-0101', '123 Suburban Lane', 'Denver', '80202', 'USA',
 'novice', '$50,000-$75,000', 'Employment', 'Salary savings',
 'standard', 100000.00, 25000.00, 'active',
 'approved', 'low', 25,
 'cleared', FALSE, 'cleared'),

('LOW-002', 'individual', 'Jennifer', 'Taylor', '1985-11-08', 'CAN',
 'jennifer.taylor@email.com', '+1-416-555-0102', '456 Maple Street', 'Toronto', 'M5H 2N2', 'CAN',
 'novice', '$40,000-$50,000', 'Employment', 'Salary',
 'standard', 75000.00, 20000.00, 'active',
 'approved', 'low', 30,
 'cleared', FALSE, 'cleared');

-- HIGH RISK TRANSACTION PATTERNS FOR INVESTIGATION TESTING

-- Viktor Petrov (HIGH-001): Large, suspicious transactions
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity, unit_price_usd, 
    total_product_value, spot_price_at_sale, premium_percentage, premium_amount,
    subtotal, total_amount, payment_method, payment_status, sale_status, delivery_method
) 
SELECT 
    'SAL-HIGH001-' || generate_series,
    (SELECT id FROM customers WHERE customer_number = 'HIGH-001'),
    (SELECT id FROM products WHERE product_code = 'GOLD-BAR-1OZ'),
    NOW() - INTERVAL '30 days' + (generate_series || ' hours')::INTERVAL,
    CASE WHEN generate_series % 3 = 0 THEN 100 ELSE 50 END, -- Large quantities
    2100.00 + (generate_series * 10), -- Varying prices
    CASE WHEN generate_series % 3 = 0 THEN 210000.00 ELSE 105000.00 END,
    2050.00 + (generate_series * 8),
    2.5,
    CASE WHEN generate_series % 3 = 0 THEN 5250.00 ELSE 2625.00 END, -- Premium amount (2.5% of spot * quantity)
    CASE WHEN generate_series % 3 = 0 THEN 210000.00 ELSE 105000.00 END, -- Subtotal
    CASE WHEN generate_series % 3 = 0 THEN 215250.00 ELSE 107625.00 END,
    CASE WHEN generate_series % 2 = 0 THEN 'wire_transfer' ELSE 'crypto' END, -- Suspicious payment methods
    'cleared',
    'delivered',
    'home_delivery'
FROM generate_series(1, 15) generate_series;

-- Maria Santos (HIGH-002): Structuring pattern - amounts just below thresholds
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity, unit_price_usd,
    total_product_value, spot_price_at_sale, premium_percentage, premium_amount,
    subtotal, total_amount, payment_method, payment_status, sale_status, delivery_method
)
SELECT 
    'SAL-HIGH002-' || generate_series,
    (SELECT id FROM customers WHERE customer_number = 'HIGH-002'), 
    (SELECT id FROM products WHERE product_code = 'GOLD-BAR-1OZ'),
    NOW() - INTERVAL '25 days' + (generate_series * 2 || ' hours')::INTERVAL,
    4, -- Always 4 oz = ~$8400, just under $10k reporting threshold
    2100.00,
    8400.00,
    2050.00,
    2.5,
    205.00, -- Premium amount (2.5% of 2050 * 4)
    8400.00, -- Subtotal
    8605.00, -- Just under $10k with fees
    'bank_transfer',
    'cleared', 
    'delivered',
    'home_delivery'
FROM generate_series(1, 25) generate_series; -- 25 transactions, all just under threshold

-- MEDIUM RISK TRANSACTIONS

-- David Chen (MED-001): Higher volume but legitimate business pattern
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity, unit_price_usd,
    total_product_value, spot_price_at_sale, premium_percentage, premium_amount,
    subtotal, total_amount, payment_method, payment_status, sale_status, delivery_method
)
SELECT 
    'SAL-MED001-' || generate_series,
    (SELECT id FROM customers WHERE customer_number = 'MED-001'),
    (SELECT id FROM products WHERE product_code = 'GOLD-BAR-1OZ'),
    NOW() - INTERVAL '60 days' + (generate_series * 5 || ' days')::INTERVAL,
    CASE WHEN generate_series % 3 = 0 THEN 25 ELSE 15 END, -- Moderate quantities
    2100.00,
    CASE WHEN generate_series % 3 = 0 THEN 52500.00 ELSE 31500.00 END,
    2050.00,
    2.5,
    CASE WHEN generate_series % 3 = 0 THEN 1281.25 ELSE 768.75 END, -- Premium amount
    CASE WHEN generate_series % 3 = 0 THEN 52500.00 ELSE 31500.00 END, -- Subtotal
    CASE WHEN generate_series % 3 = 0 THEN 53781.25 ELSE 32268.75 END,
    'bank_transfer', -- Legitimate payment method
    'cleared',
    'delivered',
    'vault_storage'
FROM generate_series(1, 8) generate_series;

-- Emma Wilson (MED-002): Frequent small transactions
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity, unit_price_usd,
    total_product_value, spot_price_at_sale, premium_percentage, premium_amount,
    subtotal, total_amount, payment_method, payment_status, sale_status, delivery_method
)
SELECT 
    'SAL-MED002-' || generate_series,
    (SELECT id FROM customers WHERE customer_number = 'MED-002'),
    CASE WHEN generate_series % 2 = 0 
         THEN (SELECT id FROM products WHERE product_code = 'GOLD-BAR-1OZ')
         ELSE (SELECT id FROM products WHERE product_code = 'SILVER-BAR-1OZ') END,
    NOW() - INTERVAL '90 days' + (generate_series * 2 || ' days')::INTERVAL,
    CASE WHEN generate_series % 2 = 0 THEN 5 ELSE 50 END, -- Gold vs Silver quantities
    CASE WHEN generate_series % 2 = 0 THEN 2100.00 ELSE 26.50 END,
    CASE WHEN generate_series % 2 = 0 THEN 10500.00 ELSE 1325.00 END,
    CASE WHEN generate_series % 2 = 0 THEN 2050.00 ELSE 25.00 END,
    CASE WHEN generate_series % 2 = 0 THEN 2.5 ELSE 6.0 END,
    CASE WHEN generate_series % 2 = 0 THEN 256.25 ELSE 75.00 END, -- Premium amount
    CASE WHEN generate_series % 2 = 0 THEN 10500.00 ELSE 1325.00 END, -- Subtotal
    CASE WHEN generate_series % 2 = 0 THEN 10756.25 ELSE 1400.00 END,
    'bank_transfer',
    'cleared',
    'delivered',
    'home_delivery'
FROM generate_series(1, 30) generate_series;

-- LOW RISK TRANSACTIONS

-- Michael Brown (LOW-001): Normal retail purchases
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity, unit_price_usd,
    total_product_value, spot_price_at_sale, premium_percentage, premium_amount,
    subtotal, total_amount, payment_method, payment_status, sale_status, delivery_method
)
VALUES 
('SAL-LOW001-001', (SELECT id FROM customers WHERE customer_number = 'LOW-001'),
 (SELECT id FROM products WHERE product_code = 'GOLD-COIN-AGE'), NOW() - INTERVAL '45 days',
 2, 2150.00, 4300.00, 2050.00, 4.0, 164.00, 4300.00, 4464.00, 'bank_transfer', 'cleared', 'delivered', 'home_delivery'),
('SAL-LOW001-002', (SELECT id FROM customers WHERE customer_number = 'LOW-001'),
 (SELECT id FROM products WHERE product_code = 'SILVER-COIN-ASE'), NOW() - INTERVAL '30 days',
 10, 28.50, 285.00, 25.00, 6.0, 15.00, 285.00, 300.00, 'check', 'cleared', 'delivered', 'home_delivery'),
('SAL-LOW001-003', (SELECT id FROM customers WHERE customer_number = 'LOW-001'),
 (SELECT id FROM products WHERE product_code = 'GOLD-BAR-1OZ'), NOW() - INTERVAL '15 days',
 1, 2100.00, 2100.00, 2050.00, 2.5, 51.25, 2100.00, 2151.25, 'bank_transfer', 'cleared', 'delivered', 'home_delivery');

-- Jennifer Taylor (LOW-002): Small, infrequent purchases
INSERT INTO sales (
    sale_reference, customer_id, product_id, sale_date, quantity, unit_price_usd,
    total_product_value, spot_price_at_sale, premium_percentage, premium_amount,
    subtotal, total_amount, payment_method, payment_status, sale_status, delivery_method
)
VALUES
('SAL-LOW002-001', (SELECT id FROM customers WHERE customer_number = 'LOW-002'),
 (SELECT id FROM products WHERE product_code = 'SILVER-COIN-ASE'), NOW() - INTERVAL '60 days',
 5, 28.50, 142.50, 25.00, 6.0, 7.50, 142.50, 150.00, 'check', 'cleared', 'delivered', 'home_delivery'),
('SAL-LOW002-002', (SELECT id FROM customers WHERE customer_number = 'LOW-002'),
 (SELECT id FROM products WHERE product_code = 'SILVER-BAR-1OZ'), NOW() - INTERVAL '20 days',
 20, 26.50, 530.00, 25.00, 6.0, 30.00, 530.00, 560.00, 'bank_transfer', 'cleared', 'delivered', 'home_delivery');

-- PURCHASE TRANSACTIONS (Customer selling back to company)
-- HIGH RISK: Large buyback transactions that could indicate money laundering

-- Viktor Petrov (HIGH-001): Large buyback transactions (potential money laundering red flag)
INSERT INTO purchases (
    purchase_reference, customer_id, purchase_date, metal_type, net_weight_grams, troy_ounces,
    spot_price_at_purchase, buyback_percentage, unit_price_usd, total_purchase_value,
    net_payment_amount, payment_method, purchase_status
)
VALUES
('PUR-HIGH001-001', (SELECT id FROM customers WHERE customer_number = 'HIGH-001'),
 NOW() - INTERVAL '10 days', 'gold', 3110.35, 100.0, 2040.00, 98.5, 2009.40, 200940.00, 
 200940.00, 'wire_transfer', 'completed'),
('PUR-HIGH001-002', (SELECT id FROM customers WHERE customer_number = 'HIGH-001'),
 NOW() - INTERVAL '5 days', 'gold', 1555.175, 50.0, 2050.00, 98.5, 2019.25, 100962.50,
 100962.50, 'wire_transfer', 'completed');

-- Maria Santos (HIGH-002): Quick flip transactions (buy then sell quickly - suspicious)
INSERT INTO purchases (
    purchase_reference, customer_id, purchase_date, metal_type, net_weight_grams, troy_ounces,
    spot_price_at_purchase, buyback_percentage, unit_price_usd, total_purchase_value,
    net_payment_amount, payment_method, purchase_status
)
VALUES
('PUR-HIGH002-001', (SELECT id FROM customers WHERE customer_number = 'HIGH-002'),
 NOW() - INTERVAL '5 days', 'gold', 124.41, 4.0, 2045.00, 98.5, 2014.33, 8057.32,
 8057.32, 'bank_transfer', 'completed'),
('PUR-HIGH002-002', (SELECT id FROM customers WHERE customer_number = 'HIGH-002'),
 NOW() - INTERVAL '3 days', 'gold', 124.41, 4.0, 2050.00, 98.5, 2019.25, 8077.00,
 8077.00, 'bank_transfer', 'completed');

-- MEDIUM RISK: Normal business patterns
INSERT INTO purchases (
    purchase_reference, customer_id, purchase_date, metal_type, net_weight_grams, troy_ounces,
    spot_price_at_purchase, buyback_percentage, unit_price_usd, total_purchase_value,
    net_payment_amount, payment_method, purchase_status
)
VALUES
-- David Chen (MED-001): Business customer legitimate buybacks
('PUR-MED001-001', (SELECT id FROM customers WHERE customer_number = 'MED-001'),
 NOW() - INTERVAL '30 days', 'gold', 466.55, 15.0, 2030.00, 97.0, 1969.10, 29536.50,
 29536.50, 'bank_transfer', 'completed'),

-- Emma Wilson (MED-002): Normal trading patterns
('PUR-MED002-001', (SELECT id FROM customers WHERE customer_number = 'MED-002'),
 NOW() - INTERVAL '45 days', 'silver', 311.035, 10.0, 24.50, 95.0, 23.28, 232.80,
 232.80, 'bank_transfer', 'completed');

-- LOW RISK: Small, infrequent buybacks
INSERT INTO purchases (
    purchase_reference, customer_id, purchase_date, metal_type, net_weight_grams, troy_ounces,
    spot_price_at_purchase, buyback_percentage, unit_price_usd, total_purchase_value,
    net_payment_amount, payment_method, purchase_status
)
VALUES
-- Michael Brown (LOW-001): Small retail buyback
('PUR-LOW001-001', (SELECT id FROM customers WHERE customer_number = 'LOW-001'),
 NOW() - INTERVAL '60 days', 'gold', 31.1035, 1.0, 2000.00, 96.0, 1920.00, 1920.00,
 1920.00, 'check', 'completed'),

-- Jennifer Taylor (LOW-002): Small silver buyback
('PUR-LOW002-001', (SELECT id FROM customers WHERE customer_number = 'LOW-002'),
 NOW() - INTERVAL '90 days', 'silver', 155.52, 5.0, 23.00, 94.0, 21.62, 108.10,
 108.10, 'check', 'completed');

-- COMMUNICATION HISTORY (Suspicious interactions)
UPDATE customers SET communication_history = '[
    {
        "date": "2025-08-20T10:30:00Z",
        "type": "email",
        "summary": "Customer unable to clearly explain source of $200K deposit",
        "risk_indicator": "source_of_funds_inconsistency",
        "agent": "compliance_team"
    },
    {
        "date": "2025-08-22T14:15:00Z", 
        "type": "phone",
        "summary": "Customer evasive about business operations when asked for enhanced documentation",
        "risk_indicator": "enhanced_dd_resistance",
        "agent": "senior_analyst"
    }
]'::jsonb
WHERE customer_number = 'HIGH-001';

UPDATE customers SET communication_history = '[
    {
        "date": "2025-08-25T09:00:00Z",
        "type": "email",
        "summary": "Customer asking about transaction reporting thresholds",
        "risk_indicator": "threshold_awareness",
        "agent": "sales_team"  
    },
    {
        "date": "2025-08-26T16:30:00Z",
        "type": "phone", 
        "summary": "Customer inquired about keeping transactions under $10K",
        "risk_indicator": "structuring_inquiry",
        "agent": "compliance_team"
    }
]'::jsonb
WHERE customer_number = 'HIGH-002';

-- Update risk factors with investigation triggers
UPDATE customers SET risk_factors = '[
    "high_value_transactions",
    "sanctions_potential_match", 
    "offshore_connections",
    "source_of_funds_unclear"
]'::jsonb
WHERE customer_number = 'HIGH-001';

UPDATE customers SET risk_factors = '[
    "structuring_pattern",
    "threshold_awareness", 
    "frequent_round_amounts",
    "quick_flip_trading"
]'::jsonb
WHERE customer_number = 'HIGH-002';

UPDATE customers SET risk_factors = '[
    "high_volume_legitimate",
    "business_customer"
]'::jsonb  
WHERE customer_number = 'MED-001';

UPDATE customers SET risk_factors = '[
    "frequent_small_transactions",
    "active_trader"
]'::jsonb
WHERE customer_number = 'MED-002';

-- Comments for test scenarios
COMMENT ON TABLE customers IS 'Investigation test data includes:
HIGH-001: Sanctions potential + large transactions  
HIGH-002: Structuring behavior + threshold awareness
MED-001: High volume but legitimate business
MED-002: Frequent small legitimate transactions
LOW-001/002: Normal retail customers';