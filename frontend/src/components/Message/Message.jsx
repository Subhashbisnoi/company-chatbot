import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { chatAPI } from '../../api/chatAPI';
import './Message.css';

/**
 * Individual message component with markdown rendering and animations.
 */
function Message({ message, isLatest }) {
  const { role, content, timestamp, isError, isRelevant, isStreaming } = message;
  const isUser = role === 'user';
  const senderName = isUser ? 'You' : (chatAPI.companyName || '1Buy.AI');

  return (
    <div className={`message ${isUser ? 'user' : 'assistant'} ${isLatest ? 'fade-in' : ''} ${isError ? 'error' : ''}`}>
      <div className="message-avatar">
        {isUser ? (
          <div className="avatar user-avatar">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z"/>
            </svg>
          </div>
        ) : (
          <div className="avatar assistant-avatar">
            <span>🤖</span>
          </div>
        )}
      </div>
      
      <div className="message-content">
        <div className="message-header">
          <span className="message-sender">{senderName}</span>
          {timestamp && (
            <span className="message-time">
              {new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          )}
        </div>
        
        <div className={`message-text ${isStreaming ? 'streaming' : ''}`}>
          {isUser ? (
            // User messages - plain text
            <span>{content}</span>
          ) : (
            // Assistant messages - markdown rendered
            <>
              <ReactMarkdown 
                remarkPlugins={[remarkGfm]}
                components={{
                  // Custom styling for markdown elements
                  strong: ({children}) => <strong className="md-strong">{children}</strong>,
                  em: ({children}) => <em className="md-em">{children}</em>,
                  code: ({inline, children}) => 
                    inline ? (
                      <code className="md-code-inline">{children}</code>
                    ) : (
                      <pre className="md-code-block"><code>{children}</code></pre>
                    ),
                  ul: ({children}) => <ul className="md-list">{children}</ul>,
                  ol: ({children}) => <ol className="md-list md-list-ordered">{children}</ol>,
                  li: ({children}) => <li className="md-list-item">{children}</li>,
                  h1: ({children}) => <h3 className="md-heading">{children}</h3>,
                  h2: ({children}) => <h4 className="md-heading">{children}</h4>,
                  h3: ({children}) => <h5 className="md-heading">{children}</h5>,
                  a: ({href, children}) => (
                    <a href={href} target="_blank" rel="noopener noreferrer" className="md-link">
                      {children}
                    </a>
                  ),
                  blockquote: ({children}) => <blockquote className="md-blockquote">{children}</blockquote>,
                }}
              >
                {content}
              </ReactMarkdown>
              {isStreaming && <span className="streaming-cursor">▌</span>}
            </>
          )}
        </div>
        
        {!isUser && isRelevant === false && (
          <div className="relevance-badge">
            <span>💡 Tip: Ask me about 1Buy.AI!</span>
          </div>
        )}
      </div>
    </div>
  );
}

export default Message;
