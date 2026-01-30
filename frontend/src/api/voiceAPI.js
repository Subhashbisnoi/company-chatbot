const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Voice API service for speech-to-text and text-to-speech.
 */

/**
 * Voice API service for speech-to-text and text-to-speech.
 */
class VoiceAPI {
  constructor(baseUrl = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }
  
  get companyName() {
    if (typeof window === 'undefined') return "1buy";
    const path = window.location.pathname;
    const parts = path.split('/').filter(p => p);
    if (parts.length > 0) {
        return parts[0]; 
    }
    return "1buy";
  }

  /**
   * Send a voice chat message (already transcribed).
   */
  async sendVoiceMessage(message, sessionId = null) {
    const company = this.companyName;
    const response = await fetch(`${this.baseUrl}/${company}/voice/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        message,
        session_id: sessionId,
      }),
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return response.json();
  }

  /**
   * Convert text to speech.
   * @returns {Promise<Blob>} Audio blob
   */
  async textToSpeech(text) {
    const formData = new FormData();
    formData.append('text', text);

    // Note: TTS might be generic or company specific. In main.py, I made /voice/tts generic endpoint, 
    // it was not changed to include company_name. 
    // Checking main.py:
    // @app.post("/voice/tts") ...
    // So this one remains global!
    const response = await fetch(`${this.baseUrl}/voice/tts`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`TTS failed: ${response.status}`);
    }

    return response.blob();
  }

  /**
   * Convert speech to text.
   * @param {Blob} audioBlob - Audio blob to transcribe
   * @returns {Promise<string>} Transcribed text
   */
  async speechToText(audioBlob) {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');
    
    // Check main.py for STT
    // @app.post("/voice/stt") ...
    // Also global.
    const response = await fetch(`${this.baseUrl}/voice/stt`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      throw new Error(`STT failed: ${response.status}`);
    }

    const data = await response.json();
    return data.text;
  }

  /**
   * Check if voice is enabled on the server.
   */
  async isVoiceEnabled() {
    try {
      const response = await fetch(`${this.baseUrl}/health`);
      if (response.ok) {
        const data = await response.json();
        return data.voice_enabled === true;
      }
      return false;
    } catch {
      return false;
    }
  }
}


export const voiceAPI = new VoiceAPI();
export default voiceAPI;
