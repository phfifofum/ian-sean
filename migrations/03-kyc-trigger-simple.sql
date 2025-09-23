-- Simplified KYC Workflow Trigger for Customer Creation
-- Calls FastAPI endpoint to trigger KYC onboarding workflow

-- Drop existing trigger and function if they exist
DROP TRIGGER IF EXISTS trigger_customer_kyc_workflow ON customers;
DROP FUNCTION IF EXISTS trigger_kyc_workflow();

-- Create trigger function that logs the event and notifies FastAPI via LISTEN/NOTIFY
CREATE OR REPLACE FUNCTION trigger_kyc_workflow()
RETURNS TRIGGER AS $$
DECLARE
    customer_json jsonb;
    notification_payload jsonb;
BEGIN
    -- Only trigger for INSERT operations
    IF TG_OP = 'INSERT' THEN
        
        -- Create JSON payload with customer data
        customer_json := jsonb_build_object(
            'customer_id', NEW.id::text,
            'customer_number', NEW.customer_number,
            'customer_type', NEW.customer_type,
            'first_name', NEW.first_name,
            'last_name', NEW.last_name,
            'email', NEW.email,
            'phone', NEW.phone,
            'address_line1', NEW.address_line1,
            'city', NEW.city,
            'postal_code', NEW.postal_code,
            'country', NEW.country,
            'created_at', NEW.created_at::text,
            'account_status', NEW.account_status,
            'kyc_status', NEW.kyc_status
        );
        
        -- Create notification payload for FastAPI
        notification_payload := jsonb_build_object(
            'trigger_type', 'onboarding',
            'query', format('New customer onboarding for %s (%s). Please initiate comprehensive KYC process including document collection, risk assessment, and compliance screening.',
                            NEW.first_name || ' ' || NEW.last_name, NEW.customer_number),
            'customer_data', customer_json
        );
        
        -- Log the trigger event
        RAISE NOTICE 'KYC Workflow Trigger: Customer % (%) created, notifying FastAPI', 
                     NEW.customer_number, NEW.first_name || ' ' || NEW.last_name;
        
        -- Notify FastAPI via PostgreSQL LISTEN/NOTIFY mechanism
        PERFORM pg_notify('kyc_workflow_trigger', notification_payload::text);
        
        -- Update customer record to indicate trigger fired and notification sent
        UPDATE customers 
        SET 
            workflow_state = 'kyc_trigger_fired',
            workflow_notes = format('KYC workflow trigger fired at %s. Notification sent to FastAPI via pg_notify', NOW()),
            updated_at = NOW()
        WHERE id = NEW.id;
        
        RETURN NEW;
    END IF;
    
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Create trigger that fires AFTER INSERT on customers table
CREATE TRIGGER trigger_customer_kyc_workflow
    AFTER INSERT ON customers
    FOR EACH ROW
    EXECUTE FUNCTION trigger_kyc_workflow();

-- Grant permissions
GRANT EXECUTE ON FUNCTION trigger_kyc_workflow() TO saas_user;

-- Log trigger installation
SELECT 'KYC workflow trigger installed successfully' as status;