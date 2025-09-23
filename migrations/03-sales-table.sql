-- Sales Table for Bullion and Coin Sales Transactions
-- Records customer purchases of precious metals products

CREATE TABLE sales (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sale_reference VARCHAR(100) UNIQUE NOT NULL,
    customer_id UUID NOT NULL REFERENCES customers(id),
    product_id UUID NOT NULL REFERENCES products(id),
    
    -- Sale Details
    sale_date TIMESTAMP NOT NULL DEFAULT NOW(),
    sale_type VARCHAR(50) NOT NULL DEFAULT 'standard_sale', -- standard_sale, spot_sale, forward_sale, layaway
    sale_status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (sale_status IN ('pending', 'confirmed', 'allocated', 'shipped', 'delivered', 'cancelled')),
    
    -- Quantity and Pricing
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_usd DECIMAL(15,2) NOT NULL,
    total_product_value DECIMAL(15,2) NOT NULL,
    
    -- Spot Price Context
    spot_price_at_sale DECIMAL(10,2) NOT NULL,
    premium_percentage DECIMAL(5,2) NOT NULL,
    premium_amount DECIMAL(15,2) NOT NULL,
    
    -- Additional Costs
    shipping_cost DECIMAL(10,2) DEFAULT 0,
    insurance_cost DECIMAL(10,2) DEFAULT 0,
    handling_fee DECIMAL(10,2) DEFAULT 0,
    storage_fee DECIMAL(10,2) DEFAULT 0,
    other_fees DECIMAL(10,2) DEFAULT 0,
    
    -- Total Transaction
    subtotal DECIMAL(15,2) NOT NULL,
    tax_amount DECIMAL(15,2) DEFAULT 0,
    total_amount DECIMAL(15,2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    
    -- Payment Information
    payment_method VARCHAR(50) NOT NULL, -- bank_transfer, wire_transfer, check, cash, crypto, credit_card
    payment_status VARCHAR(50) DEFAULT 'pending' CHECK (payment_status IN ('pending', 'processing', 'received', 'cleared', 'failed', 'refunded')),
    payment_reference VARCHAR(100),
    payment_date TIMESTAMP,
    payment_cleared_date TIMESTAMP,
    
    -- Delivery Information
    delivery_method VARCHAR(50) NOT NULL, -- vault_storage, allocated_storage, home_delivery, pickup
    delivery_address TEXT,
    storage_location VARCHAR(100),
    vault_account_reference VARCHAR(100),
    
    -- Shipping Details
    shipping_carrier VARCHAR(100),
    tracking_number VARCHAR(100),
    shipped_date TIMESTAMP,
    delivery_date TIMESTAMP,
    delivery_confirmation VARCHAR(100),
    
    -- Risk and Compliance
    aml_check_required BOOLEAN DEFAULT FALSE,
    aml_check_completed BOOLEAN DEFAULT FALSE,
    source_of_funds_verified BOOLEAN DEFAULT FALSE,
    large_transaction_reported BOOLEAN DEFAULT FALSE,
    
    -- Special Instructions
    customer_notes TEXT,
    internal_notes TEXT,
    special_instructions TEXT,
    
    -- Integration References
    external_order_id VARCHAR(100),
    crm_reference VARCHAR(100),
    accounting_reference VARCHAR(100),
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_sales_reference ON sales(sale_reference);
CREATE INDEX idx_sales_customer ON sales(customer_id);
CREATE INDEX idx_sales_product ON sales(product_id);
CREATE INDEX idx_sales_date ON sales(sale_date);
CREATE INDEX idx_sales_status ON sales(sale_status);
CREATE INDEX idx_sales_payment_status ON sales(payment_status);
CREATE INDEX idx_sales_delivery_method ON sales(delivery_method);
CREATE INDEX idx_sales_total_amount ON sales(total_amount);

-- Composite indexes for common queries
CREATE INDEX idx_sales_customer_date ON sales(customer_id, sale_date);
CREATE INDEX idx_sales_customer_status ON sales(customer_id, sale_status);
CREATE INDEX idx_sales_date_amount ON sales(sale_date, total_amount);

-- Foreign key constraints
ALTER TABLE sales ADD CONSTRAINT fk_sales_customer 
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT;

ALTER TABLE sales ADD CONSTRAINT fk_sales_product 
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT;

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_sales_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_sales_timestamp 
    BEFORE UPDATE ON sales FOR EACH ROW EXECUTE FUNCTION update_sales_timestamp();