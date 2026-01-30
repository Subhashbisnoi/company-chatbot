"""ElevenLabs service for text-to-speech and speech-to-text."""

import os
import io
import httpx
import logging
from typing import Optional, AsyncGenerator
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ElevenLabsConfig(BaseModel):
    """Configuration for ElevenLabs API."""
    api_key: str
    voice_id: str = "21m00Tcm4TlvDq8ikWAM"  # Rachel - professional female voice
    model_id: str = "eleven_multilingual_v2"  # Updated to v2
    stability: float = 0.5
    similarity_boost: float = 0.75
    style: float = 0.0
    use_speaker_boost: bool = True


class ElevenLabsService:
    """Service for ElevenLabs TTS and STT operations."""
    
    BASE_URL = "https://api.elevenlabs.io/v1"
    
    def __init__(self, config: ElevenLabsConfig):
        self.config = config
        self.headers = {
            "xi-api-key": config.api_key,
            "Content-Type": "application/json"
        }
    
    async def text_to_speech(self, text: str) -> bytes:
        """
        Convert text to speech using ElevenLabs API.
        
        Args:
            text: Text to convert to speech
            
        Returns:
            Audio bytes in MP3 format
        """
        url = f"{self.BASE_URL}/text-to-speech/{self.config.voice_id}"
        
        payload = {
            "text": text,
            "model_id": self.config.model_id,
            "voice_settings": {
                "stability": self.config.stability,
                "similarity_boost": self.config.similarity_boost,
                "style": self.config.style,
                "use_speaker_boost": self.config.use_speaker_boost
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                logger.info(f"Making TTS request to ElevenLabs for {len(text)} chars")
                response = await client.post(
                    url,
                    json=payload,
                    headers=self.headers
                )
                
                if response.status_code != 200:
                    error_detail = response.text
                    logger.error(f"ElevenLabs TTS error: {response.status_code} - {error_detail}")
                    raise Exception(f"ElevenLabs API error: {response.status_code} - {error_detail}")
                
                logger.info(f"TTS response received: {len(response.content)} bytes")
                return response.content
                
        except httpx.TimeoutException:
            logger.error("ElevenLabs TTS timeout")
            raise Exception("TTS request timed out")
        except Exception as e:
            logger.error(f"ElevenLabs TTS error: {e}")
            raise
    
    async def text_to_speech_stream(self, text: str) -> AsyncGenerator[bytes, None]:
        """
        Stream text to speech for lower latency.
        
        Args:
            text: Text to convert to speech
            
        Yields:
            Audio chunks in MP3 format
        """
        url = f"{self.BASE_URL}/text-to-speech/{self.config.voice_id}/stream"
        
        payload = {
            "text": text,
            "model_id": self.config.model_id,
            "voice_settings": {
                "stability": self.config.stability,
                "similarity_boost": self.config.similarity_boost,
                "style": self.config.style,
                "use_speaker_boost": self.config.use_speaker_boost
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                async with client.stream(
                    "POST",
                    url,
                    json=payload,
                    headers=self.headers
                ) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        raise Exception(f"ElevenLabs API error: {response.status_code}")
                    async for chunk in response.aiter_bytes():
                        yield chunk
        except Exception as e:
            logger.error(f"ElevenLabs TTS stream error: {e}")
            raise
    
    async def speech_to_text(self, audio_data: bytes, audio_format: str = "webm") -> str:
        """
        Convert speech to text using OpenAI Whisper.
        
        Args:
            audio_data: Audio bytes
            audio_format: Audio format (webm, mp3, wav)
            
        Returns:
            Transcribed text
        """
        try:
            import openai
            
            client = openai.AsyncOpenAI()
            
            # Create a file-like object
            audio_file = io.BytesIO(audio_data)
            audio_file.name = f"audio.{audio_format}"
            
            logger.info(f"Transcribing {len(audio_data)} bytes of audio")
            
            transcript = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="en"
            )
            
            logger.info(f"Transcription complete: {transcript.text[:50]}...")
            return transcript.text
            
        except Exception as e:
            logger.error(f"Whisper STT error: {e}")
            raise Exception(f"Speech to text failed: {e}")


# Singleton instance
_elevenlabs_service: Optional[ElevenLabsService] = None


def get_elevenlabs_service() -> ElevenLabsService:
    """Get the global ElevenLabs service instance."""
    global _elevenlabs_service
    if _elevenlabs_service is None:
        raise RuntimeError("ElevenLabs service not initialized. Add ELEVENLABS_API_KEY to .env")
    return _elevenlabs_service


def initialize_elevenlabs(api_key: str, voice_id: Optional[str] = None) -> ElevenLabsService:
    """Initialize the global ElevenLabs service."""
    global _elevenlabs_service
    
    if not api_key:
        raise ValueError("ElevenLabs API key is required")
    
    config = ElevenLabsConfig(
        api_key=api_key,
        voice_id=voice_id or "21m00Tcm4TlvDq8ikWAM"
    )
    _elevenlabs_service = ElevenLabsService(config)
    logger.info(f"ElevenLabs initialized with voice ID: {config.voice_id}")
    return _elevenlabs_service
