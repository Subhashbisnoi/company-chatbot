import React from 'react';
import './VoiceOrb.css';

/**
 * Animated voice orb component.
 * Always shows GIF animation.
 */
function VoiceOrb({ isListening, isSpeaking, onClick, disabled }) {
  const getState = () => {
    if (isSpeaking) return 'speaking';
    if (isListening) return 'listening';
    return 'idle';
  };

  return (
    <div className="voice-orb-container">
      <button
        className={`voice-orb ${getState()} ${disabled ? 'disabled' : ''}`}
        onClick={onClick}
        disabled={disabled}
        aria-label={isListening ? 'Stop listening' : 'Start voice input'}
      >
        {/* Generic CSS Orb Animation */}
        <div className="orb-core">
          <div className="orb-inner"></div>
          <div className="orb-highlight"></div>
        </div>
        
        {/* Pulse waves when listening */}
        {isListening && (
          <>
            <div className="pulse-wave wave-1"></div>
            <div className="pulse-wave wave-2"></div>
            <div className="pulse-wave wave-3"></div>
          </>
        )}
      </button>
      
      {/* Status text */}
      <div className="orb-status">
        {isSpeaking && <span className="status-speaking">Speaking...</span>}
        {isListening && <span className="status-listening">Listening...</span>}
        {!isListening && !isSpeaking && <span className="status-idle">Tap to speak</span>}
      </div>
    </div>
  );
}

export default VoiceOrb;
