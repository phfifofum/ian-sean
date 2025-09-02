import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerRegistrationModal from '../CustomerRegistrationModal';

const CustomerOnboardingChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showCustomerModal, setShowCustomerModal] = useState(false);
  const [currentCustomer, setCurrentCustomer] = useState(null);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your Customer Onboarding Assistant. 👤

I help guide customers through the complete KYC onboarding process, including:

🔍 **Document Collection & Verification**
• Identity documents (passport, driving license)
• Proof of address verification
• Source of funds documentation

⚖️ **Compliance Screening**
• PEP (Politically Exposed Person) checks
• Sanctions screening
• Adverse media searches

📊 **Risk Assessment**
• Customer risk profiling
• Transaction monitoring setup
• Ongoing due diligence requirements

**To get started:**
1. Create a new customer profile, or
2. Ask me about the onboarding process
3. Get guidance on specific KYC requirements

How can I help you today?`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "create new customer",
    "onboarding process overview", 
    "document requirements",
    "risk assessment process",
    "PEP screening",
    "compliance checklist"
  ];

  const handleSubmit = async (query) => {
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);

    // Handle special commands
    if (query.toLowerCase().includes('create') && query.toLowerCase().includes('customer')) {
      const responseMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `I'll help you create a new customer profile. Let me open the registration form for you.

Please fill out the customer information, and I'll guide you through the complete KYC onboarding workflow once the profile is created.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, responseMessage]);
      setShowCustomerModal(true);
      return;
    }

    setIsLoading(true);

    try {
      // If we have a current customer, include their data
      const customerData = currentCustomer || {};
      
      const response = await fetch('/api/agents/kyc', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          request_type: 'onboarding',
          user_query: query,
          customer_data: customerData
        })
      });

      const data = await response.json();

      if (data.success && data.result) {
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatOnboardingResponse(data.result),
          timestamp: new Date()
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        throw new Error(data.error || 'Failed to process onboarding request');
      }
    } catch (error) {
      console.error('Customer onboarding agent error:', error);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again or create a customer profile first if you haven't already.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCustomerCreated = (customerData) => {
    setCurrentCustomer(customerData);
    setShowCustomerModal(false);
    
    const welcomeMessage = {
      id: Date.now(),
      type: 'assistant',
      content: `✅ **Customer Profile Created Successfully!**

**Customer:** ${customerData.first_name} ${customerData.last_name}
**Email:** ${customerData.email}
**Risk Level:** ${customerData.risk_assessment || 'To be assessed'}

Now I can help you with the complete KYC onboarding process for this customer. 

**Next Steps:**
1. Document verification process
2. Compliance screening (PEP, sanctions)  
3. Risk assessment completion
4. Account approval workflow

What would you like to do next for this customer's onboarding?`,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, welcomeMessage]);
  };

  const formatOnboardingResponse = (result) => {
    let formatted = `👤 **Customer Onboarding Update**\n\n`;
    
    if (result.workflow_status) {
      formatted += `**Status:** ${result.workflow_status}\n\n`;
    }

    if (result.assessment_result) {
      formatted += `📊 **Assessment Results:**\n`;
      Object.entries(result.assessment_result).forEach(([key, value]) => {
        formatted += `• ${key.replace(/_/g, ' ')}: ${value}\n`;
      });
      formatted += `\n`;
    }

    if (result.sumsub_verification) {
      formatted += `🔍 **Document Verification:**\n`;
      Object.entries(result.sumsub_verification).forEach(([key, value]) => {
        formatted += `• ${key.replace(/_/g, ' ')}: ${value}\n`;
      });
      formatted += `\n`;
    }

    if (result.risk_evaluation) {
      formatted += `⚖️ **Risk Assessment:**\n`;
      Object.entries(result.risk_evaluation).forEach(([key, value]) => {
        formatted += `• ${key.replace(/_/g, ' ')}: ${value}\n`;
      });
      formatted += `\n`;
    }

    if (result.final_result) {
      formatted += `**Final Result:** ${result.final_result}\n`;
    }

    return formatted;
  };

  return (
    <>
      <div className="agent-chat-container">
        <div className="chat-header">
          <h2>👤 Customer Onboarding Assistant</h2>
          <div className="header-actions">
            <button 
              className="create-customer-btn"
              onClick={() => setShowCustomerModal(true)}
              disabled={isLoading}
            >
              ➕ Create New Customer
            </button>
            {currentCustomer && (
              <span className="current-customer">
                Current: {currentCustomer.first_name} {currentCustomer.last_name}
              </span>
            )}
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
                className="suggestion-button"
                onClick={() => handleSubmit(suggestion)}
                disabled={isLoading}
              >
                {suggestion}
              </button>
            ))}
          </div>
          
          <InputField 
            placeholder={currentCustomer 
              ? "Ask me about this customer's onboarding process..."
              : "Ask me about onboarding or create a new customer profile..."
            }
            onSubmit={handleSubmit}
            loading={isLoading}
            suggestions={quickSuggestions}
            multiline={true}
          />
        </div>
      </div>

      {showCustomerModal && (
        <CustomerRegistrationModal
          onClose={() => setShowCustomerModal(false)}
          onCustomerCreated={handleCustomerCreated}
        />
      )}
    </>
  );
};

export default CustomerOnboardingChat;