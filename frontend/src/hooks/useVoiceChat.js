import { useState, useCallback, useRef, useEffect } from 'react';
import { voiceAPI } from '../api/voiceAPI';

/**
 * Custom hook for voice chat functionality.
 * Uses browser's Web Speech API for TTS (better quality, no API needed).
 */
export function useVoiceChat() {
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [transcript, setTranscript] = useState('');
  const [response, setResponse] = useState('');
  const [error, setError] = useState(null);
  const [voiceEnabled, setVoiceEnabled] = useState(true); // Always enabled for browser TTS

  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const speechSynthRef = useRef(null);
  const selectedVoiceRef = useRef(null);

  // Initialize speech synthesis and select best voice
  useEffect(() => {
    const initVoices = () => {
      const voices = window.speechSynthesis.getVoices();
      
      // Priority order for good voices
      const preferredVoices = [
        'Samantha', // macOS high quality
        'Karen',    // macOS Australian
        'Google UK English Female',
        'Google US English',
        'Microsoft Zira',
        'Microsoft Jenny',
        'Aria',
        'en-US-AriaNeural',
        'en-GB-SoniaNeural',
      ];
      
      // Find the best available voice
      for (const preferred of preferredVoices) {
        const voice = voices.find(v => 
          v.name.includes(preferred) || 
          v.voiceURI.includes(preferred)
        );
        if (voice) {
          selectedVoiceRef.current = voice;
          console.log('Selected voice:', voice.name);
          break;
        }
      }
      
      // Fallback to first English voice
      if (!selectedVoiceRef.current) {
        selectedVoiceRef.current = voices.find(v => v.lang.startsWith('en')) || voices[0];
        console.log('Fallback voice:', selectedVoiceRef.current?.name);
      }
    };

    // Voices load async in some browsers
    if (window.speechSynthesis.getVoices().length > 0) {
      initVoices();
    } else {
      window.speechSynthesis.onvoiceschanged = initVoices;
    }

    return () => {
      window.speechSynthesis.cancel();
    };
  }, []);

  /**
   * Start recording audio.
   */
  const startListening = useCallback(async () => {
    try {
      setError(null);
      audioChunksRef.current = [];
      
      // Stop any ongoing speech
      window.speechSynthesis.cancel();
      setIsSpeaking(false);

      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 16000
        } 
      });

      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      });

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach(track => track.stop());
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        await processRecording(audioBlob);
      };

      mediaRecorderRef.current = mediaRecorder;
      mediaRecorder.start(100);
      setIsListening(true);

    } catch (err) {
      console.error('Error starting recording:', err);
      setError('Could not access microphone');
      setIsListening(false);
    }
  }, []);

  /**
   * Stop recording and process.
   */
  const stopListening = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setIsListening(false);
  }, []);

  /**
   * Toggle listening state.
   */
  const toggleListening = useCallback(() => {
    if (isSpeaking) {
      // If speaking, stop and allow new input
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }
    
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  }, [isListening, isSpeaking, startListening, stopListening]);

  /**
   * Process recorded audio.
   */
  const processRecording = async (audioBlob) => {
    setIsProcessing(true);
    setTranscript('');
    setResponse('');

    try {
      // Step 1: Speech to text (still use backend for STT - Whisper is good)
      const transcribedText = await voiceAPI.speechToText(audioBlob);
      setTranscript(transcribedText);

      if (!transcribedText.trim()) {
        setError('Could not understand audio');
        setIsProcessing(false);
        return;
      }

      // Step 2: Get voice chat response
      const chatResponse = await voiceAPI.sendVoiceMessage(transcribedText, sessionId);
      setSessionId(chatResponse.session_id);
      setResponse(chatResponse.response);

      // Step 3: Use browser TTS
      await speakText(chatResponse.response);

    } catch (err) {
      console.error('Error processing recording:', err);
      setError(err.message || 'Error processing voice');
    } finally {
      setIsProcessing(false);
    }
  };

  /**
   * Speak text using browser's Web Speech API.
   */
  const speakText = async (text) => {
    return new Promise((resolve, reject) => {
      if (!window.speechSynthesis) {
        reject(new Error('Speech synthesis not supported'));
        return;
      }

      // Cancel any ongoing speech
      window.speechSynthesis.cancel();
      
      setIsSpeaking(true);

      const utterance = new SpeechSynthesisUtterance(text);
      speechSynthRef.current = utterance;
      
      // Use selected voice
      if (selectedVoiceRef.current) {
        utterance.voice = selectedVoiceRef.current;
      }
      
      // Voice settings for natural sound
      utterance.rate = 1.0;      // Speed (0.1 to 10)
      utterance.pitch = 1.0;     // Pitch (0 to 2)
      utterance.volume = 1.0;    // Volume (0 to 1)

      utterance.onend = () => {
        setIsSpeaking(false);
        resolve();
      };

      utterance.onerror = (event) => {
        setIsSpeaking(false);
        if (event.error !== 'interrupted') {
          reject(new Error(event.error));
        } else {
          resolve(); // Interrupted is OK
        }
      };

      window.speechSynthesis.speak(utterance);
    });
  };

  /**
   * Stop current speech.
   */
  const stopSpeaking = useCallback(() => {
    window.speechSynthesis.cancel();
    setIsSpeaking(false);
  }, []);

  /**
   * Clear session and start fresh.
   */
  const clearSession = useCallback(() => {
    window.speechSynthesis.cancel();
    setSessionId(null);
    setTranscript('');
    setResponse('');
    setError(null);
    setIsSpeaking(false);
  }, []);

  return {
    isListening,
    isSpeaking,
    isProcessing,
    transcript,
    response,
    error,
    voiceEnabled,
    sessionId,
    toggleListening,
    startListening,
    stopListening,
    stopSpeaking,
    clearSession,
  };
}

export default useVoiceChat;
