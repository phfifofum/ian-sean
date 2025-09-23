-- Products Table for Bullion and Coin Inventory
-- Stores precious metals products with detailed specifications

CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_code VARCHAR(50) UNIQUE NOT NULL,
    product_name VARCHAR(200) NOT NULL,
    
    -- Metal Classification
    metal_type VARCHAR(20) NOT NULL CHECK (metal_type IN ('gold', 'silver', 'platinum', 'palladium')),
    metal_purity VARCHAR(10) NOT NULL, -- 999.9, 925, 958, 950, etc.
    purity_decimal DECIMAL(6,4), -- 0.9999, 0.925, etc. for calculations
    
    -- Product Type
    product_form VARCHAR(50) NOT NULL CHECK (product_form IN ('bar', 'coin', 'round', 'jewelry', 'certificate')),
    product_category VARCHAR(50), -- investment, collectible, numismatic, industrial
    
    -- Physical Specifications
    weight_troy_oz DECIMAL(10,4) NOT NULL,
    weight_grams DECIMAL(10,3),
    dimensions VARCHAR(100), -- "50mm x 28mm x 3.2mm"
    
    -- Manufacturer Information
    manufacturer VARCHAR(100),
    mint_name VARCHAR(100),
    assayer VARCHAR(100),
    refinery VARCHAR(100),
    
    -- Coin-Specific Fields
    year_minted INTEGER,
    coin_grade VARCHAR(20), -- MS70, MS69, PF70, etc.
    coin_series VARCHAR(100), -- American Eagle, Maple Leaf, Britannia, etc.
    mintage_limit INTEGER,
    legal_tender_value DECIMAL(10,2),
    
    -- Bar-Specific Fields
    bar_number VARCHAR(100),
    assay_certificate VARCHAR(100),
    serial_number VARCHAR(100),
    
    -- Market Data
    current_premium_percentage DECIMAL(5,2), -- Premium over spot price
    buy_back_percentage DECIMAL(5,2), -- Percentage of spot for buyback
    
    -- Inventory Management
    inventory_status VARCHAR(20) DEFAULT 'active' CHECK (inventory_status IN ('active', 'inactive', 'discontinued')),
    minimum_order_quantity INTEGER DEFAULT 1,
    maximum_order_quantity INTEGER,
    
    -- Storage and Handling
    storage_requirements TEXT,
    handling_instructions TEXT,
    insurance_category VARCHAR(50),
    
    -- Compliance
    investment_grade BOOLEAN DEFAULT TRUE,
    vat_applicable BOOLEAN DEFAULT FALSE,
    export_restricted BOOLEAN DEFAULT FALSE,
    import_duty_applicable BOOLEAN DEFAULT FALSE,
    
    -- Audit Fields
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    updated_by VARCHAR(100)
);

-- Performance Indexes
CREATE INDEX idx_products_code ON products(product_code);
CREATE INDEX idx_products_metal_type ON products(metal_type);
CREATE INDEX idx_products_form ON products(product_form);
CREATE INDEX idx_products_manufacturer ON products(manufacturer);
CREATE INDEX idx_products_weight ON products(weight_troy_oz);
CREATE INDEX idx_products_status ON products(inventory_status);
CREATE INDEX idx_products_year ON products(year_minted);

-- Composite indexes for common queries
CREATE INDEX idx_products_metal_form ON products(metal_type, product_form);
CREATE INDEX idx_products_search ON products(metal_type, product_form, inventory_status);

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_products_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_products_timestamp 
    BEFORE UPDATE ON products FOR EACH ROW EXECUTE FUNCTION update_products_timestamp();