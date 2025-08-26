import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerRegistrationModal from './CustomerRegistrationModal';

const ComplianceQueryChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showCustomerModal, setShowCustomerModal] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your KYC & Compliance Assistant. ⚖️

I can help with both **compliance questions** and **customer onboarding**:

**📋 Compliance Guidance:**
• **Customer Due Diligence (CDD)** procedures
• **Enhanced Due Diligence (EDD)** requirements  
• **AML/CTF** regulations and compliance
• **PEP screening** and sanctions checks
• **Risk assessment** methodologies
• **Regulatory reporting** requirements
• **Record keeping** obligations
• **Policy interpretation** and implementation

**👤 Customer Onboarding:**
• Process new customer applications
• Document collection and verification
• KYC verification and risk assessment
• Compliance approval workflows

Just type your question or provide customer details, and I'll route it appropriately!`,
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

  const formatComplianceResponse = (result) => {
    console.log('📝 KYC: formatComplianceResponse called with:', JSON.stringify(result, null, 2));
    
    if (!result.compliance_response) {
      console.warn('⚠️ KYC: No compliance_response in result, returning raw result');
      return result.toString();
    }

    const compliance = result.compliance_response;
    console.log('📋 KYC: Compliance data extracted:', JSON.stringify(compliance, null, 2));
    
    let formatted = `⚖️ **Compliance Guidance**\n\n`;
    
    // Handle the response text directly (our backend returns a single response string)
    if (compliance.response) {
      formatted += compliance.response + '\n\n';
    } else if (compliance.primary_answer) {
      formatted += `**Answer:**\n${compliance.primary_answer}\n\n`;
    }

    if (compliance.key_requirements && compliance.key_requirements.length > 0) {
      formatted += `📋 **Key Requirements:**\n`;
      compliance.key_requirements.forEach((req, index) => {
        formatted += `${index + 1}. ${req}\n`;
      });
      formatted += `\n`;
    }

    if (compliance.practical_steps && compliance.practical_steps.length > 0) {
      formatted += `✅ **Implementation Steps:**\n`;
      compliance.practical_steps.forEach((step, index) => {
        formatted += `${index + 1}. ${step}\n`;
      });
      formatted += `\n`;
    }

    if (compliance.applicable_thresholds && Object.keys(compliance.applicable_thresholds).length > 0) {
      formatted += `💰 **Applicable Thresholds:**\n`;
      Object.entries(compliance.applicable_thresholds).forEach(([key, value]) => {
        formatted += `• ${key.replace(/_/g, ' ')}: ${value}\n`;
      });
      formatted += `\n`;
    }

    // Handle references from our backend
    if (compliance.references && compliance.references.length > 0) {
      formatted += `📚 **References:** Found ${compliance.references.length} relevant sources\n\n`;
    } else if (result.search_results && result.search_results.elasticsearch_results) {
      const searchCount = result.search_results.elasticsearch_results.length;
      if (searchCount > 0) {
        formatted += `📚 **Knowledge Base Results:** Found ${searchCount} relevant policy documents\n\n`;
      }
    }

    if (compliance.confidence_score) {
      formatted += `📊 **Confidence Score:** ${Math.round(compliance.confidence_score * 100)}%`;
    }

    console.log('✨ KYC: Formatted response:', formatted);
    return formatted;
  };

  const handleCustomerCreated = (customerData) => {
    console.log('✅ Customer created successfully:', customerData);
    
    // Add success message to chat
    const successMessage = {
      id: Date.now(),
      type: 'assistant',
      content: `✅ **Customer Created Successfully!**

**Customer Details:**
• **Name:** ${customerData.name}
• **Email:** ${customerData.email}
• **Customer ID:** ${customerData.customer_number || customerData.customer_id}
• **KYC Workflow:** ${customerData.workflow_triggered ? 'Automatically triggered' : 'Manual trigger required'}

The customer has been added to the database and the KYC onboarding workflow has been initiated. You can now ask questions about this customer or process additional KYC requests.`,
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