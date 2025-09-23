-- Purchases Table for Bullion and Coin Purchase Transactions (Buybacks)
-- Records customer sales of precious metals back to the company

CREATE TABLE purchases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    purchase_reference VARCHAR(100) UNIQUE NOT NULL,
    customer_id UUID NOT NULL REFERENCES customers(id),
    product_id UUID REFERENCES products(id), -- May be NULL for non-inventory items
    
    -- Purchase Details
    purchase_date TIMESTAMP NOT NULL DEFAULT NOW(),
    purchase_type VARCHAR(50) NOT NULL DEFAULT 'buyback', -- buyback, consignment, trade_in
    purchase_status VARCHAR(50) NOT NULL DEFAULT 'quoted' CHECK (purchase_status IN ('quoted', 'accepted', 'verified', 'paid', 'completed', 'cancelled')),
    
    -- Item Description (for non-inventory items)
    item_description TEXT,
    metal_type VARCHAR(20) NOT NULL CHECK (metal_type IN ('gold', 'silver', 'platinum', 'palladium')),
    metal_purity VARCHAR(10), -- 999.9, 925, 958, 950, etc.
    item_form VARCHAR(50), -- bar, coin, jewelry, scrap, rounds
    
    -- Weight and Quantity
    gross_weight_grams DECIMAL(10,3),
    net_weight_grams DECIMAL(10,3) NOT NULL,
    troy_ounces DECIMAL(10,4) NOT NULL,
    quantity INTEGER DEFAULT 1,
    
    -- Item Condition and Quality
    item_condition VARCHAR(50), -- excellent, good, fair, poor, damaged
    quality_notes TEXT,
    estimated_purity DECIMAL(6,4),
    assay_required BOOLEAN DEFAULT FALSE,
    assay_results TEXT,
    
    -- Pricing
    spot_price_at_purchase DECIMAL(10,2) NOT NULL,
    buyback_percentage DECIMAL(5,2) NOT NULL, -- Percentage of spot price
    unit_price_usd DECIMAL(15,2) NOT NULL,
    total_purchase_value DECIMAL(15,2) NOT NULL,
    
    -- Deductions
    assay_fee DECIMAL(10,2) DEFAULT 0,
    processing_fee DECIMAL(10,2) DEFAULT 0,
    shipping_fee DECIMAL(10,2) DEFAULT 0,
    other_deductions DECIMAL(10,2) DEFAULT 0,
    
    -- Final Payment
    total_deductions DECIMAL(15,2) DEFAULT 0,
    net_payment_amount DECIMAL(15,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    
    -- Payment Information
    payment_method VARCHAR(50) NOT NULL, -- bank_transfer, check, cash, store_credit
    payment_status VARCHAR(50) DEFAULT 'pending' CHECK (payment_status IN ('pending', 'processing', 'sent', 'received', 'failed')),
    payment_reference VARCHAR(100),
    payment_date TIMESTAMP,
    
    -- Item Receipt and Verification
    received_date TIMESTAMP,
    verification_date TIMESTAMP,
    verified_by VARCHAR(100),
    receipt_method VARCHAR(50), -- mail, courier, walk_in, pickup
    
    -- Item Tracking
    item_serial_numbers TEXT[], -- Array of serial numbers for multiple items
    item_photos TEXT[], -- Array of photo URLs/paths
    certificate_numbers TEXT[], -- Array of certificate numbers
    
    -- Risk and Compliance
    source_verification_required BOOLEAN DEFAULT FALSE,
    source_documentation TEXT,
    suspicious_activity_flagged BOOLEAN DEFAULT FALSE,
    compliance_notes TEXT,
    
    -- Inventory Integration
    added_to_inventory BOOLEAN DEFAULT FALSE,
    inventory_reference VARCHAR(100),
    resale_product_id UUID,
    
    -- Customer Communication
    quote_valid_until TIMESTAMP,
    customer_acceptance_date TIMESTAMP,
    customer_notes TEXT,
    internal_notes TEXT,
    
    -- Integration References
    external_reference VARCHAR(100),
    accounting_reference VARCHAR(100),
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_purchases_reference ON purchases(purchase_reference);
CREATE INDEX idx_purchases_customer ON purchases(customer_id);
CREATE INDEX idx_purchases_product ON purchases(product_id);
CREATE INDEX idx_purchases_date ON purchases(purchase_date);
CREATE INDEX idx_purchases_status ON purchases(purchase_status);
CREATE INDEX idx_purchases_metal_type ON purchases(metal_type);
CREATE INDEX idx_purchases_payment_status ON purchases(payment_status);
CREATE INDEX idx_purchases_troy_ounces ON purchases(troy_ounces);

-- Composite indexes for common queries
CREATE INDEX idx_purchases_customer_date ON purchases(customer_id, purchase_date);
CREATE INDEX idx_purchases_metal_date ON purchases(metal_type, purchase_date);
CREATE INDEX idx_purchases_customer_status ON purchases(customer_id, purchase_status);

-- Foreign key constraints
ALTER TABLE purchases ADD CONSTRAINT fk_purchases_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT;

ALTER TABLE purchases ADD CONSTRAINT fk_purchases_product 
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL;

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_purchases_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_purchases_timestamp 
    BEFORE UPDATE ON purchases FOR EACH ROW EXECUTE FUNCTION update_purchases_timestamp();