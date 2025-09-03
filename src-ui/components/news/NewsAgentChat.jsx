import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import { formatNewsResponse } from '../../utils/agentApi';

const NewsAgentChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm Rachel, your Communications Manager. 📰

I specialize in comprehensive news analysis and content generation across multiple formats:

**🔍 Market Intelligence & Research**
**📝 Professional Content Creation**  
**⚡ Quick News Analysis**
**📊 Daily Market Monitoring**

I can help with:
• In-depth research on precious metals, market trends, and financial news
• Professional LinkedIn articles with detailed analysis and insights
• Quick news summaries and market updates
• Daily automated content collection and processing
• Multi-source news analysis with clickable references
• Trend analysis and market intelligence reporting

Just ask me about any news topic or request - I'll automatically route to the best specialist for your needs!`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "Give me a short form tweet on the latest news item",
    "Give me a long form tweet on an in depth article", 
    "Start news crawler",
    "Comprehensive report on the past 3 days of market news"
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
      // API call to news agent endpoint - simple query only
      const apiUrl = 'http://localhost:8000/api/agents/news';
      const requestBody = {
        query: query  // Master supervisor will analyze and route everything
      };
      
      console.log('🌐 News: Making API call to:', apiUrl);
      console.log('📤 News: Request payload:', JSON.stringify(requestBody, null, 2));
      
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


  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <div className="header-with-button">
          <div>
            <h2>📰 News Intelligence Agent</h2>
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
          placeholder="Enter prompt here......"
          onSubmit={handleSubmit}
          loading={isLoading}
          multiline={true}
        />
      </div>

    </div>
  );
};

export default NewsAgentChat;