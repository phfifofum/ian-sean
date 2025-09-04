import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const MessageBubble = ({ type, content, timestamp, isLoading, agentImage, agentName }) => {
  const formatTimestamp = (timestamp) => {
    if (!timestamp) return '';
    return new Date(timestamp).toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const makeUrlsClickable = (text) => {
    // Convert plain URLs to markdown links
    const urlRegex = /(https?:\/\/[^\s]+)/g;
    return text.replace(urlRegex, '[$1]($1)');
  };

  if (isLoading && type === 'assistant') {
    return (
      <div className="message-bubble assistant-message loading">
        <div className="message-header">
          <span className="sender">
            {agentImage ? (
              <>
                <img 
                  src={agentImage} 
                  alt={agentName || 'AI Assistant'} 
                  className="message-profile-pic"
                />
                {agentName || 'AI Assistant'}
              </>
            ) : (
              '🤖 AI Assistant'
            )}
          </span>
        </div>
        <div className="message-content">
          <div className="typing-indicator">
            <span></span>
            <span></span>
            <span></span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={`message-bubble ${type}-message`}>
      <div className="message-header">
        <span className="sender">
          {type === 'user' ? (
            '👤 You'
          ) : agentImage ? (
            <>
              <img 
                src={agentImage} 
                alt={agentName || 'AI Assistant'} 
                className="message-profile-pic"
              />
              {agentName || 'AI Assistant'}
            </>
          ) : (
            '🤖 AI Assistant'
          )}
        </span>
        {timestamp && (
          <span className="timestamp">{formatTimestamp(timestamp)}</span>
        )}
      </div>
      <div className="message-content">
        {typeof content === 'string' ? (
          <div className="markdown-content">
            <ReactMarkdown 
              remarkPlugins={[remarkGfm]}
              components={{
                a: ({node, ...props}) => <a {...props} target="_blank" rel="noopener noreferrer" />
              }}
            >
              {makeUrlsClickable(content.replace(/• /g, '\n- '))}
            </ReactMarkdown>
          </div>
        ) : (
          content
        )}
      </div>
    </div>
  );
};

export default MessageBubble;