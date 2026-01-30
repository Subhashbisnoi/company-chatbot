import React from 'react';
import './TypingIndicator.css';

/**
 * Typing indicator shown when the AI is generating a response.
 */
function TypingIndicator() {
  return (
    <div className="typing-indicator fade-in">
      <div className="typing-avatar">
        <span>🤖</span>
      </div>
      <div className="typing-content">
        <div className="typing-header">
          <span className="typing-sender">1Buy.AI</span>
          <span className="typing-status">is thinking...</span>
        </div>
        <div className="typing-dots">
          <span className="dot"></span>
          <span className="dot"></span>
          <span className="dot"></span>
        </div>
      </div>
    </div>
  );
}

export default TypingIndicator;
