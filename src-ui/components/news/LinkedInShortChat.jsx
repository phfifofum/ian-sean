import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';
import InputField from '../shared/InputField';

const LinkedInShortChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [daysBack, setDaysBack] = useState(7);
  const [style, setStyle] = useState('professional');

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your LinkedIn Short-Form Content agent. 📱

I create engaging LinkedIn posts under 300 characters that drive professional engagement.

I can help you create posts about:
• Market trends and analysis
• Investment insights
• Financial news updates
• Industry developments

Each post includes:
✨ Engaging content with emojis
🔗 Relevant hashtags
📊 Character count optimization
🎯 Target audience insights

What topic would you like me to create a LinkedIn post about?`,
      timestamp: new Date()
    }]);
  }, []);

  const quickSuggestions = [
    "gold prices today",
    "silver investment", 
    "market volatility",
    "inflation hedge",
    "precious metals",
    "economic outlook"
  ];

  const styleOptions = [
    { value: 'professional', label: '👔 Professional' },
    { value: 'casual', label: '😊 Casual' },
    { value: 'engaging', label: '🚀 Engaging' }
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
      const response = await fetch(`/api/agents/news?query=${encodeURIComponent(query)}&agent_type=linkedin_short&days_back=${daysBack}&style=${style}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        }
      });

      const data = await response.json();

      if (data.success && data.result) {
        console.log('✅ LinkedIn Short: Full response received:', data.result);
        console.log('✅ LinkedIn Short: Post content length:', data.result.post_content?.length);
        console.log('✅ LinkedIn Short: Character count from backend:', data.result.character_count);
        console.log('✅ LinkedIn Short: Full post content (start):', data.result.post_content?.substring(0, 100));
        console.log('✅ LinkedIn Short: Full post content (end):', data.result.post_content?.substring(-100));
        console.log('✅ LinkedIn Short: Contains "Read more here"?', data.result.post_content?.includes('Read more here'));
        console.log('✅ LinkedIn Short: Contains full URL?', data.result.post_content?.includes('https://'));
        
        // Log full content in chunks to avoid console truncation
        if (data.result.post_content) {
          const content = data.result.post_content;
          console.log('=== FULL POST CONTENT (Part 1) ===', content.substring(0, 200));
          console.log('=== FULL POST CONTENT (Part 2) ===', content.substring(200, 400));
          console.log('=== FULL POST CONTENT (Part 3) ===', content.substring(400));
        }
        
        const assistantMessage = {
          id: Date.now() + 1,
          type: 'assistant',
          content: formatLinkedInPost(data.result),
          timestamp: new Date()
        };
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        throw new Error(data.error || 'Failed to generate LinkedIn post');
      }
    } catch (error) {
      console.error('LinkedIn short agent error:', error);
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

  const formatLinkedInPost = (result) => {
    if (!result.post_content) return result.toString();

    let formatted = `📱 **Your LinkedIn Post is Ready!**\n\n`;
    formatted += `---\n\n`;
    
    // Clean up the post content for display
    let postContent = result.post_content;
    // Remove quotes if present
    if (postContent.startsWith('"') && postContent.endsWith('"')) {
      postContent = postContent.slice(1, -1);
    }
    // Convert hashtag# format to proper hashtags
    postContent = postContent.replace(/hashtag#/g, '#');
    
    formatted += `${postContent}\n\n`;
    formatted += `---\n\n`;
    
    formatted += `📊 **Post Analytics:**\n`;
    formatted += `• Character Count: ${result.character_count || 'N/A'}/300\n`;
    formatted += `• Style: ${result.style || style}\n`;
    formatted += `• Engagement Score: ${result.engagement_score || 'N/A'}/10\n\n`;

    if (result.hashtags && result.hashtags.length > 0) {
      formatted += `🏷️ **Hashtags:** ${result.hashtags.join(' ')}\n\n`;
    }

    if (result.target_audience && result.target_audience.length > 0) {
      formatted += `🎯 **Target Audience:** ${result.target_audience.join(', ')}\n\n`;
    }

    if (result.best_posting_times && result.best_posting_times.length > 0) {
      formatted += `⏰ **Best Posting Times:** ${result.best_posting_times.join(', ')}\n\n`;
    }

    if (result.source_article) {
      formatted += `📚 **Source:** [${result.source_article.title}](${result.source_article.url})\n`;
    }

    return formatted;
  };

  return (
    <div className="agent-chat-container">
      <div className="chat-header">
        <h2>📱 LinkedIn Short-Form Posts</h2>
        <div className="chat-options">
          <label>
            Content Period: 
            <select 
              value={daysBack} 
              onChange={(e) => setDaysBack(Number(e.target.value))}
              className="days-select"
            >
              <option value={1}>1 day</option>
              <option value={7}>1 week</option>
              <option value={14}>2 weeks</option>
              <option value={30}>1 month</option>
            </select>
          </label>
          
          <label>
            Style: 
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
          placeholder="What topic should I create a LinkedIn post about?"
          onSubmit={handleSubmit}
          loading={isLoading}
          suggestions={quickSuggestions}
        />
      </div>
    </div>
  );
};

export default LinkedInShortChat;