import React, { useEffect, useRef } from 'react';
import Message from '../Message';
import TypingIndicator from '../TypingIndicator';
import './ChatWindow.css';

/**
 * Chat window component displaying the conversation.
 */
function ChatWindow({ messages, isLoading }) {
  const messagesEndRef = useRef(null);

  // Check if there's a streaming message (don't show typing indicator if so)
  const hasStreamingMessage = messages.some(msg => msg.isStreaming);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <div className="chat-window">
      <div className="messages-container">
        {messages.map((message, index) => (
          <Message 
            key={message.id} 
            message={message} 
            isLatest={index === messages.length - 1}
          />
        ))}
        
        {/* Only show typing indicator if loading but not streaming */}
        {isLoading && !hasStreamingMessage && <TypingIndicator />}
        
        <div ref={messagesEndRef} />
      </div>
    </div>
  );
}

export default ChatWindow;
