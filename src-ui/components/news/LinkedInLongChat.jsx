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
      content: `I create long-form LinkedIn posts that challenge conventional thinking in financial services.

I can write posts about:
• Market analysis and economic trends
• Investment strategies and portfolio insights  
• Industry commentary and predictions
• Financial policy and regulatory changes

Posts are written in a direct, conversational style with data-driven insights and complete source citations.

What financial topic would you like me to analyze?`,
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
    console.log('🚀 LinkedIn Long: handleSubmit called with query:', query);
    
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: query,
      timestamp: new Date()
    };

    console.log('👤 LinkedIn Long: Adding user message to chat:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    console.log('⏳ LinkedIn Long: Loading state set to true');

    try {
      const apiUrl = `/api/agents/news?query=${encodeURIComponent(query)}&agent_type=linkedin_long&days_back=${daysBack}&style=${style}`;
      console.log('🌐 LinkedIn Long: Making API call to:', apiUrl);
      
      const response = await fetch(apiUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        }
      });

      console.log('📥 LinkedIn Long: Response status:', response.status, response.statusText);
      console.log('📥 LinkedIn Long: Response headers:', Object.fromEntries(response.headers.entries()));

      const data = await response.json();
      console.log('📊 LinkedIn Long: Full response data:', JSON.stringify(data, null, 2));

      if (data.success && data.result) {
        console.log('✅ LinkedIn Long: Success response received, formatting article');
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatLinkedInArticle(data.result),
          timestamp: new Date()
        };
        console.log('🤖 LinkedIn Long: Adding assistant message:', assistantMessage);
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        console.error('❌ LinkedIn Long: Invalid response structure:', data);
        throw new Error(data.error || 'Failed to generate LinkedIn article - invalid response structure');
      }
    } catch (error) {
      console.error('💥 LinkedIn Long: Article generation error:', error);
      console.error('💥 LinkedIn Long: Error stack:', error.stack);
      const errorMessage = {
        id: Date.now() + 1,
        type: 'assistant',
        content: `❌ Sorry, I encountered an error: ${error.message}

Please try again with a different topic or check if the service is available.`,
        timestamp: new Date()
      };
      console.log('⚠️ LinkedIn Long: Adding error message:', errorMessage);
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
      console.log('✅ LinkedIn Long: Loading state set to false');
    }
  };

  const formatLinkedInArticle = (result) => {
    console.log('📝 LinkedIn Long: formatLinkedInArticle called with result type:', typeof result);
    console.log('📝 LinkedIn Long: Result keys:', Object.keys(result));
    console.log('📝 LinkedIn Long: Full result structure:', JSON.stringify(result, null, 2));
    
    if (!result) {
      console.warn('⚠️ LinkedIn Long: No result data, returning generic message');
      return 'No article content received from the backend.';
    }

    // Handle different response structures
    let articleContent = result.article_content || result.content || result.article || result.text;
    
    console.log('📝 LinkedIn Long: Article content found:', !!articleContent);
    console.log('📝 LinkedIn Long: Sections found:', !!result.sections, 'Count:', result.sections?.length);
    
    if (!articleContent) {
      console.warn('⚠️ LinkedIn Long: No article content found in result, available keys:', Object.keys(result));
      return `📄 **LinkedIn Article Generated**\n\nResult: ${JSON.stringify(result, null, 2)}`;
    }

    console.log('✨ LinkedIn Long: Found article content, formatting response');
    
    let formatted = `📄 **Your LinkedIn Long Form Post is Ready!**\n\n`;
    
    if (result.title) {
      formatted += `**Title:** "${result.title}"\n\n`;
    }
    
    formatted += `---\n\n`;
    formatted += articleContent;
    formatted += `\n\n---\n\n`;
    
    formatted += `📊 **Article Analytics:**\n`;
    formatted += `• Word Count: ${result.word_count || 'N/A'} words\n`;
    formatted += `• Reading Time: ${result.reading_time || 'N/A'} minutes\n`;
    formatted += `• Style: ${result.style || style}\n`;
    formatted += `• Articles Analyzed: ${result.articles_analyzed || result.source_articles || 'N/A'}\n`;
    
    // Add source URLs if available
    if (result.sources && result.sources.length > 0) {
      formatted += `• Source URLs: ${result.sources.length} articles\n`;
    }
    
    formatted += `\n`;

    if (result.key_topics && result.key_topics.length > 0) {
      formatted += `🎯 **Key Topics:** ${result.key_topics.join(', ')}\n\n`;
    }

    if (result.target_keywords && result.target_keywords.length > 0) {
      formatted += `🔍 **SEO Keywords:** ${result.target_keywords.join(', ')}\n\n`;
    }

    // Add source URLs section
    if (result.source_articles && result.source_articles.length > 0) {
      formatted += `📚 **Source Articles:**\n`;
      result.source_articles.forEach((article, index) => {
        const title = article.title || `Article ${index + 1}`;
        const url = article.url || '#';
        formatted += `${index + 1}. [${title}](${url})\n`;
      });
      formatted += `\n`;
    }

    // Replace Article Structure with Source URLs
    if (result.sources && result.sources.length > 0) {
      formatted += `📚 **Source URLs:**\n`;
      result.sources.forEach((source, index) => {
        // Create clickable URLs from domain names
        const url = source.startsWith('http') ? source : `https://${source}`;
        formatted += `${index + 1}. [${source}](${url})\n`;
      });
      formatted += `\n`;
    }


    console.log('✨ LinkedIn Long: Formatted article response:', formatted.substring(0, 200) + '...');
    return formatted;
  };

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <h2>📄 LinkedIn Long Form Posts</h2>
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