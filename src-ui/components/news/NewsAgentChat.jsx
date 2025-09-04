import React, { useState, useEffect, useRef } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';
import { formatNewsResponse } from '../../utils/agentApi';
import rachelImage from '../../assets/female_3.png';

const NewsAgentChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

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
      content: `Hello! I'm Rachel, your Communications Manager. 📰

I specialize in **intelligent news analysis** with enhanced natural language understanding:

**🧠 Smart Query Processing** - Use natural timeframes and filters
**📝 Professional Content Creation** - LinkedIn posts and comprehensive reports  
**⚡ Real-Time Intelligence** - Current market insights with source tracking
**📊 Multi-Format Analysis** - Short form, long form, and detailed research

**✨ New Natural Language Features:**
• **Timeframe queries**: "gold prices last 24 hours", "news from yesterday"
• **Sentiment filtering**: "positive silver news", "negative market sentiment"  
• **Source preferences**: "Tesla earnings from Reuters", "Bloomberg reports on"
• **Smart routing**: I automatically choose the best format for your request

**Try these enhanced queries:**
• "gold prices last week" → Market intelligence with timeframe filtering
• "positive silver news this week" → Sentiment-filtered content creation
• "Tesla earnings from Reuters yesterday" → Source-specific research

Just use natural language - I understand timeframes, sentiment, and sources!`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "gold prices last 24 hours",
    "positive silver news this week", 
    "Tesla earnings from Reuters yesterday",
    "negative market sentiment today",
    "central bank decisions last month",
    "comprehensive report on the past 3 days"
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
          <div className="chat-header-content">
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
            agentImage={message.type === 'assistant' ? rachelImage : null}
            agentName={message.type === 'assistant' ? 'Rachel' : null}
          />
        ))}
        {isLoading && (
          <MessageBubble 
            type="assistant"
            isLoading={true}
            agentImage={rachelImage}
            agentName="Rachel"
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
          placeholder="Try: 'gold prices last 24 hours' or 'positive silver news this week'..."
          onSubmit={handleSubmit}
          loading={isLoading}
          multiline={true}
        />
      </div>

    </div>
  );
};

export default NewsAgentChat;