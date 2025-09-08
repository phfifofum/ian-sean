import React, { useState, useEffect, useRef } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerServiceScenarioModal from './CustomerServiceScenarioModal';
import davidImage from '../../assets/male_2.png';

const OperationsChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const [showTriggersDropdown, setShowTriggersDropdown] = useState(false);
  const [showScenarioModal, setShowScenarioModal] = useState(false);
  const [scenarioType, setScenarioType] = useState(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm David, your Operations Manager. 🔧

**I handle:**
📋 **Customer Service** - Order inquiries, payment verification, account management  
🔄 **Order Processing** - Status updates, shipping coordination, fulfillment tracking
⚖️ **SOP Compliance** - Standard operating procedure validation and quality assurance

**Enhanced features:**
• Real-time order processing with SOP compliance validation
• Automated customer communication with professional templates
• Multi-step workflow coordination across departments
• Complete audit trails for all operational activities

**Try natural language like:**
"Process order #12345 for John Smith" or "Check payment status for recent gold purchase"

**Just describe the operational task - I understand context and customer details!**`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "Process customer order progression inquiry",
    "Verify payment status and send confirmation", 
    "Check delivery address and shipping details",
    "Handle customer service inquiry about recent order",
    "Validate KYC compliance for new customer",
    "Update order status and notify customer",
    "Process bank transfer payment verification",
    "Coordinate shipping and fulfillment timeline"
  ];

  const handleSubmit = async (query) => {
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      const response = await fetch('/api/agents/operations', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          query: query,
          context: {
            trigger_type: "operational_inquiry",
            priority: "standard"
          }
        })
      });

      const data = await response.json();

      if (data.success && data.result) {
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatOperationsResponse(data.result),
          timestamp: new Date()
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        throw new Error(data.error || 'Failed to process request');
      }
    } catch (error) {
      console.error('Operations agent error:', error);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again with a different query or check if the service is available.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const formatOperationsResponse = (result) => {
    console.log('Formatting operations response:', result);
    
    // Handle different response structures
    const response = result.response || result.content || result;
    
    if (!response) {
      console.warn('No response content found, result structure:', result);
      return `❌ **Error: No response content available**\n\nReceived data structure: ${JSON.stringify(result, null, 2)}`;
    }

    let formatted = `🔧 **Operations Response**\n\n`;
    
    // If it's a string response, return it formatted
    if (typeof response === 'string') {
      return `${formatted}${response}`;
    }
    
    // If it's an object with structured data
    if (typeof response === 'object') {
      if (response.summary) {
        formatted += `**Summary:** ${response.summary}\n\n`;
      }
      
      if (response.actions_taken) {
        formatted += `**Actions Taken:**\n`;
        if (Array.isArray(response.actions_taken)) {
          response.actions_taken.forEach(action => {
            formatted += `• ${action}\n`;
          });
        } else {
          formatted += `• ${response.actions_taken}\n`;
        }
        formatted += `\n`;
      }
      
      if (response.next_steps) {
        formatted += `**Next Steps:**\n`;
        if (Array.isArray(response.next_steps)) {
          response.next_steps.forEach(step => {
            formatted += `• ${step}\n`;
          });
        } else {
          formatted += `• ${response.next_steps}\n`;
        }
        formatted += `\n`;
      }
      
      if (response.email_sent) {
        formatted += `**Email Status:** ✅ Email sent successfully\n\n`;
      }
      
      if (response.sop_compliance) {
        formatted += `**SOP Compliance:** ${response.sop_compliance.overall_compliance ? '✅ COMPLIANT' : '❌ NON-COMPLIANT'}\n\n`;
      }
    }
    
    return formatted;
  };

  const handleTriggerSelect = (triggerType) => {
    setShowTriggersDropdown(false);
    // All triggers open the same modal but pre-select different scenario types
    setScenarioType(triggerType);
    setShowScenarioModal(true);
  };

  const handleScenarioSubmitted = (scenarioData) => {
    console.log('🎯 OperationsChat: Scenario submitted:', scenarioData);
    setShowScenarioModal(false);
    
    // Submit the scenario query to the operations agent
    if (scenarioData.query) {
      handleSubmit(scenarioData.query);
    }
  };

  return (
    <div className="agent-chat-container">
      <div className="messages-container">
        {messages.map(message => (
          <MessageBubble 
            key={message.id}
            type={message.type}
            content={message.content}
            timestamp={message.timestamp}
            agentImage={message.type === 'assistant' ? davidImage : null}
            agentName={message.type === 'assistant' ? 'David' : null}
          />
        ))}
        {isLoading && (
          <MessageBubble 
            type="assistant"
            isLoading={true}
            agentImage={davidImage}
            agentName="David"
          />
        )}
        <div ref={messagesEndRef} />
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
          placeholder="Try: 'Process order for Emma Thompson' or 'Verify payment for recent gold purchase'..."
          onSubmit={handleSubmit}
          loading={isLoading}
          multiline={true}
        />
        
        {/* Triggers button below input, positioned on the left - matching KYC style */}
        <div style={{ display: 'flex', justifyContent: 'flex-start', marginTop: '12px', position: 'relative' }}>
          <div style={{ position: 'relative', display: 'inline-block' }}>
            <button 
              className="triggers-dropdown-btn"
              onClick={() => setShowTriggersDropdown(!showTriggersDropdown)}
              disabled={isLoading}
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
                gap: '8px',
                opacity: isLoading ? '0.6' : '1'
              }}
              onMouseOver={(e) => !isLoading && (e.target.style.backgroundColor = '#7a0c31')}
              onMouseOut={(e) => !isLoading && (e.target.style.backgroundColor = '#990F3D')}
            >
              Triggers ▲
            </button>
            
            {showTriggersDropdown && (
              <div 
                style={{
                  position: 'absolute',
                  bottom: '100%',
                  left: '0',
                  backgroundColor: 'white',
                  border: '1px solid #e2e8f0',
                  borderRadius: '8px',
                  boxShadow: '0 4px 12px rgba(0,0,0,0.1)',
                  zIndex: 9999,
                  minWidth: '280px',
                  marginBottom: '4px'
                }}
              >
                <div 
                  onClick={() => handleTriggerSelect('order_inquiry')}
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
                  + Order Inquiry
                </div>
                <div 
                  onClick={() => handleTriggerSelect('payment_issue')}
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
                  + Payment Issue
                </div>
                <div 
                  onClick={() => handleTriggerSelect('delivery_problem')}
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
                  + Delivery Problem
                </div>
                <div 
                  onClick={() => handleTriggerSelect('account_support')}
                  style={{
                    padding: '12px 16px',
                    cursor: 'pointer',
                    fontSize: '0.9rem',
                    transition: 'background-color 0.2s'
                  }}
                  onMouseOver={(e) => e.target.style.backgroundColor = '#f8f9fa'}
                  onMouseOut={(e) => e.target.style.backgroundColor = 'white'}
                >
                  + Account Support
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Customer Service Scenario Modal */}
      <CustomerServiceScenarioModal
        isOpen={showScenarioModal}
        onClose={() => setShowScenarioModal(false)}
        onScenarioSubmitted={handleScenarioSubmitted}
        initialScenarioType={scenarioType}
      />


    </div>
  );
};

export default OperationsChat;