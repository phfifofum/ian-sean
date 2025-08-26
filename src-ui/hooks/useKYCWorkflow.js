import { useState, useCallback } from 'react';

export const useKYCWorkflow = () => {
  const [currentCustomer, setCurrentCustomer] = useState(null);
  const [workflowStatus, setWorkflowStatus] = useState('pending');
  const [workflowResults, setWorkflowResults] = useState([]);
  const [isProcessing, setIsProcessing] = useState(false);

  const createCustomer = useCallback(async (customerData) => {
    setIsProcessing(true);
    try {
      const response = await fetch('/api/customers/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(customerData)
      });

      if (!response.ok) {
        throw new Error(`Failed to create customer: ${response.statusText}`);
      }

      const result = await response.json();
      
      if (result.success) {
        setCurrentCustomer(result.customer);
        setWorkflowStatus('created');
        return { success: true, customer: result.customer };
      } else {
        throw new Error(result.error || 'Failed to create customer');
      }
    } catch (error) {
      console.error('Customer creation error:', error);
      return { success: false, error: error.message };
    } finally {
      setIsProcessing(false);
    }
  }, []);

  const runKYCWorkflow = useCallback(async (triggerType, userQuery, customerData = null) => {
    setIsProcessing(true);
    try {
      const response = await fetch('/api/agents/kyc', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          request_type: triggerType,
          user_query: userQuery,
          customer_id: customerData?.customer_number || currentCustomer?.customer_number,
          customer_data: customerData || currentCustomer || {}
        })
      });

      if (!response.ok) {
        throw new Error(`KYC workflow failed: ${response.statusText}`);
      }

      const result = await response.json();
      
      if (result.success) {
        setWorkflowResults(prev => [...prev, result.result]);
        setWorkflowStatus(result.result.workflow_status || 'processing');
        return { success: true, result: result.result };
      } else {
        throw new Error(result.error || 'KYC workflow failed');
      }
    } catch (error) {
      console.error('KYC workflow error:', error);
      return { success: false, error: error.message };
    } finally {
      setIsProcessing(false);
    }
  }, [currentCustomer]);

  const resetWorkflow = useCallback(() => {
    setCurrentCustomer(null);
    setWorkflowStatus('pending');
    setWorkflowResults([]);
    setIsProcessing(false);
  }, []);

  const updateCustomer = useCallback((updatedData) => {
    setCurrentCustomer(prev => prev ? { ...prev, ...updatedData } : updatedData);
  }, []);

  return {
    currentCustomer,
    workflowStatus,
    workflowResults,
    isProcessing,
    createCustomer,
    runKYCWorkflow,
    resetWorkflow,
    updateCustomer
  };
};