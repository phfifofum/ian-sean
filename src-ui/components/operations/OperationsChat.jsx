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
    console.log('🚀 OperationsChat: Starting handleSubmit with query:', query);
    
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    console.log('💬 OperationsChat: Adding user message to state:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);

    try {
      console.log('🌐 OperationsChat: Making API request to /api/agents/operations');
      const requestBody = {
        query: query,
        context: {
          trigger_type: "operational_inquiry",
          priority: "standard"
        }
      };
      console.log('📤 OperationsChat: Request body:', JSON.stringify(requestBody, null, 2));
      
      const response = await fetch('/api/agents/operations', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestBody)
      });

      console.log('📡 OperationsChat: Response status:', response.status, response.statusText);
      
      const data = await response.json();
      console.log('📥 OperationsChat: Raw response data:');
      console.log('📥 OperationsChat: Data keys:', Object.keys(data));
      console.log('📥 OperationsChat: Full response:', JSON.stringify(data, null, 2));
      
      // Log specific email-related data
      if (data.communications_sent) {
        console.log('📧 OperationsChat: Found communications_sent:', data.communications_sent);
      } else {
        console.log('❌ OperationsChat: No communications_sent in response');
      }
      
      if (data.correspondence_log) {
        console.log('📝 OperationsChat: Found correspondence_log:', data.correspondence_log);
      } else {
        console.log('❌ OperationsChat: No correspondence_log in response');
      }
      
      // Check graph_state for email data
      if (data.graph_state) {
        console.log('🔍 OperationsChat: Graph state keys:', Object.keys(data.graph_state));
        if (data.graph_state.communications_sent) {
          console.log('📧 OperationsChat: Found emails in graph_state.communications_sent:', data.graph_state.communications_sent);
        }
      }

      if (data.success && data.result) {
        console.log('✅ OperationsChat: Processing successful response');
        console.log('🔧 OperationsChat: Result data:', JSON.stringify(data.result, null, 2));
        
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatOperationsResponse(data),  // Pass entire response, not just result
          timestamp: new Date()
        };
        console.log('💬 OperationsChat: Adding assistant message to state');
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ OperationsChat: API returned error:', data.error || 'Unknown error');
        throw new Error(data.error || 'Failed to process request');
      }
    } catch (error) {
      console.error('💥 OperationsChat: Error in handleSubmit:', error);
      console.error('💥 OperationsChat: Error stack:', error.stack);
      
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again with a different query or check if the service is available.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      console.log('🏁 OperationsChat: Request completed, setting loading to false');
      setIsLoading(false);
    }
  };

  const formatOperationsResponse = (data) => {
    console.log('🎨 OperationsChat: formatOperationsResponse called with:', typeof data);
    console.log('🎨 OperationsChat: Data keys:', Object.keys(data));
    console.log('🎨 OperationsChat: Full data structure:', JSON.stringify(data, null, 2));
    
    let formatted = `🔧 **Operations Response**\n\n`;
    
    // Main response content
    const result = data.result || {};
    if (result.response) {
      formatted += `**Main Response:**\n${result.response}\n\n`;
    }
    
    // Display ALL key-value pairs from the response (similar to KYC agent)
    formatted += `<details>\n<summary><strong>📊 Click to view complete data →</strong></summary>\n\n`;
    
    // Process each top-level key
    Object.keys(data).forEach(key => {
      if (['success', 'query'].includes(key)) return; // Skip basic fields
      
      const value = data[key];
      formatted += `**${key}:**\n`;
      
      if (typeof value === 'string') {
        formatted += `${value}\n\n`;
      } else if (Array.isArray(value)) {
        if (value.length === 0) {
          formatted += `(empty array)\n\n`;
        } else {
          value.forEach((item, index) => {
            formatted += `  ${index + 1}. ${typeof item === 'object' ? JSON.stringify(item, null, 2) : item}\n`;
          });
          formatted += `\n`;
        }
      } else if (typeof value === 'object' && value !== null) {
        formatted += `\`\`\`json\n${JSON.stringify(value, null, 2)}\n\`\`\`\n\n`;
      } else {
        formatted += `${value}\n\n`;
      }
    });
    
    // Special handling for DeepAgents files
    if (data.deepagents_files && Object.keys(data.deepagents_files).length > 0) {
      formatted += `📁 **DeepAgents Files:**\n`;
      Object.keys(data.deepagents_files).forEach(filename => {
        const content = data.deepagents_files[filename];
        formatted += `**${filename}:**\n`;
        formatted += `\`\`\`\n${content}\n\`\`\`\n\n`;
      });
    }
    
    formatted += `\n</details>\n\n`;
    
    // Show workflow status
    if (result.workflow_status) {
      formatted += `**Workflow Status:** ${result.workflow_status.toUpperCase()}\n\n`;
    }
    
    console.log('🎨 OperationsChat: Final formatted response length:', formatted.length);
    console.log('🎨 OperationsChat: Final formatted response preview:', formatted.substring(0, 300) + '...');
    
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