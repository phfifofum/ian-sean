import React from 'react';
import ReactMarkdown from 'react-markdown';

const MessageBubble = ({ type, content, timestamp, isLoading }) => {
  const formatTimestamp = (timestamp) => {
    if (!timestamp) return '';
    return new Date(timestamp).toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  if (isLoading && type === 'assistant') {
    return (
      <div className="message-bubble assistant-message loading">
        <div className="message-header">
          <span className="sender">🤖 AI Assistant</span>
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
          {type === 'user' ? '👤 You' : '🤖 AI Assistant'}
        </span>
        {timestamp && (
          <span className="timestamp">{formatTimestamp(timestamp)}</span>
        )}
      </div>
      <div className="message-content">
        {typeof content === 'string' ? (
          <div className="markdown-content">
            <ReactMarkdown>
              {content.replace(/• /g, '\n- ')}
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