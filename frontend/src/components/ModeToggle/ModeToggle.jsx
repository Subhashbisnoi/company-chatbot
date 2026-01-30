import React from 'react';
import './ModeToggle.css';

/**
 * Toggle between text and voice chat modes.
 */
function ModeToggle({ mode, onModeChange }) {
  return (
    <div className="mode-toggle">
      <button
        className={`mode-btn ${mode === 'text' ? 'active' : ''}`}
        onClick={() => onModeChange('text')}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
        </svg>
        <span>Text</span>
      </button>
      
      <button
        className={`mode-btn ${mode === 'voice' ? 'active' : ''}`}
        onClick={() => onModeChange('voice')}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
          <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
          <line x1="12" y1="19" x2="12" y2="23"/>
          <line x1="8" y1="23" x2="16" y2="23"/>
        </svg>
        <span>Voice</span>
      </button>
    </div>
  );
}

export default ModeToggle;
