-- PostgreSQL Triggers for Automatic KYC Workflow
-- Automatically trigger KYC workflow when new customer is added

-- Function to call FastAPI KYC endpoint via HTTP request
CREATE OR REPLACE FUNCTION trigger_kyc_workflow()
RETURNS TRIGGER AS $$
DECLARE
    customer_data jsonb;
    http_request_result http_response;
    api_url text;
    request_payload text;
BEGIN
    -- Only trigger on INSERT of new customers
    IF TG_OP = 'INSERT' THEN
        
        -- Build customer data for API call
        customer_data := jsonb_build_object(
            'customer_id', NEW.id,
            'customer_number', NEW.customer_number,
            'customer_type', NEW.customer_type,
            'first_name', NEW.first_name,
            'last_name', NEW.last_name,
            'email', NEW.email,
            'country', NEW.country,
            'is_pep', COALESCE(NEW.is_pep, false),
            'expected_monthly_volume', NEW.expected_monthly_volume,
            'trading_experience', NEW.trading_experience,
            'kyc_status', NEW.kyc_status,
            'created_at', NEW.created_at
        );
        
        -- Prepare API request payload
        request_payload := jsonb_build_object(
            'trigger_type', 'onboarding',
            'query', format(
                'New customer onboarding required for %s %s (ID: %s, Email: %s, Country: %s, Expected Volume: %s, PEP: %s)',
                COALESCE(NEW.first_name, ''),
                COALESCE(NEW.last_name, NEW.company_name, 'Unknown'),
                NEW.customer_number,
                NEW.email,
                COALESCE(NEW.country, 'Unknown'),
                COALESCE(NEW.expected_monthly_volume::text, 'Not specified'),
                CASE WHEN NEW.is_pep THEN 'Yes' ELSE 'No' END
            ),
            'customer_data', customer_data
        )::text;
        
        -- Set API URL (configurable via environment or default to localhost)
        api_url := COALESCE(
            current_setting('app.api_base_url', true), 
            'http://localhost:8000'
        ) || '/api/agents/kyc';
        
        -- Log the trigger activation
        RAISE NOTICE 'KYC Workflow Trigger: Customer % (%) created, calling API endpoint', 
            NEW.customer_number, NEW.email;
        
        -- Make HTTP POST request to FastAPI KYC endpoint
        BEGIN
            SELECT * INTO http_request_result 
            FROM http_post(
                api_url,
                request_payload,
                'application/json'
            );
            
            -- Log successful API call
            RAISE NOTICE 'KYC API called successfully for customer %: Status %, Response: %', 
                NEW.customer_number, 
                http_request_result.status,
                left(http_request_result.content, 200);
                
            -- Update customer record with workflow trigger info
            UPDATE customers 
            SET 
                workflow_state = 'kyc_triggered',
                workflow_notes = format('KYC workflow triggered at %s via database trigger', NOW()),
                current_workflow_step = 'onboarding_assessment',
                updated_at = NOW()
            WHERE id = NEW.id;
            
        EXCEPTION WHEN OTHERS THEN
            -- Log error but don't fail the customer creation
            RAISE WARNING 'Failed to trigger KYC workflow for customer %: %', 
                NEW.customer_number, SQLERRM;
                
            -- Update customer with error status
            UPDATE customers 
            SET 
                workflow_state = 'kyc_trigger_failed',
                workflow_notes = format('KYC workflow trigger failed at %s: %s', NOW(), SQLERRM),
                updated_at = NOW()
            WHERE id = NEW.id;
        END;
        
        RETURN NEW;
    END IF;
    
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Create trigger that fires AFTER INSERT on customers table
DROP TRIGGER IF EXISTS trigger_customer_kyc_workflow ON customers;

CREATE TRIGGER trigger_customer_kyc_workflow
    AFTER INSERT ON customers
    FOR EACH ROW
    EXECUTE FUNCTION trigger_kyc_workflow();

-- Create trigger for significant customer updates that might require re-assessment
CREATE OR REPLACE FUNCTION trigger_kyc_update_workflow()
RETURNS TRIGGER AS $$
DECLARE
    customer_data jsonb;
    significant_changes text[] := ARRAY[]::text[];
    request_payload text;
    api_url text;
    http_request_result http_response;
BEGIN
    -- Check for significant changes that require KYC re-assessment
    IF OLD.expected_monthly_volume IS DISTINCT FROM NEW.expected_monthly_volume THEN
        significant_changes := array_append(significant_changes, 'expected_monthly_volume');
    END IF;
    
    IF OLD.is_pep IS DISTINCT FROM NEW.is_pep THEN
        significant_changes := array_append(significant_changes, 'pep_status');
    END IF;
    
    IF OLD.country IS DISTINCT FROM NEW.country THEN
        significant_changes := array_append(significant_changes, 'country');
    END IF;
    
    IF OLD.source_of_wealth IS DISTINCT FROM NEW.source_of_wealth THEN
        significant_changes := array_append(significant_changes, 'source_of_wealth');
    END IF;
    
    IF OLD.employment_status IS DISTINCT FROM NEW.employment_status THEN
        significant_changes := array_append(significant_changes, 'employment_status');
    END IF;
    
    -- Only trigger if there are significant changes and customer is active
    IF array_length(significant_changes, 1) > 0 AND NEW.account_status = 'active' THEN
        
        customer_data := jsonb_build_object(
            'customer_id', NEW.id,
            'customer_number', NEW.customer_number,
            'changes', significant_changes,
            'trigger_reason', 'significant_profile_update'
        );
        
        request_payload := jsonb_build_object(
            'trigger_type', 'annual_review',
            'query', format(
                'Customer profile update requires KYC re-assessment for %s %s (ID: %s). Changes: %s',
                COALESCE(NEW.first_name, ''),
                COALESCE(NEW.last_name, NEW.company_name, 'Unknown'),
                NEW.customer_number,
                array_to_string(significant_changes, ', ')
            ),
            'customer_data', customer_data
        )::text;
        
        api_url := COALESCE(
            current_setting('app.api_base_url', true), 
            'http://localhost:8000'
        ) || '/api/agents/kyc';
        
        RAISE NOTICE 'KYC Update Trigger: Customer % profile changed, requires re-assessment', 
            NEW.customer_number;
        
        BEGIN
            SELECT * INTO http_request_result 
            FROM http_post(
                api_url,
                request_payload,
                'application/json'
            );
            
            RAISE NOTICE 'KYC re-assessment triggered for customer %: Status %', 
                NEW.customer_number, http_request_result.status;
                
        EXCEPTION WHEN OTHERS THEN
            RAISE WARNING 'Failed to trigger KYC re-assessment for customer %: %', 
                NEW.customer_number, SQLERRM;
        END;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for customer updates
DROP TRIGGER IF EXISTS trigger_customer_kyc_update ON customers;

CREATE TRIGGER trigger_customer_kyc_update
    AFTER UPDATE ON customers
    FOR EACH ROW
    EXECUTE FUNCTION trigger_kyc_update_workflow();

-- Enable http extension for making HTTP requests (if not already enabled)
-- Note: This requires the http extension to be installed
-- Install with: CREATE EXTENSION IF NOT EXISTS http;

-- Function to safely enable http extension
DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS http;
    RAISE NOTICE 'HTTP extension enabled for KYC workflow triggers';
EXCEPTION WHEN OTHERS THEN
    RAISE WARNING 'Could not enable HTTP extension: %. KYC triggers will fail until http extension is installed.', SQLERRM;
END$$;

-- Create a function to manually trigger KYC workflow for existing customers
CREATE OR REPLACE FUNCTION manual_trigger_kyc_workflow(customer_uuid UUID)
RETURNS jsonb AS $$
DECLARE
    customer_record customers%ROWTYPE;
    result jsonb;
BEGIN
    -- Get customer record
    SELECT * INTO customer_record FROM customers WHERE id = customer_uuid;
    
    IF NOT FOUND THEN
        RETURN jsonb_build_object('success', false, 'error', 'Customer not found');
    END IF;
    
    -- Simulate trigger by calling the trigger function
    PERFORM trigger_kyc_workflow() FROM customers WHERE id = customer_uuid;
    
    RETURN jsonb_build_object(
        'success', true, 
        'customer_id', customer_uuid,
        'customer_number', customer_record.customer_number,
        'message', 'KYC workflow triggered manually'
    );
END;
$$ LANGUAGE plpgsql;

-- Create index for workflow tracking
CREATE INDEX IF NOT EXISTS idx_customers_workflow_state ON customers(workflow_state);
CREATE INDEX IF NOT EXISTS idx_customers_workflow_step ON customers(current_workflow_step);

-- Comments for documentation
COMMENT ON FUNCTION trigger_kyc_workflow() IS 'Automatically triggers KYC workflow via FastAPI when new customer is created';
COMMENT ON FUNCTION trigger_kyc_update_workflow() IS 'Triggers KYC re-assessment when significant customer profile changes occur';
COMMENT ON FUNCTION manual_trigger_kyc_workflow(UUID) IS 'Manually trigger KYC workflow for existing customer';
COMMENT ON TRIGGER trigger_customer_kyc_workflow ON customers IS 'Automatically starts KYC onboarding process for new customers';
COMMENT ON TRIGGER trigger_customer_kyc_update ON customers IS 'Triggers KYC re-assessment for significant profile changes';