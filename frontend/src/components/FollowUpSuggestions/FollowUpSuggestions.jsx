import React from 'react';
import './FollowUpSuggestions.css';

/**
 * Display clickable follow-up question suggestions.
 */
function FollowUpSuggestions({ suggestions, onSelect, disabled }) {
  if (!suggestions || suggestions.length === 0) {
    return null;
  }

  return (
    <div className="follow-up-suggestions">
      <div className="suggestions-label">Suggested questions:</div>
      <div className="suggestions-list">
        {suggestions.map((suggestion, index) => (
          <button
            key={index}
            className="suggestion-chip"
            onClick={() => onSelect(suggestion)}
            disabled={disabled}
          >
            {suggestion}
          </button>
        ))}
      </div>
    </div>
  );
}

export default FollowUpSuggestions;
