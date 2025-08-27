import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerRegistrationModal from './CustomerRegistrationModal';
import { formatKYCResponse } from '../../utils/agentApi';

const ComplianceQueryChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showCustomerModal, setShowCustomerModal] = useState(false);
  const [showTriggersDropdown, setShowTriggersDropdown] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm Monica, your Compliance Manager. ⚖️

I specialize in three core areas of compliance management:

**🔍 Compliance Co-pilot**
**📊 KYC & Transaction Monitoring** 
**📋 Regulatory Filing**

I can help with:
• Customer identity verification and risk assessment
• Real-time transaction surveillance and monitoring
• Suspicious Activity Report (SAR) preparation
• Enhanced Due Diligence for high-risk customers
• AML/CTF compliance and regulatory reporting
• Document collection, validation, and audit trails

I also assist staff with compliance questions about law, policy, or SOPs.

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


  const handleTriggerSelect = (triggerType) => {
    setShowTriggersDropdown(false);
    
    switch (triggerType) {
      case 'new-customer':
        setShowCustomerModal(true);
        break;
      case 'transaction':
        // Add transaction trigger logic here
        console.log('Transaction trigger selected');
        break;
      case 'investigation':
        // Add investigation trigger logic here
        console.log('Investigation trigger selected');
        break;
      case 'annual-review':
        // Add annual review trigger logic here
        console.log('Annual review trigger selected');
        break;
      default:
        break;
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
          <div style={{ position: 'relative', display: 'inline-block' }}>
            <button 
              className="triggers-dropdown-btn"
              onClick={() => setShowTriggersDropdown(!showTriggersDropdown)}
              style={{
                backgroundColor: '#990F3D',
                color: 'white',
                border: 'none',
                padding: '12px 20px',
                borderRadius: '8px',
                cursor: 'pointer',
                fontSize: '0.9rem',
                fontWeight: '600',
                transition: 'all 0.3s ease',
                display: 'flex',
                alignItems: 'center',
                gap: '8px'
              }}
              onMouseOver={(e) => e.target.style.backgroundColor = '#7a0c31'}
              onMouseOut={(e) => e.target.style.backgroundColor = '#990F3D'}
            >
              Triggers ▼
            </button>
            
            {showTriggersDropdown && (
              <div 
                style={{
                  position: 'absolute',
                  top: '100%',
                  left: '0',
                  backgroundColor: 'white',
                  border: '1px solid #e2e8f0',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                  zIndex: 1000,
                  minWidth: '200px',
                  marginTop: '4px'
                }}
              >
                <div 
                  onClick={() => handleTriggerSelect('new-customer')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    borderBottom: '1px solid #f1f5f9',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + New Customer
                </div>
                <div 
                  onClick={() => handleTriggerSelect('transaction')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    borderBottom: '1px solid #f1f5f9',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Transaction
                </div>
                <div 
                  onClick={() => handleTriggerSelect('investigation')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    borderBottom: '1px solid #f1f5f9',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Investigation
                </div>
                <div 
                  onClick={() => handleTriggerSelect('annual-review')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Annual Review
                </div>
              </div>
            )}
          </div>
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