import React, { useState } from 'react';
import Header from './components/Header';
import ChatWindow from './components/ChatWindow';
import ChatInput from './components/ChatInput';
import FollowUpSuggestions from './components/FollowUpSuggestions';
import VoiceChatWindow from './components/VoiceChatWindow';
import { useChat } from './hooks/useChat';
import './App.css';

/**
 * Main App component for the 1Buy.AI Chatbot.
 */
function App() {
  const [mode, setMode] = useState('text'); // 'text' or 'voice'
  
  const {
    messages,
    sessionId,
    isLoading,
    isConnected,
    suggestions,
    sendMessage,
    exportChat,
    clearConversation,
  } = useChat();

  const handleModeChange = (newMode) => {
    setMode(newMode);
  };

  const handleExport = async (format) => {
    try {
      await exportChat(format);
    } catch (err) {
      console.error('Export failed:', err);
      alert('Export failed: ' + err.message);
    }
  };

  const handleSuggestionClick = (suggestion) => {
    sendMessage(suggestion);
  };

  return (
    <div className="app">
      <Header 
        onNewChat={clearConversation}
        sessionId={sessionId}
        isConnected={isConnected}
        mode={mode}
        onModeChange={handleModeChange}
        onExport={handleExport}
      />
      
      {mode === 'text' ? (
        <>
          <ChatWindow 
            messages={messages}
            isLoading={isLoading}
          />
          
          {/* Follow-up suggestions */}
          {!isLoading && suggestions.length > 0 && (
            <FollowUpSuggestions
              suggestions={suggestions}
              onSelect={handleSuggestionClick}
              disabled={isLoading}
            />
          )}
          
          <ChatInput 
            onSend={sendMessage}
            isLoading={isLoading}
            isConnected={isConnected}
          />
        </>
      ) : (
        <VoiceChatWindow />
      )}
    </div>
  );
}

export default App;
