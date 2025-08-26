import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';

const LinkedInLongChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [daysBack, setDaysBack] = useState(14);
  const [style, setStyle] = useState('professional');

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your LinkedIn Long-Form Article agent. 📄

I create comprehensive LinkedIn articles (1000-3000 words) that establish thought leadership in financial services.

I can help you write articles about:
• Market analysis and predictions
• Investment strategies
• Economic trends and insights
• Industry expertise pieces

Each article includes:
📝 Professional structure with sections
💡 Expert insights and analysis
📊 Data-driven conclusions
🔗 Source citations and references
🎯 SEO optimization for LinkedIn

What topic would you like me to write a comprehensive article about?`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "precious metals investment strategy",
    "gold market 2024 outlook", 
    "inflation hedging techniques",
    "central bank monetary policy",
    "portfolio diversification",
    "economic uncertainty planning"
  ];

  const styleOptions = [
    { value: 'professional', label: '👔 Professional' },
    { value: 'thought-leadership', label: '🧠 Thought Leadership' },
    { value: 'educational', label: '🎓 Educational' },
    { value: 'analytical', label: '📊 Analytical' }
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
      const response = await fetch(`/api/agents/news?query=${encodeURIComponent(query)}&agent_type=linkedin_long&days_back=${daysBack}&style=${style}`, {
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
          content: formatLinkedInArticle(data.result),
          timestamp: new Date()
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        throw new Error(data.error || 'Failed to generate LinkedIn article');
      }
    } catch (error) {
      console.error('LinkedIn long agent error:', error);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again with a different topic or check if the service is available.`,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const formatLinkedInArticle = (result) => {
    if (!result.article_content) return result.toString();

    let formatted = `📄 **Your LinkedIn Article is Ready!**\n\n`;
    
    if (result.title) {
      formatted += `**Title:** "${result.title}"\n\n`;
    }
    
    formatted += `---\n\n`;
    formatted += result.article_content;
    formatted += `\n\n---\n\n`;
    
    formatted += `📊 **Article Analytics:**\n`;
    formatted += `• Word Count: ${result.word_count || 'N/A'} words\n`;
    formatted += `• Reading Time: ${result.reading_time || 'N/A'} minutes\n`;
    formatted += `• Style: ${result.style || style}\n`;
    formatted += `• SEO Score: ${result.seo_score || 'N/A'}/100\n\n`;

    if (result.key_topics && result.key_topics.length > 0) {
      formatted += `🎯 **Key Topics:** ${result.key_topics.join(', ')}\n\n`;
    }

    if (result.target_keywords && result.target_keywords.length > 0) {
      formatted += `🔍 **SEO Keywords:** ${result.target_keywords.join(', ')}\n\n`;
    }

    if (result.sections && result.sections.length > 0) {
      formatted += `📋 **Article Structure:**\n`;
      result.sections.forEach((section, index) => {
        formatted += `${index + 1}. ${section}\n`;
      });
      formatted += `\n`;
    }

    if (result.source_articles && result.source_articles.length > 0) {
      formatted += `📚 **Sources Referenced:**\n`;
      result.source_articles.slice(0, 5).forEach((article, index) => {
        formatted += `${index + 1}. [${article.title}](${article.url})\n`;
      });
    }

    return formatted;
  };

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <h2>📄 LinkedIn Long-Form Articles</h2>
        <div className="chat-options">
          <label>
            Research Period: 
            <select 
              value={daysBack} 
              onChange={(e) => setDaysBack(Number(e.target.value))}
              className="days-select"
            >
              <option value={7}>1 week</option>
              <option value={14}>2 weeks</option>
              <option value={30}>1 month</option>
              <option value={90}>3 months</option>
            </select>
          </label>
          
          <label>
            Article Style: 
            <select 
              value={style} 
              onChange={(e) => setStyle(e.target.value)}
              className="style-select"
            >
              {styleOptions.map(option => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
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
          placeholder="What topic should I write a comprehensive article about?"
          onSubmit={handleSubmit}
          loading={isLoading}
          suggestions={quickSuggestions}
          multiline={true}
        />
      </div>
    </div>
  );
};

export default LinkedInLongChat;