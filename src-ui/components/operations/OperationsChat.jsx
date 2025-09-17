import React, { useState, useEffect, useRef } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import CustomerServiceScenarioModal from './CustomerServiceScenarioModal';
import OperationsWorkflowDemo from './OperationsWorkflowDemo';
import AIPrioritizationDemo from './AIPrioritizationDemo';
import davidImage from '../../assets/male_2.png';

const OperationsChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const [showTriggersDropdown, setShowTriggersDropdown] = useState(false);
  const [showScenarioModal, setShowScenarioModal] = useState(false);
  const [scenarioType, setScenarioType] = useState(null);
  const [showOperationsDemo, setShowOperationsDemo] = useState(false);
  const [showLogisticsDemo, setShowLogisticsDemo] = useState(false);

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
      
      // Log what we actually received
      console.log('📦 OperationsChat: Graph state contains:', Object.keys(data));
      if (data.files && data.files['emails.json']) {
        console.log('📧 OperationsChat: Found emails in files.emails.json');
      }

      // Now we expect the raw graph state directly
      if (data && (data.messages || data.todos || data.files)) {
        console.log('✅ OperationsChat: Processing graph state response');
        console.log('🔧 OperationsChat: Graph data keys:', Object.keys(data));
        
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatOperationsResponse(data),  // Pass entire graph state
          timestamp: new Date()
        };
        console.log('💬 OperationsChat: Adding assistant message to state');
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ OperationsChat: API returned unexpected format:', data);
        throw new Error('Invalid response format from operations agent');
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
    
    // Create a copy of data with messages truncated individually, keep everything else as-is
    const displayData = JSON.parse(JSON.stringify(data)); // deep copy
    if (displayData.messages && Array.isArray(displayData.messages)) {
      displayData.messages = displayData.messages.map((msg, index) => {
        if (typeof msg === 'object' && msg !== null) {
          const truncatedMsg = { ...msg };
          // Truncate content if it exists and is too long
          if (truncatedMsg.content) {
            if (typeof truncatedMsg.content === 'string' && truncatedMsg.content.length > 200) {
              truncatedMsg.content = truncatedMsg.content.substring(0, 200) + '...';
            } else if (Array.isArray(truncatedMsg.content)) {
              // Handle tool calls array
              truncatedMsg.content = truncatedMsg.content.map(item => {
                if (typeof item === 'object' && item.text && item.text.length > 100) {
                  return { ...item, text: item.text.substring(0, 100) + '...' };
                }
                return item;
              });
            }
          }
          return { 
            [`${index + 1}_${truncatedMsg.type || 'message'}`]: truncatedMsg 
          };
        }
        return { [`${index + 1}_message`]: typeof msg === 'string' ? msg.substring(0, 100) + '...' : msg };
      });
    }
    
    let formatted = `## 🔧 Operations Graph State\n\n`;
    
    // Show message flow with full final summary
    if (data.messages && Array.isArray(data.messages)) {
      formatted += `### 💬 Message Flow (${data.messages.length} total)\n`;
      data.messages.forEach((msg, index) => {
        const msgType = msg.type || 'unknown';
        const typeEmoji = msgType === 'human' ? '👤' : 
                         msgType === 'ai' ? '🤖' : 
                         msgType === 'tool' ? '🔧' : '❓';
        let preview = '';
        const isLastAiMessage = msgType === 'ai' && index === data.messages.length - 1;
        
        if (msg.content) {
          if (typeof msg.content === 'string') {
            // Show full content for the final AI message (summary), truncate others
            preview = isLastAiMessage ? msg.content : 
                     (msg.content.length > 80 ? msg.content.substring(0, 80) + '...' : msg.content);
          } else if (Array.isArray(msg.content)) {
            const firstText = msg.content.find(item => item.text);
            if (firstText) {
              preview = isLastAiMessage ? firstText.text : 
                       (firstText.text.length > 80 ? firstText.text.substring(0, 80) + '...' : firstText.text);
            } else {
              preview = '[tool calls]';
            }
          }
        }
        formatted += `${index + 1}. ${typeEmoji} **${msgType.toUpperCase()}** - ${preview}\n`;
      });
      formatted += '\n';
    }
    
    // Show todos section nicely formatted if exists
    if (displayData.todos && Array.isArray(displayData.todos)) {
      formatted += `### ✅ Todo Progress\n`;
      displayData.todos.forEach((todo, index) => {
        const statusEmoji = todo.status === 'completed' ? '✅' : 
                           todo.status === 'in_progress' ? '🔄' : '⏳';
        formatted += `${index + 1}. ${statusEmoji} **${todo.status.toUpperCase()}** - ${todo.content}\n`;
      });
      formatted += '\n';
    }
    
    // Show files section with email content preview if exists
    if (displayData.files && Object.keys(displayData.files).length > 0) {
      formatted += `### 📁 Files Created\n`;
      Object.keys(displayData.files).forEach(filename => {
        formatted += `#### 📄 **${filename}**\n`;
        
        if (filename === 'emails.json' && displayData.files[filename]) {
          try {
            const emailData = JSON.parse(displayData.files[filename]);
            console.log('📧 Parsing emails.json:', emailData);
            
            if (emailData.emails && Array.isArray(emailData.emails)) {
              emailData.emails.forEach((email, index) => {
                formatted += `\n**Email ${index + 1}:**\n`;
                formatted += `- 📧 **To:** ${email.recipient || email.to}\n`;
                formatted += `- 📋 **Subject:** ${email.subject}\n`;
                formatted += `- ⏰ **Sent:** ${email.timestamp}\n`;
                formatted += `- 🆔 **Message ID:** ${email.message_id}\n`;
                if (email.orders_referenced && email.orders_referenced.length > 0) {
                  formatted += `- 📦 **Orders:** ${email.orders_referenced.join(', ')}\n`;
                }
                if (email.content) {
                  const preview = email.content.length > 500 ? email.content.substring(0, 500) + '...' : email.content;
                  formatted += `- 📝 **Content Preview:** ${preview.replace(/\n/g, ' ')}\n`;
                } else {
                  formatted += `- ❌ **Content:** Not available\n`;
                  console.log('📧 Email object keys:', Object.keys(email));
                  console.log('📧 Email content field:', email.content);
                }
                formatted += '\n';
              });
            } else {
              // Handle case where emails.json might have a different structure
              console.log('📧 emails.json structure:', Object.keys(emailData));
              formatted += `\n📧 **Email Details:**\n`;
              Object.keys(emailData).forEach(key => {
                if (key !== 'emails') {
                  formatted += `- **${key}:** ${emailData[key]}\n`;
                }
              });
              formatted += '\n';
            }
          } catch (e) {
            console.error('📧 Error parsing emails.json:', e);
            formatted += `\n📧 **Raw email file content:**\n`;
            formatted += `\`\`\`\n${displayData.files[filename]}\n\`\`\`\n\n`;
          }
        } else {
          formatted += `\n(Non-email file)\n\n`;
        }
      });
    }
    
    console.log('🎨 OperationsChat: Final formatted response length:', formatted.length);
    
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
        
        {/* Triggers and Demo buttons below input, positioned on the left - matching KYC style */}
        <div style={{ display: 'flex', justifyContent: 'flex-start', marginTop: '12px', position: 'relative', gap: '12px' }}>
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
          
          {/* Demo Button */}
          <button
            onClick={() => setShowOperationsDemo(true)}
            disabled={isLoading}
            style={{
              backgroundColor: '#059669',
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
            onMouseOver={(e) => !isLoading && (e.target.style.backgroundColor = '#047857')}
            onMouseOut={(e) => !isLoading && (e.target.style.backgroundColor = '#059669')}
          >
            Demo
          </button>

          {/* Logistics Demo Button */}
          <button
            onClick={() => setShowLogisticsDemo(true)}
            disabled={isLoading}
            style={{
              backgroundColor: '#FF6B35',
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
            onMouseOver={(e) => !isLoading && (e.target.style.backgroundColor = '#E55A2B')}
            onMouseOut={(e) => !isLoading && (e.target.style.backgroundColor = '#FF6B35')}
          >
            Logistics Demo
          </button>
        </div>
      </div>

      {/* Customer Service Scenario Modal */}
      <CustomerServiceScenarioModal
        isOpen={showScenarioModal}
        onClose={() => setShowScenarioModal(false)}
        onScenarioSubmitted={handleScenarioSubmitted}
        initialScenarioType={scenarioType}
      />

      {/* Operations Workflow Demo */}
      <OperationsWorkflowDemo
        isOpen={showOperationsDemo}
        onClose={() => setShowOperationsDemo(false)}
      />

      {/* AI Prioritization Logistics Demo */}
      <AIPrioritizationDemo
        isOpen={showLogisticsDemo}
        onClose={() => setShowLogisticsDemo(false)}
      />

    </div>
  );
};

export default OperationsChat;