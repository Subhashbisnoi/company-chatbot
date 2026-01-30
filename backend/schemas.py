"""Pydantic models for API request/response schemas."""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ChatMessage(BaseModel):
    """Single chat message."""
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow)


class ChatRequest(BaseModel):
    """Request schema for chat endpoint."""
    message: str = Field(..., min_length=1, max_length=5000, description="User's message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "What is 1Buy.AI?",
                "session_id": "abc123"
            }
        }


class ChatResponse(BaseModel):
    """Response schema for chat endpoint."""
    response: str = Field(..., description="Assistant's response")
    session_id: str = Field(..., description="Session ID for future requests")
    is_relevant: bool = Field(..., description="Whether the query was about 1Buy.AI")
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "1Buy.AI is the operating system for electronics procurement...",
                "session_id": "abc123",
                "is_relevant": True
            }
        }


class ConversationHistory(BaseModel):
    """Full conversation history."""
    session_id: str
    messages: List[ChatMessage]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SessionInfo(BaseModel):
    """Session summary information."""
    session_id: str
    message_count: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class SessionListResponse(BaseModel):
    """Response for listing sessions."""
    sessions: List[SessionInfo]
    total: int


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str
    rag_initialized: bool
    database_connected: bool
    voice_enabled: bool = False


class VoiceChatRequest(BaseModel):
    """Request schema for voice chat endpoint."""
    message: str = Field(..., min_length=1, max_length=2000, description="User's message (transcribed)")
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Tell me about 1Buy.AI",
                "session_id": "voice-abc123"
            }
        }


class VoiceChatResponse(BaseModel):
    """Response schema for voice chat endpoint."""
    response: str = Field(..., description="Assistant's text response")
    session_id: str = Field(..., description="Session ID for future requests")
    is_relevant: bool = Field(..., description="Whether the query was about 1Buy.AI")
    audio_url: Optional[str] = Field(None, description="URL to audio response if available")

