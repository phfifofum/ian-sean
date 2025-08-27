import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerRegistrationModal from './CustomerRegistrationModal';
import { formatKYCResponse } from '../../utils/agentApi';

const ComplianceQueryChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showCustomerModal, setShowCustomerModal] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm Monica, your Compliance Manager. ⚖️

I specialize in three core areas of compliance management:

**🔍 KYC & Due Diligence:**
• Customer identity verification and risk assessment
• Enhanced Due Diligence (EDD) for high-risk customers
• PEP screening and sanctions checks
• Document collection and validation
• Risk categorization and profiling

**📊 Transaction Monitoring:**
• Real-time transaction surveillance
• Suspicious activity pattern detection
• AML/CTF compliance monitoring
• Trade verification and validation
• Automated alert generation

**📋 Regulatory Filing:**
• Suspicious Activity Report (SAR) preparation
• Regulatory compliance reporting
• Record keeping and documentation
• Policy interpretation and implementation
• Audit trail maintenance

Just ask me about any compliance matter or provide customer details for processing!`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "customer due diligence requirements",
    "PEP screening procedures", 
    "enhanced due diligence thresholds",
    "Process customer: John Smith, john@example.com, onboarding",
    "suspicious activity reporting",
    "What are AML requirements for new customers?"
  ];

  const handleSubmit = async (query) => {
    console.log('🚀 KYC ComplianceQueryChat: handleSubmit called with query:', query);
    
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    console.log('👤 KYC: Adding user message to chat:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    console.log('⏳ KYC: Loading state set to true');

    try {
      // Updated API call to use full backend URL
      const apiUrl = 'http://localhost:8000/api/agents/kyc';
      const requestBody = {
        request_type: 'query', // Let backend master supervisor determine routing
        user_query: query,
        customer_data: {}
      };
      
      console.log('🌐 KYC: Making API call to:', apiUrl);
      console.log('📤 KYC: Request payload:', JSON.stringify(requestBody, null, 2));
      
      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody)
      });

      console.log('📥 KYC: Response status:', response.status, response.statusText);
      console.log('📥 KYC: Response headers:', Object.fromEntries(response.headers.entries()));

      const data = await response.json();
      console.log('📊 KYC: Full response data:', JSON.stringify(data, null, 2));

      if (data.success) {
        console.log('✅ KYC: Success response received, formatting response');
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatKYCResponse(data),
          timestamp: new Date()
        };
        console.log('🤖 KYC: Adding assistant message:', assistantMessage);
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ KYC: Invalid response structure:', data);
        throw new Error(data.error || 'Failed to process KYC request - invalid response structure');
      }
    } catch (error) {
      console.error('💥 KYC: Compliance query agent error:', error);
      console.error('💥 KYC: Error stack:', error.stack);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again with a different question or check if the compliance service is available.`,
        timestamp: new Date()
      };
      console.log('⚠️ KYC: Adding error message:', errorMessage);
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
      console.log('✅ KYC: Loading state set to false');
    }
  };


  const handleCustomerCreated = (customerData) => {
    console.log('✅ Customer created successfully:', customerData);
    
    // Create comprehensive success message with processing details
    const successMessage = {
      id: Date.now(),
      type: 'assistant',
      content: `🎉 **Customer Successfully Created & Processed!**

📋 **Customer Profile:**
• **Name:** ${customerData.name}
• **Email:** ${customerData.email}
• **Customer ID:** ${customerData.customer_number || customerData.customer_id || 'Assigned'}

🔄 **KYC Workflow Status:**
• **Status:** ${customerData.workflow_status === 'completed' ? '✅ Completed (100%)' : '🔄 In Progress'}
• **Progress:** ${customerData.progress_percentage || 0}%
• **Assigned to:** ${customerData.assigned_supervisor || 'KYC Team'}

🎯 **Generated Data Processed:**
• **Employer:** ${customerData.generated_data?.employer || 'Not specified'}
• **Income Range:** ${customerData.generated_data?.income_range || 'Not specified'}
• **PEP Status:** ${customerData.generated_data?.pep_status ? '⚠️ Yes (Enhanced Due Diligence Required)' : '✅ No'}
• **Trading Experience:** ${customerData.generated_data?.trading_experience || 'Standard'}
• **Preferred Metals:** ${customerData.generated_data?.preferred_metals ? customerData.generated_data.preferred_metals.join(', ') : 'None specified'}
• **Monthly Volume:** ${customerData.generated_data?.monthly_volume ? `£${customerData.generated_data.monthly_volume.toLocaleString()}` : 'Not specified'}

📧 **Customer Communications:**
${customerData.correspondence_log && customerData.correspondence_log.length > 0 
  ? customerData.correspondence_log.map(email => 
      `• **Email Sent:** "${email.subject}"
  **To:** ${email.to}
  **Content:** ${email.content || 'Document request for KYC verification'}
  **Status:** ✅ ${email.status || 'Sent'} at ${new Date(email.timestamp).toLocaleString()}
  **Awaiting:** Customer document upload response`
    ).join('\n\n')
  : '• No correspondence yet'}

📋 **Next Steps:**
${customerData.next_steps && customerData.next_steps.length > 0 
  ? customerData.next_steps.map(step => `• ${step}`).join('\n')
  : '• Customer profile created in database\n• KYC verification workflow initiated\n• Awaiting customer document submission'}

**System Integration Complete:** The customer has been added to our database with full KYC data, workflow automation is active, and compliance processes have been initiated. An email has been sent to the customer requesting required documents.

*Ready for your next compliance question or customer processing request!*`,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, successMessage]);
  };

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <div className="header-with-button">
          <div>
            <h2>⚖️ KYC & Compliance</h2>
          </div>
          <button 
            className="add-customer-btn"
            onClick={() => setShowCustomerModal(true)}
            style={{
              backgroundColor: '#990F3D',
              color: 'white',
              border: 'none',
              padding: '12px 20px',
              borderRadius: '8px',
              cursor: 'pointer',
              fontSize: '0.9rem',
              fontWeight: '600',
              transition: 'all 0.3s ease'
            }}
            onMouseOver={(e) => e.target.style.backgroundColor = '#7a0c31'}
            onMouseOut={(e) => e.target.style.backgroundColor = '#990F3D'}
          >
            + Add New Customer
          </button>
        </div>
      </div>
      
      <div className="messages-container">
        {messages.map(message => (
          <MessageBubble 
            key={message.id}
            type={message.type}
            content={message.content}
            timestamp={message.timestamp}
          />
        ))}
        {isLoading && (
          <MessageBubble 
            type="assistant"
            isLoading={true}
          />
        )}
      </div>
      
      <div className="chat-input-section">
        <div className="quick-suggestions">
          {quickSuggestions.map((suggestion, index) => (
            <button
              key={index}
              className="suggestion-pill"
              onClick={() => handleSubmit(suggestion)}
              disabled={isLoading}
            >
              {suggestion}
            </button>
          ))}
        </div>
        
        <InputField 
          placeholder="Ask me any compliance question or provide customer details for processing (e.g., 'What are the CDD requirements for high-risk customers?' or 'Process customer John Smith onboarding')"
          onSubmit={handleSubmit}
          loading={isLoading}
          multiline={true}
        />
      </div>
      
      {/* Customer Registration Modal */}
      <CustomerRegistrationModal
        isOpen={showCustomerModal}
        onClose={() => setShowCustomerModal(false)}
        onCustomerCreated={handleCustomerCreated}
      />
    </div>
  );
};

export default ComplianceQueryChat;