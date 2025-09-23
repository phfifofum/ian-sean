-- PostgreSQL Triggers for Automatic KYC Sale Monitoring Workflow
-- Automatically trigger KYC monitoring workflow when new sale is added

-- Function to call FastAPI KYC endpoint for sale monitoring
CREATE OR REPLACE FUNCTION trigger_kyc_sale_monitoring()
RETURNS TRIGGER AS $$
DECLARE
    sale_data jsonb;
    customer_data jsonb;
    notification_payload jsonb;
BEGIN
    -- Only trigger on INSERT of new sales
    IF TG_OP = 'INSERT' THEN
        
        -- Get customer data for context
        SELECT row_to_json(c.*) INTO customer_data
        FROM customers c 
        WHERE c.id = NEW.customer_id;
        
        -- Build sale data for API call
        sale_data := jsonb_build_object(
            'sale_id', NEW.id,
            'sale_reference', NEW.sale_reference,
            'customer_id', NEW.customer_id,
            'product_id', NEW.product_id,
            'sale_date', NEW.sale_date,
            'sale_type', NEW.sale_type,
            'sale_status', NEW.sale_status,
            'quantity', NEW.quantity,
            'unit_price_usd', NEW.unit_price_usd,
            'total_product_value', NEW.total_product_value,
            'spot_price_at_sale', NEW.spot_price_at_sale,
            'premium_percentage', NEW.premium_percentage,
            'premium_amount', NEW.premium_amount,
            'shipping_cost', NEW.shipping_cost,
            'insurance_cost', NEW.insurance_cost,
            'handling_fee', NEW.handling_fee,
            'storage_fee', NEW.storage_fee,
            'other_fees', NEW.other_fees,
            'subtotal', NEW.subtotal,
            'tax_amount', NEW.tax_amount,
            'total_amount', NEW.total_amount,
            'currency', NEW.currency,
            'payment_method', NEW.payment_method,
            'payment_status', NEW.payment_status,
            'delivery_method', NEW.delivery_method,
            'delivery_address', NEW.delivery_address,
            'aml_check_required', NEW.aml_check_required,
            'aml_check_completed', NEW.aml_check_completed,
            'source_of_funds_verified', NEW.source_of_funds_verified,
            'large_transaction_reported', NEW.large_transaction_reported,
            'customer_notes', NEW.customer_notes,
            'internal_notes', NEW.internal_notes,
            'created_at', NEW.created_at
        );
        
        -- Create notification payload for FastAPI KYC monitoring
        notification_payload := jsonb_build_object(
            'trigger_type', 'monitoring',
            'query', format('New sale transaction %s for customer %s. Amount: %s %s. Monitor for risk and compliance requirements including transaction patterns, velocity analysis, and threshold breaches.',
                            NEW.sale_reference, 
                            COALESCE(customer_data->>'customer_number', NEW.customer_id::text),
                            NEW.total_amount,
                            NEW.currency),
            'customer_data', sale_data,
            'sale_data', sale_data,
            'monitoring_context', jsonb_build_object(
                'transaction_amount', NEW.total_amount,
                'transaction_currency', NEW.currency,
                'payment_method', NEW.payment_method,
                'delivery_method', NEW.delivery_method,
                'customer_risk_flags', jsonb_build_object(
                    'aml_check_required', NEW.aml_check_required,
                    'large_transaction', NEW.total_amount > 10000,
                    'cross_border', NEW.delivery_method = 'home_delivery' AND NEW.delivery_address IS NOT NULL,
                    'high_value', NEW.total_amount > 25000
                )
            )
        );
        
        -- Log the trigger event
        RAISE NOTICE 'KYC Sale Monitoring Trigger: Sale % (%) created for customer %, amount %, notifying FastAPI', 
                     NEW.sale_reference, NEW.id, NEW.customer_id, NEW.total_amount;
        
        -- Notify FastAPI via PostgreSQL LISTEN/NOTIFY mechanism
        PERFORM pg_notify('kyc_sale_monitoring_trigger', notification_payload::text);
        
        -- Update sale record to indicate KYC monitoring triggered
        UPDATE sales 
        SET 
            internal_notes = COALESCE(internal_notes, '') || 
                format(' [KYC monitoring triggered at %s via database trigger]', NOW()),
            updated_at = NOW()
        WHERE id = NEW.id;
        
        RETURN NEW;
    END IF;
    
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Create trigger that fires AFTER INSERT on sales table
DROP TRIGGER IF EXISTS trigger_sale_kyc_monitoring ON sales;

CREATE TRIGGER trigger_sale_kyc_monitoring
    AFTER INSERT ON sales
    FOR EACH ROW
    EXECUTE FUNCTION trigger_kyc_sale_monitoring();

-- Create trigger for significant sale updates that might require re-assessment
CREATE OR REPLACE FUNCTION trigger_kyc_sale_update_monitoring()
RETURNS TRIGGER AS $$
DECLARE
    sale_data jsonb;
    customer_data jsonb;
    significant_changes text[] := ARRAY[]::text[];
    notification_payload jsonb;
BEGIN
    -- Check for significant changes that require KYC re-assessment
    IF OLD.total_amount IS DISTINCT FROM NEW.total_amount AND NEW.total_amount > OLD.total_amount * 1.5 THEN
        significant_changes := array_append(significant_changes, 'significant_amount_increase');
    END IF;
    
    IF OLD.payment_method IS DISTINCT FROM NEW.payment_method THEN
        significant_changes := array_append(significant_changes, 'payment_method_change');
    END IF;
    
    IF OLD.delivery_method IS DISTINCT FROM NEW.delivery_method THEN
        significant_changes := array_append(significant_changes, 'delivery_method_change');
    END IF;
    
    IF OLD.delivery_address IS DISTINCT FROM NEW.delivery_address AND NEW.delivery_address IS NOT NULL THEN
        significant_changes := array_append(significant_changes, 'delivery_address_change');
    END IF;
    
    IF OLD.aml_check_required IS DISTINCT FROM NEW.aml_check_required AND NEW.aml_check_required = TRUE THEN
        significant_changes := array_append(significant_changes, 'aml_check_now_required');
    END IF;
    
    -- Only trigger if there are significant changes and sale is still active
    IF array_length(significant_changes, 1) > 0 AND NEW.sale_status NOT IN ('cancelled', 'delivered') THEN
        
        -- Get customer data for context
        SELECT row_to_json(c.*) INTO customer_data
        FROM customers c 
        WHERE c.id = NEW.customer_id;
        
        sale_data := jsonb_build_object(
            'sale_id', NEW.id,
            'sale_reference', NEW.sale_reference,
            'customer_id', NEW.customer_id,
            'changes', significant_changes,
            'trigger_reason', 'significant_sale_update',
            'old_amount', OLD.total_amount,
            'new_amount', NEW.total_amount,
            'old_payment_method', OLD.payment_method,
            'new_payment_method', NEW.payment_method
        );
        
        notification_payload := jsonb_build_object(
            'trigger_type', 'monitoring',
            'query', format(
                'Sale update requires KYC re-assessment for %s (ID: %s). Changes: %s. Previous amount: %s, New amount: %s',
                NEW.sale_reference,
                NEW.customer_id,
                array_to_string(significant_changes, ', '),
                OLD.total_amount,
                NEW.total_amount
            ),
            'customer_data', customer_data,
            'sale_data', sale_data,
            'change_analysis', jsonb_build_object(
                'changes_detected', significant_changes,
                'change_severity', CASE 
                    WHEN 'significant_amount_increase' = ANY(significant_changes) THEN 'high'
                    WHEN 'aml_check_now_required' = ANY(significant_changes) THEN 'high'
                    ELSE 'medium'
                END
            )
        );
        
        RAISE NOTICE 'KYC Sale Update Trigger: Sale % modified, requires re-assessment. Changes: %', 
            NEW.sale_reference, array_to_string(significant_changes, ', ');
        
        -- Notify FastAPI via LISTEN/NOTIFY
        PERFORM pg_notify('kyc_sale_monitoring_trigger', notification_payload::text);
        
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for sale updates
DROP TRIGGER IF EXISTS trigger_sale_kyc_update ON sales;

CREATE TRIGGER trigger_sale_kyc_update
    AFTER UPDATE ON sales
    FOR EACH ROW
    EXECUTE FUNCTION trigger_kyc_sale_update_monitoring();

-- Function to manually trigger KYC monitoring workflow for existing sales
CREATE OR REPLACE FUNCTION manual_trigger_kyc_sale_monitoring(sale_uuid UUID)
RETURNS jsonb AS $$
DECLARE
    sale_record sales%ROWTYPE;
    customer_record customers%ROWTYPE;
    result jsonb;
BEGIN
    -- Get sale record
    SELECT * INTO sale_record FROM sales WHERE id = sale_uuid;
    
    IF NOT FOUND THEN
        RETURN jsonb_build_object('success', false, 'error', 'Sale not found');
    END IF;
    
    -- Get customer record
    SELECT * INTO customer_record FROM customers WHERE id = sale_record.customer_id;
    
    -- Trigger monitoring by calling the trigger function manually
    -- This simulates an INSERT to trigger the monitoring workflow
    PERFORM pg_notify('kyc_sale_monitoring_trigger', jsonb_build_object(
        'trigger_type', 'monitoring',
        'manual_trigger', true,
        'query', format('Manual KYC monitoring trigger for sale %s', sale_record.sale_reference),
        'customer_data', row_to_json(customer_record),
        'sale_data', row_to_json(sale_record)
    )::text);
    
    RETURN jsonb_build_object(
        'success', true, 
        'sale_id', sale_uuid,
        'sale_reference', sale_record.sale_reference,
        'customer_id', sale_record.customer_id,
        'total_amount', sale_record.total_amount,
        'message', 'KYC monitoring workflow triggered manually'
    );
END;
$$ LANGUAGE plpgsql;

-- Grant permissions for the KYC service user
GRANT EXECUTE ON FUNCTION trigger_kyc_sale_monitoring() TO saas_user;
GRANT EXECUTE ON FUNCTION trigger_kyc_sale_update_monitoring() TO saas_user;
GRANT EXECUTE ON FUNCTION manual_trigger_kyc_sale_monitoring(UUID) TO saas_user;

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_sales_customer_monitoring ON sales(customer_id, sale_status, total_amount);
CREATE INDEX IF NOT EXISTS idx_sales_monitoring_flags ON sales(aml_check_required, large_transaction_reported, sale_status);

-- Comments for documentation
COMMENT ON FUNCTION trigger_kyc_sale_monitoring() IS 'Automatically triggers KYC monitoring workflow via FastAPI when new sale is created';
COMMENT ON FUNCTION trigger_kyc_sale_update_monitoring() IS 'Triggers KYC re-assessment when significant sale changes occur';
COMMENT ON FUNCTION manual_trigger_kyc_sale_monitoring(UUID) IS 'Manually trigger KYC monitoring workflow for existing sale';
COMMENT ON TRIGGER trigger_sale_kyc_monitoring ON sales IS 'Automatically starts KYC monitoring process for new sales';
COMMENT ON TRIGGER trigger_sale_kyc_update ON sales IS 'Triggers KYC re-assessment for significant sale changes';

-- Log trigger installation
SELECT 'KYC sale monitoring triggers installed successfully' as status;