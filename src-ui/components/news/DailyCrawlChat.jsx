import React, { useState, useEffect } from 'react';
import MessageBubble from '../shared/MessageBubble';

const DailyCrawlChat = () => {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    // Welcome message
    setMessages([{
      id: 1,
      type: 'assistant',
      content: `Hello! I'm your Daily Crawl agent. 🚀

I execute the daily news data acquisition job to collect the latest precious metals and financial news from multiple sources.

Ready to run today's crawl? Click the button below to start!`,
      timestamp: new Date()
    }]);
  }, []);

  const handleRunDailyCrawl = async () => {
    setIsLoading(true);
    
    const userMessage = {
      id: messages.length + 1,
      type: 'user',
      content: 'Run Daily Crawl',
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMessage]);
    
    try {
      const response = await fetch('/api/crawl/daily', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          urls: [] // Empty array for default crawl
        }),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      
      const assistantMessage = {
        id: messages.length + 2,
        type: 'assistant',
        content: `✅ Daily crawl completed successfully!

📊 **Results:**
• Status: ${data.status || 'completed'}
• Sources processed: ${data.sources?.join(', ') || 'N/A'}
• Additional URLs: ${data.additional_urls || 0}
• Timestamp: ${data.timestamp || 'N/A'}

**Sources crawled:**
${data.sources ? data.sources.map(source => `• ${source}`).join('\n') : '• No sources listed'}

The latest news has been processed and is ready for analysis.`,
        timestamp: new Date()
      };
      
      setMessages(prev => [...prev, assistantMessage]);
      
    } catch (error) {
      console.error('Daily crawl error:', error);
      const errorMessage = {
        id: messages.length + 2,
        type: 'assistant',
        content: `❌ Daily crawl failed: ${error.message}

Please try again or check the system logs for more details.`,
        timestamp: new Date()
      };
      
      setMessages(prev => [...prev, errorMessage]);
    }
    
    setIsLoading(false);
  };

  return (
    <div className="chat-container">
      <div className="messages-container">
        {messages.map(message => (
          <MessageBubble key={message.id} message={message} />
        ))}
        
        {isLoading && (
          <MessageBubble 
            message={{
              id: 'loading',
              type: 'assistant',
              content: '🔄 Running daily crawl... Please wait while I collect the latest news.',
              timestamp: new Date()
            }} 
          />
        )}
      </div>
      
      <div className="input-container">
        <button
          className="crawl-button"
          onClick={handleRunDailyCrawl}
          disabled={isLoading}
        >
          {isLoading ? '🔄 Running Crawl...' : '🚀 Run Daily Crawl'}
        </button>
      </div>
      
      <style jsx>{`
        .chat-container {
          height: 100%;
          display: flex;
          flex-direction: column;
        }
        
        .messages-container {
          flex: 1;
          overflow-y: auto;
          padding: 20px;
        }
        
        .input-container {
          padding: 20px;
          border-top: 1px solid #e5e7eb;
        }
        
        .crawl-button {
          width: 100%;
          padding: 15px 25px;
          background: linear-gradient(135deg, #ff6b35 0%, #f7931e 100%);
          color: white;
          border: none;
          border-radius: 8px;
          font-size: 16px;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        
        .crawl-button:hover:not(:disabled) {
          background: linear-gradient(135deg, #e55a2b 0%, #e08218 100%);
          transform: translateY(-2px);
          box-shadow: 0 8px 20px rgba(255, 107, 53, 0.3);
        }
        
        .crawl-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
          transform: none;
        }
      `}</style>
    </div>
  );
};

export default DailyCrawlChat;