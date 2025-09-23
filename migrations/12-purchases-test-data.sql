-- Purchase Test Data for Investigation
-- HIGH RISK: Buyback transactions that could indicate money laundering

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