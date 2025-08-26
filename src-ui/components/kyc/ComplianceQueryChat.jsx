import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';

const ComplianceQueryChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your KYC Compliance Assistant. ⚖️

I can help answer your compliance questions and provide regulatory guidance on:

• **Customer Due Diligence (CDD)** procedures
• **Enhanced Due Diligence (EDD)** requirements  
• **AML/CTF** regulations and compliance
• **PEP screening** and sanctions checks
• **Risk assessment** methodologies
• **Regulatory reporting** requirements
• **Record keeping** obligations
• **Policy interpretation** and implementation

I have access to our comprehensive compliance knowledge base with up-to-date regulations, internal policies, and best practices.

What compliance question can I help you with today?`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "customer due diligence requirements",
    "PEP screening procedures", 
    "enhanced due diligence thresholds",
    "suspicious activity reporting",
    "record keeping obligations",
    "sanctions screening process"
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
        request_type: 'query',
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

      if (data.success && data.compliance_response) {
        console.log('✅ KYC: Success response received, formatting compliance response');
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatComplianceResponse(data),
          timestamp: new Date()
        };
        console.log('🤖 KYC: Adding assistant message:', assistantMessage);
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ KYC: Invalid response structure:', data);
        throw new Error(data.error || 'Failed to get compliance guidance - invalid response structure');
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

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <h2>⚖️ KYC Compliance Assistant</h2>
        <p className="chat-description">Get expert guidance on compliance questions and regulatory requirements</p>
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
          placeholder="Ask me any compliance question (e.g., 'What are the CDD requirements for high-risk customers?')"
          onSubmit={handleSubmit}
          loading={isLoading}
          suggestions={quickSuggestions}
          multiline={true}
        />
      </div>
    </div>
  );
};

export default ComplianceQueryChat;