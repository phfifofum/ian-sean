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
    console.log('Formatting comprehensive report:', result);
    
    // Handle nested result structure from API
    const report = result.report || result.report_content || result;
    
    if (!report || (typeof report === 'object' && !report.content && !report.sections)) {
      console.warn('No report content found, result structure:', result);
      return `❌ **Error: No report content available**\n\nReceived data structure: ${JSON.stringify(result, null, 2)}`;
    }

    let formatted = `📊 **Comprehensive Market Analysis Report**\n\n`;
    formatted += `**Query:** ${result.query || 'Market Analysis'}\n`;
    formatted += `**Analysis Period:** Last ${daysBack} days\n\n`;
    formatted += `---\n\n`;
    
    // Handle different report content formats
    if (typeof report === 'string') {
      formatted += report;
    } else if (report.content) {
      formatted += report.content;
    } else if (report.sections) {
      // Handle sectioned report format
      report.sections.forEach(section => {
        if (section.title) formatted += `## ${section.title}\n\n`;
        if (section.content) formatted += `${section.content}\n\n`;
      });
    } else {
      formatted += JSON.stringify(report, null, 2);
    }

    // Add sources if available
    const sources = result.source_articles || result.sources || [];
    if (sources && sources.length > 0) {
      formatted += `\n\n📚 **Sources Referenced:**\n`;
      sources.slice(0, 5).forEach((article, index) => {
        const title = article.title || article.headline || 'Untitled';
        const url = article.url || article.link || '#';
        const source = article.source || article.domain || 'Unknown Source';
        formatted += `${index + 1}. [${title}](${url}) - ${source}\n`;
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