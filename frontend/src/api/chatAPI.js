const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * API service for interacting with the 1Buy.AI chatbot backend.
 */

/**
 * Helper to get company name from URL.
 * Assumes format: /{companyName}/... or default to "1buy"
 */
const getCompanyName = () => {
  if (typeof window === "undefined") return "1buy";

  const path = window.location.pathname;
  const parts = path.split("/").filter((p) => p);

  // If we utilize a dedicated route prefix e.g. /c/company, adjust here.
  // For now, let's assume the first path segment is the company name if valid.
  // Otherwise default to 1buy.
  // To avoid conflict with app routes (if any), strictly we might want a query param or config.
  // But per request "separated by endpoint", let's try path segment.

  if (parts.length > 0) {
    // Basic blacklist of likely non-company routes if needed,
    // but for an agency bot, likely the root path IS the company path.
    return parts[0];
  }
  return "1buy";
};

/**
 * API service for interacting with the 1Buy.AI chatbot backend.
 */
class ChatAPI {
  constructor(baseUrl = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  get companyName() {
    return getCompanyName();
  }

  /**
   * Send a message to the chatbot (non-streaming).
   * @param {string} message - The user's message
   * @param {string|null} sessionId - Optional session ID for continuity
   * @returns {Promise<{response: string, session_id: string, is_relevant: boolean}>}
   */
  async sendMessage(message, sessionId = null) {
    const company = this.companyName;
    const response = await fetch(`${this.baseUrl}/${company}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message,
        session_id: sessionId,
      }),
    });

    if (!response.ok) {
      const error = await response
        .json()
        .catch(() => ({ detail: "Unknown error" }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * Send a message with streaming response (like ChatGPT).
   * @param {string} message - The user's message
   * @param {string|null} sessionId - Optional session ID
   * @param {function} onToken - Callback for each token received
   * @param {function} onDone - Callback when streaming is complete
   * @param {function} onSuggestions - Callback for follow-up suggestions
   * @returns {Promise<{session_id: string}>}
   */
  async sendMessageStream(
    message,
    sessionId = null,
    onToken,
    onDone,
    onSuggestions,
  ) {
    const company = this.companyName;
    const response = await fetch(`${this.baseUrl}/${company}/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message,
        session_id: sessionId,
      }),
    });

    if (!response.ok) {
      const error = await response
        .json()
        .catch(() => ({ detail: "Unknown error" }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let newSessionId = sessionId;
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });

      // Process complete SSE messages
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || ""; // Keep incomplete message in buffer

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const data = JSON.parse(line.slice(6));

            if (data.type === "session") {
              newSessionId = data.session_id;
            } else if (data.type === "token") {
              onToken(data.content);
            } else if (data.type === "done") {
              onDone();
            } else if (data.type === "suggestions" && onSuggestions) {
              onSuggestions(data.questions);
            }
          } catch (e) {
            console.error("Error parsing SSE:", e, line);
          }
        }
      }
    }

    return { session_id: newSessionId };
  }

  /**
   * Get conversation history for a session.
   * @param {string} sessionId - The session ID
   * @returns {Promise<{session_id: string, messages: Array}>}
   */
  async getConversation(sessionId) {
    // Note: session retrieval might not be company specific in URL if persistence handles it,
    // but good to keep consistent API structure if desired.
    // The backend endpoint for conversations is NOT prefixed in my backend changes!
    // Wait, I didn't prefix /conversations in backend/main.py.
    // So this remains global.
    const response = await fetch(`${this.baseUrl}/conversations/${sessionId}`);

    if (!response.ok) {
      if (response.status === 404) {
        return { session_id: sessionId, messages: [] };
      }
      throw new Error(`HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * Export conversation in specified format.
   * @param {string} sessionId - The session ID
   * @param {string} format - Export format: 'text', 'json', or 'pdf'
   */
  async exportConversation(sessionId, format = "text") {
    const response = await fetch(
      `${this.baseUrl}/conversations/${sessionId}/export?format=${format}`,
    );

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    // Get the blob and filename
    const blob = await response.blob();
    const contentDisposition = response.headers.get("Content-Disposition");
    let filename = `chat_export.${format}`;

    if (contentDisposition) {
      const match = contentDisposition.match(/filename=(.+)/);
      if (match) {
        filename = match[1];
      }
    }

    return { blob, filename };
  }

  /**
   * Clear conversation history for a session.
   * @param {string} sessionId - The session ID
   */
  async clearConversation(sessionId) {
    const response = await fetch(`${this.baseUrl}/conversations/${sessionId}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * List recent conversation sessions.
   * @param {number} limit - Maximum number of sessions to return
   * @returns {Promise<{sessions: Array, total: number}>}
   */
  async listSessions(limit = 50) {
    const response = await fetch(`${this.baseUrl}/sessions?limit=${limit}`);

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * Check API health status.
   * @returns {Promise<{status: string, version: string, rag_initialized: boolean, database_connected: boolean}>}
   */
  async healthCheck() {
    const response = await fetch(`${this.baseUrl}/health`);

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    return response.json();
  }
}

// Export singleton instance
export const chatAPI = new ChatAPI();
export default chatAPI;
