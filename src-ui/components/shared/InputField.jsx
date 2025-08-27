import React, { useState, useRef, useEffect } from 'react';

const InputField = ({ 
  placeholder, 
  onSubmit, 
  loading, 
  multiline = false,
  suggestions = [],
  value,
  onChange 
}) => {
  const [inputValue, setInputValue] = useState(value || '');
  const [showSuggestions, setShowSuggestions] = useState(false);
  const inputRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (value !== undefined) {
      setInputValue(value);
    }
  }, [value]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputValue.trim() || loading) return;
    
    onSubmit(inputValue.trim());
    if (!onChange) {
      setInputValue('');
    }
  };

  const handleInputChange = (e) => {
    const newValue = e.target.value;
    setInputValue(newValue);
    if (onChange) {
      onChange(newValue);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleSuggestionClick = (suggestion) => {
    setInputValue(suggestion);
    setShowSuggestions(false);
    if (onChange) {
      onChange(suggestion);
    }
  };

  const InputComponent = multiline ? 'textarea' : 'input';

  return (
    <div className="input-field-container">
      <form onSubmit={handleSubmit} className="input-form">
        <div className="input-wrapper">
          <InputComponent
            ref={multiline ? textareaRef : inputRef}
            type={multiline ? undefined : "text"}
            value={inputValue}
            onChange={handleInputChange}
            onKeyPress={handleKeyPress}
            placeholder={placeholder}
            disabled={loading}
            className={`chat-input ${multiline ? 'multiline' : ''}`}
            rows={multiline ? 2 : undefined}
            onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
            onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
          />
          <button 
            type="submit" 
            disabled={loading || !inputValue.trim()}
            className="send-button"
          >
            {loading ? (
              <div className="loading-spinner">⟳</div>
            ) : (
              'Send'
            )}
          </button>
        </div>
      </form>
      
      {suggestions.length > 0 && showSuggestions && (
        <div className="suggestions-dropdown">
          {suggestions.map((suggestion, index) => (
            <button
              key={index}
              className="suggestion-item"
              onClick={() => handleSuggestionClick(suggestion)}
            >
              {suggestion}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

export default InputField;