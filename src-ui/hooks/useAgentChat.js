import { useState, useCallback } from 'react';

export const useAgentChat = (initialMessages = []) => {
  const [messages, setMessages] = useState(initialMessages);
  const [isLoading, setIsLoading] = useState(false);

  const addMessage = useCallback((message) => {
    setMessages(prev => [...prev, {
      ...message,
      id: message.id || Date.now(),
      timestamp: message.timestamp || new Date()
    }]);
  }, []);

  const addUserMessage = useCallback((content) => {
    const userMessage = {
      id: Date.now(),
      type: 'user',
      content,
      timestamp: new Date()
    };
    addMessage(userMessage);
    return userMessage;
  }, [addMessage]);

  const addAssistantMessage = useCallback((content) => {
    const assistantMessage = {
      id: Date.now() + 1,
      type: 'assistant',
      content,
      timestamp: new Date()
    };
    addMessage(assistantMessage);
    return assistantMessage;
  }, [addMessage]);

  const addErrorMessage = useCallback((error) => {
    const errorMessage = {
      id: Date.now() + 1,
      type: 'assistant',
      content: `❌ Sorry, I encountered an error: ${error.message}

Please try again or contact support if the issue persists.`,
      timestamp: new Date()
    };
    addMessage(errorMessage);
    return errorMessage;
  }, [addMessage]);

  const clearMessages = useCallback(() => {
    setMessages([]);
  }, []);

  const setLoadingState = useCallback((loading) => {
    setIsLoading(loading);
  }, []);

  return {
    messages,
    isLoading,
    addMessage,
    addUserMessage,
    addAssistantMessage,
    addErrorMessage,
    clearMessages,
    setLoadingState
  };
};