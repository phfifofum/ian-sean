import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import { formatNewsResponse } from '../../utils/agentApi';

const NewsAgentChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showAgentDropdown, setShowAgentDropdown] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState('comprehensive_news_agent');

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm Nova, your News Intelligence Agent. 📰

I specialize in comprehensive news analysis and content generation across multiple formats:

**🔍 Comprehensive News Research**
**📝 LinkedIn Long-Form Content**  
**⚡ Short-Form Summaries**
**📊 Daily Content Analysis**

I can help with:
• In-depth research on precious metals, market trends, and financial news
• Professional LinkedIn articles with detailed analysis and insights
• Quick news summaries and market updates
• Daily automated content collection and processing
• Multi-source news analysis with clickable references
• Trend analysis and market intelligence reporting

Select an agent type or just ask me about any news topic - I'll route to the best specialist for your needs!`,
      timestamp: new Date()
    }]);
  }, []);

  const agentOptions = [
    { value: 'comprehensive_news_agent', label: '🔍 Comprehensive Research', description: 'Deep analysis with multiple sources' },
    { value: 'linkedin_long_form_agent', label: '📝 LinkedIn Long-Form', description: 'Professional articles and insights' },
    { value: 'short_form_agent', label: '⚡ Short-Form Content', description: 'Quick summaries and updates' },
    { value: 'daily_crawl_agent', label: '📊 Daily Processing', description: 'Automated content collection' }
  ];

  const quickSuggestions = [
    "Latest gold price trends and market analysis",
    "Generate LinkedIn article about precious metals investing",
    "Quick summary of today's financial news",
    "Comprehensive research on silver market outlook",
    "Daily precious metals market intelligence",
    "Central bank gold purchasing trends analysis"
  ];

  const handleSubmit = async (query) => {
    console.log('🚀 News Agent Chat: handleSubmit called with query:', query);
    
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    console.log('👤 News: Adding user message to chat:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    console.log('⏳ News: Loading state set to true');

    try {
      // API call to news agent endpoint
      const apiUrl = 'http://localhost:8000/api/agents/news';
      const requestBody = {
        agent_type: selectedAgent,
        request_type: 'research_query', // Let backend determine specific routing
        user_query: query,
        search_options: {
          include_analysis: true,
          include_references: true,
          max_results: 10
        }
      };
      
      console.log('🌐 News: Making API call to:', apiUrl);
      console.log('📤 News: Request payload:', JSON.stringify(requestBody, null, 2));
      console.log('🤖 News: Selected agent:', selectedAgent);
      
      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody)
      });

      console.log('📥 News: Response status:', response.status, response.statusText);
      console.log('📥 News: Response headers:', Object.fromEntries(response.headers.entries()));

      const data = await response.json();
      console.log('📊 News: Full response data:', JSON.stringify(data, null, 2));

      if (data.success) {
        console.log('✅ News: Success response received, formatting response');
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatNewsResponse(data),
          timestamp: new Date()
        };
        console.log('🤖 News: Adding assistant response:', assistantMessage);
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ News: API returned error:', data.error);
        const errorMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: `❌ **Processing Error**

I encountered an issue while processing your request: ${data.error}

Please try again with a different query or check if the news service is available.`,
          timestamp: new Date()
        };
        console.log('🚨 News: Adding error message:', errorMessage);
        setMessages(prev => [...prev, errorMessage]);
      }
    } catch (error) {
      console.error('🔥 News: Request failed with error:', error);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',  
        content: `🔥 **Connection Error**

Failed to connect to the news agent service. Please check:

• Backend server is running on http://localhost:8000
• News agent endpoint is available at /api/agents/news
• Network connectivity is working

**Error details**: ${error.message}

Please try again once the service is available.`,
        timestamp: new Date()
      };
      console.log('🚨 News: Adding connection error message:', errorMessage);
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
      console.log('✅ News: Loading state set to false');
    }
  };

  const AgentSelector = () => (
    <div className="agent-selector">
      <label className="agent-selector-label">Select News Agent:</label>
      <div className="agent-dropdown-container">
        <button 
          className="agent-dropdown-trigger"
          onClick={() => setShowAgentDropdown(!showAgentDropdown)}
        >
          {agentOptions.find(opt => opt.value === selectedAgent)?.label || selectedAgent}
          <span className="dropdown-arrow">▼</span>
        </button>
        
        {showAgentDropdown && (
          <div className="agent-dropdown-menu">
            {agentOptions.map(option => (
              <div
                key={option.value}
                className={`agent-dropdown-item ${selectedAgent === option.value ? 'selected' : ''}`}
                onClick={() => {
                  setSelectedAgent(option.value);
                  setShowAgentDropdown(false);
                }}
              >
                <div className="agent-option-label">{option.label}</div>
                <div className="agent-option-description">{option.description}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>📰 News Intelligence Agent</h2>
        <p>Comprehensive news research, analysis, and content generation</p>
        <AgentSelector />
      </div>

      <div className="chat-messages">
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}
        {isLoading && (
          <MessageBubble 
            message={{
              id: 'loading',
              type: 'assistant',
              content: `🔄 Processing your request with ${agentOptions.find(opt => opt.value === selectedAgent)?.label}...

This may take a moment as I search through multiple news sources and perform comprehensive analysis.`,
              timestamp: new Date()
            }}
          />
        )}
      </div>

      <div className="chat-input">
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
          onSubmit={handleSubmit}
          isLoading={isLoading}
          placeholder="Ask about news, request analysis, or generate content..."
        />
      </div>

      <style jsx>{`
        .agent-selector {
          margin-bottom: 15px;
          padding: 10px;
          background: #f8f9fa;
          border-radius: 6px;
          border: 1px solid #e9ecef;
        }

        .agent-selector-label {
          display: block;
          font-weight: 600;
          margin-bottom: 8px;
          color: #495057;
          font-size: 0.9em;
        }

        .agent-dropdown-container {
          position: relative;
        }

        .agent-dropdown-trigger {
          width: 100%;
          padding: 8px 12px;
          background: white;
          border: 1px solid #ced4da;
          border-radius: 4px;
          cursor: pointer;
          display: flex;
          justify-content: space-between;
          align-items: center;
          font-size: 0.9em;
        }

        .agent-dropdown-trigger:hover {
          border-color: #80bdff;
          background-color: #f8f9fa;
        }

        .dropdown-arrow {
          font-size: 0.8em;
          color: #6c757d;
        }

        .agent-dropdown-menu {
          position: absolute;
          top: 100%;
          left: 0;
          right: 0;
          background: white;
          border: 1px solid #ced4da;
          border-radius: 4px;
          box-shadow: 0 2px 4px rgba(0,0,0,0.1);
          z-index: 1000;
          max-height: 300px;
          overflow-y: auto;
        }

        .agent-dropdown-item {
          padding: 10px 12px;
          cursor: pointer;
          border-bottom: 1px solid #f8f9fa;
        }

        .agent-dropdown-item:hover {
          background-color: #f8f9fa;
        }

        .agent-dropdown-item.selected {
          background-color: #e3f2fd;
          border-left: 3px solid #2196f3;
        }

        .agent-option-label {
          font-weight: 600;
          margin-bottom: 2px;
        }

        .agent-option-description {
          font-size: 0.85em;
          color: #6c757d;
        }

        .quick-suggestions {
          display: flex;
          flex-wrap: wrap;
          gap: 8px;
          margin-bottom: 15px;
        }

        .suggestion-button {
          padding: 6px 12px;
          background: #f8f9fa;
          border: 1px solid #dee2e6;
          border-radius: 15px;
          font-size: 0.85em;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .suggestion-button:hover:not(:disabled) {
          background: #e9ecef;
          border-color: #adb5bd;
        }

        .suggestion-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .chat-header h2 {
          margin: 0 0 5px 0;
          color: #2c3e50;
        }

        .chat-header p {
          margin: 0 0 15px 0;
          color: #6c757d;
          font-size: 0.9em;
        }
      `}</style>
    </div>
  );
};

export default NewsAgentChat;