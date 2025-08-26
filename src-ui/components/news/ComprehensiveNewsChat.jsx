import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';

const ComprehensiveNewsChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [daysBack, setDaysBack] = useState(2);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your Comprehensive News Analysis agent. 📊

I can help you create professional market intelligence reports on precious metals and financial topics.

Try asking me about:
• "gold market trends"
• "silver price analysis" 
• "precious metals outlook"
• "market volatility report"

What would you like me to analyze today?`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "gold prices",
    "silver market", 
    "precious metals",
    "market volatility",
    "central bank policy",
    "inflation impact"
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
      const response = await fetch(`/api/agents/news?query=${encodeURIComponent(query)}&agent_type=comprehensive&days_back=${daysBack}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        }
      });

      const data = await response.json();

      if (data.success && data.result) {
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatComprehensiveReport(data.result),
          timestamp: new Date()
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        throw new Error(data.error || 'Failed to generate report');
      }
    } catch (error) {
      console.error('Comprehensive news agent error:', error);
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

  const formatComprehensiveReport = (result) => {
    if (!result.report_content) return result.toString();

    let formatted = `📊 **Comprehensive Market Analysis Report**\n\n`;
    formatted += `**Query:** ${result.query || 'Market Analysis'}\n`;
    formatted += `**Analysis Period:** Last ${daysBack} days\n\n`;
    formatted += `---\n\n`;
    formatted += result.report_content;

    if (result.source_articles && result.source_articles.length > 0) {
      formatted += `\n\n📚 **Sources Referenced:**\n`;
      result.source_articles.slice(0, 5).forEach((article, index) => {
        formatted += `${index + 1}. [${article.title}](${article.url}) - ${article.source}\n`;
      });
    }

    if (result.confidence_score) {
      formatted += `\n\n📈 **Analysis Confidence:** ${Math.round(result.confidence_score * 100)}%`;
    }

    return formatted;
  };

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <h2>📊 Comprehensive News Analysis</h2>
        <div className="chat-options">
          <label>
            Analysis Period: 
            <select 
              value={daysBack} 
              onChange={(e) => setDaysBack(Number(e.target.value))}
              className="days-select"
            >
              <option value={1}>1 day</option>
              <option value={2}>2 days</option>
              <option value={7}>1 week</option>
              <option value={14}>2 weeks</option>
              <option value={30}>1 month</option>
            </select>
          </label>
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
          placeholder="Ask for market analysis (e.g., 'gold market trends this week')"
          onSubmit={handleSubmit}
          loading={isLoading}
          suggestions={quickSuggestions}
        />
      </div>
    </div>
  );
};

export default ComprehensiveNewsChat;