import React, { useState } from 'react';
import ModeToggle from '../ModeToggle';
import { chatAPI } from '../../api/chatAPI';
import './Header.css';

/**
 * Header component with dynamic branding, mode toggle, and export.
 */
function Header({ onNewChat, sessionId, isConnected, mode, onModeChange, onExport }) {
  const [showExportMenu, setShowExportMenu] = useState(false);
  const companyName = chatAPI.companyName || "1Buy.AI";

  const handleExport = (e, format) => {
    e.preventDefault();
    e.stopPropagation();
    console.log(`Export clicked for format: ${format}`);
    
    setShowExportMenu(false);
    if (onExport) {
      console.log('Calling onExport prop');
      onExport(format);
    } else {
      console.error('onExport prop is missing');
    }
  };

  const toggleMenu = (e) => {
    e.preventDefault();
    e.stopPropagation();
    console.log('Toggling export menu');
    setShowExportMenu(!showExportMenu);
  };

  return (
    <header className="header">
      <div className="header-brand">
        <div className="header-logo">
           {/* Replaced fixed logo with dynamic text for multi-tenancy */}
          <span className="brand-name" style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{companyName}</span>
          <span className="logo-tagline">✨ AI Assistant for {companyName}</span>
        </div>
      </div>
      
      <div className="header-center">
        <ModeToggle mode={mode} onModeChange={onModeChange} />
      </div>
      
      <div className="header-actions">
        <div className={`connection-status ${isConnected ? 'connected' : 'disconnected'}`}>
          <span className="status-dot"></span>
          <span className="status-text">{isConnected ? 'Connected' : 'Offline'}</span>
        </div>
        
        {/* Export button */}
        {sessionId && (
          <div className="export-dropdown">
            <button 
              className="btn-export"
              onClick={toggleMenu}
              title="Export conversation"
              type="button"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Export
            </button>
            
            {showExportMenu && (
              <div className="export-menu">
                <button onClick={(e) => handleExport(e, 'text')} type="button">📄 Text (.txt)</button>
                <button onClick={(e) => handleExport(e, 'json')} type="button">📋 JSON</button>
                <button onClick={(e) => handleExport(e, 'pdf')} type="button">📕 PDF</button>
              </div>
            )}
          </div>
        )}
        
        <button 
          className="btn-new-chat" 
          onClick={onNewChat}
          title="Start a new conversation"
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 5v14M5 12h14" />
          </svg>
          New Chat
        </button>
      </div>
    </header>
  );
}

export default Header;
