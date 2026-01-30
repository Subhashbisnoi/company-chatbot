import React from 'react';
import VoiceOrb from '../VoiceOrb';
import { useVoiceChat } from '../../hooks/useVoiceChat';
import { chatAPI } from '../../api/chatAPI';
import './VoiceChatWindow.css';

/**
 * Voice chat interface with animated orb.
 * Uses browser Web Speech API for TTS (no API key needed).
 */
function VoiceChatWindow() {
  const {
    isListening,
    isSpeaking,
    isProcessing,
    transcript,
    response,
    error,
    toggleListening,
    stopSpeaking,
    clearSession,
  } = useVoiceChat();

  const isActive = isListening || isSpeaking || isProcessing;

  return (
    <div className="voice-chat-window">
      {/* Main orb area */}
      <div className="voice-main">
        <VoiceOrb
          isListening={isListening}
          isSpeaking={isSpeaking}
          onClick={toggleListening}
          disabled={isProcessing}
        />

        {/* Processing indicator */}
        {isProcessing && (
          <div className="processing-indicator">
            <div className="processing-spinner"></div>
            <span>Processing...</span>
          </div>
        )}
      </div>

      {/* Transcript and response display */}
      <div className="voice-transcript-area">
        {transcript && (
          <div className="transcript-bubble user">
            <span className="transcript-label">You said:</span>
            <p>{transcript}</p>
          </div>
        )}

        {response && (
          <div className="transcript-bubble assistant">
            <span className="transcript-label">{chatAPI.companyName || "AI Assistant"}:</span>
            <p>{response}</p>
          </div>
        )}

        {error && (
          <div className="transcript-bubble error">
            <span className="transcript-label">Error:</span>
            <p>{error}</p>
          </div>
        )}
      </div>

      {/* Instructions */}
      <div className="voice-instructions">
        {!isActive && (
          <p>Tap the orb to speak, then tap again when done.</p>
        )}
        {isListening && (
          <p>Listening... Tap again to stop.</p>
        )}
        {isSpeaking && (
          <p>Tap to stop speaking.</p>
        )}
      </div>

      {/* New session button */}
      {transcript && (
        <button className="btn-new-session" onClick={clearSession}>
          Start New Conversation
        </button>
      )}
    </div>
  );
}

export default VoiceChatWindow;
