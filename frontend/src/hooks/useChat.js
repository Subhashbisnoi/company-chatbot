import { useState, useCallback, useEffect, useRef } from 'react';
import { chatAPI } from '../api/chatAPI';

/**
 * Custom hook for managing chat state with streaming and suggestions.
 */
export function useChat() {
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isConnected, setIsConnected] = useState(true);
  const [suggestions, setSuggestions] = useState([]);
  
  // Track if initial welcome message is shown
  const hasShownWelcome = useRef(false);

  // Default suggestions for welcome
  const companyName = chatAPI.companyName || "1Buy.AI";
  
  const defaultSuggestions = [
    `What is ${companyName}?`,
    "How can you help me?",
    "Search for products",
    "Upload a document"
  ];

  // Add welcome message on first load
  useEffect(() => {
    if (!hasShownWelcome.current) {
      hasShownWelcome.current = true;
      setMessages([
        {
          id: 'welcome',
          role: 'assistant',
          content: `## 👋 Welcome to ${companyName}!

I'm your intelligent assistant for **${companyName}**. I can help you with:

- **Product Information** - Search and find details
- **Documents** - Answer questions from your knowledge base
- **General Queries** - Assist with company-related topics

*How can I help you today?*`,
          timestamp: new Date(),
        },
      ]);
      setSuggestions(defaultSuggestions);
    }
  }, []);

  // Check API connection on mount
  useEffect(() => {
    const checkConnection = async () => {
      try {
        await chatAPI.healthCheck();
        setIsConnected(true);
      } catch {
        setIsConnected(false);
      }
    };
    checkConnection();
  }, []);

  /**
   * Send a message to the chatbot with streaming response.
   */
  const sendMessage = useCallback(async (content) => {
    if (!content.trim() || isLoading) return;

    const userMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: content.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);
    setSuggestions([]); // Clear suggestions while loading

    // Add placeholder for streaming message
    const streamingId = (Date.now() + 1).toString();
    setMessages((prev) => [
      ...prev,
      {
        id: streamingId,
        role: 'assistant',
        content: '',
        timestamp: new Date(),
        isStreaming: true,
      },
    ]);

    try {
      let fullResponse = '';
      
      await chatAPI.sendMessageStream(
        content.trim(),
        sessionId,
        // onToken callback
        (token) => {
          fullResponse += token;
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === streamingId
                ? { ...msg, content: fullResponse }
                : msg
            )
          );
        },
        // onDone callback - stop loading immediately
        () => {
          setMessages((prev) =>
            prev.map((msg) =>
              msg.id === streamingId
                ? { ...msg, isStreaming: false }
                : msg
            )
          );
          // Stop loading as soon as response is done (before suggestions)
          setIsLoading(false);
        },
        // onSuggestions callback
        (newSuggestions) => {
          setSuggestions(newSuggestions);
        }
      ).then((result) => {
        if (result.session_id) {
          setSessionId(result.session_id);
        }
      });

      setIsConnected(true);
    } catch (err) {
      console.error('Chat error:', err);
      setError(err.message || 'Failed to send message');
      setIsConnected(false);
      
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === streamingId
            ? {
                ...msg,
                content: '⚠️ I apologize, but I encountered an error. Please check if the backend is running and try again.',
                isStreaming: false,
                isError: true,
                }
            : msg
        )
      );
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, isLoading]);

  /*
   * Export the current conversation.
   */
  const exportChat = useCallback(async (format = 'text') => {
    console.log(`exportChat called with format: ${format}, sessionId: ${sessionId}`);
    
    if (!sessionId) {
      console.error('No active session to export');
      throw new Error('No active session to export');
    }

    try {
      console.log('Calling chatAPI.exportConversation...');
      const { blob, filename } = await chatAPI.exportConversation(sessionId, format);
      console.log(`Export successful, filename: ${filename}, blob size: ${blob.size}`);
      
      // Trigger download
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Export failed in useChat:', error);
      throw error;
    }
  }, [sessionId]);

  /**
   * Clear the current conversation.
   */
  const clearConversation = useCallback(async () => {
    if (sessionId) {
      try {
        await chatAPI.clearConversation(sessionId);
      } catch (err) {
        console.error('Failed to clear conversation:', err);
      }
    }
    
    setMessages([]);
    setSessionId(null);
    setSuggestions(defaultSuggestions);
    hasShownWelcome.current = false;
    
    // Re-add welcome message
    setMessages([
      {
        id: 'welcome-' + Date.now(),
        role: 'assistant',
        content: `## 👋 Welcome back to ${chatAPI.companyName || "1Buy.AI"}!

I'm ready to help you. What would you like to know?`,
        timestamp: new Date(),
      },
    ]);
  }, [sessionId]);

  return {
    messages,
    sessionId,
    isLoading,
    error,
    isConnected,
    suggestions,
    sendMessage,
    exportChat,
    clearConversation,
  };
}

export default useChat;
