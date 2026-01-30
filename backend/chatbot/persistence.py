"""Conversation persistence layer using SQLAlchemy with async support."""

import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, String, Text, DateTime, create_engine, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base, sessionmaker
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, messages_from_dict, messages_to_dict

Base = declarative_base()


class Conversation(Base):
    """SQLAlchemy model for storing conversations."""
    
    __tablename__ = "conversations"
    
    session_id = Column(String(64), primary_key=True, index=True)
    company_name = Column(String(64), index=True, nullable=True)
    messages = Column(Text, default="[]")  # JSON serialized messages
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def get_messages(self) -> List[BaseMessage]:
        """Deserialize messages from JSON."""
        if not self.messages:
            return []
        try:
            message_dicts = json.loads(self.messages)
            return messages_from_dict(message_dicts)
        except (json.JSONDecodeError, Exception):
            return []
    
    def set_messages(self, messages: List[BaseMessage]) -> None:
        """Serialize messages to JSON."""
        message_dicts = messages_to_dict(messages)
        self.messages = json.dumps(message_dicts)


class ConversationStore:
    """
    Async conversation store for persistence.
    
    Supports both sync and async operations for flexibility.
    """
    
    def __init__(self, database_url: str = "sqlite+aiosqlite:///./data/conversations.db"):
        """
        Initialize the conversation store.
        
        Args:
            database_url: SQLAlchemy database URL (async)
        """
        self.database_url = database_url
        self.engine = create_async_engine(database_url, echo=False)
        self.async_session = async_sessionmaker(
            self.engine, 
            class_=AsyncSession, 
            expire_on_commit=False
        )
        
    async def initialize(self) -> None:
        """Create database tables if they don't exist."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def get_conversation(self, session_id: str) -> Optional[Conversation]:
        """Get a conversation by session ID."""
        async with self.async_session() as session:
            result = await session.execute(
                select(Conversation).where(Conversation.session_id == session_id)
            )
            return result.scalar_one_or_none()
    
    async def get_messages(self, session_id: str) -> List[BaseMessage]:
        """Get messages for a session."""
        conversation = await self.get_conversation(session_id)
        if conversation:
            return conversation.get_messages()
        return []
    
    async def save_messages(self, session_id: str, messages: List[BaseMessage], company_name: Optional[str] = None) -> None:
        """Save messages for a session."""
        async with self.async_session() as session:
            # Check if conversation exists
            result = await session.execute(
                select(Conversation).where(Conversation.session_id == session_id)
            )
            conversation = result.scalar_one_or_none()
            
            if conversation:
                conversation.set_messages(messages)
                conversation.updated_at = datetime.utcnow()
                if company_name and not conversation.company_name:
                    conversation.company_name = company_name
            else:
                conversation = Conversation(
                    session_id=session_id,
                    company_name=company_name
                )
                conversation.set_messages(messages)
                session.add(conversation)
            
            await session.commit()
    
    async def add_message(self, session_id: str, message: BaseMessage, company_name: Optional[str] = None) -> List[BaseMessage]:
        """Add a single message to a conversation and return updated history."""
        messages = await self.get_messages(session_id)
        messages.append(message)
        await self.save_messages(session_id, messages, company_name)
        return messages
    
    async def clear_conversation(self, session_id: str) -> None:
        """Clear all messages for a session."""
        async with self.async_session() as session:
            result = await session.execute(
                select(Conversation).where(Conversation.session_id == session_id)
            )
            conversation = result.scalar_one_or_none()
            if conversation:
                await session.delete(conversation)
                await session.commit()
    
    async def list_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """List recent conversation sessions."""
        async with self.async_session() as session:
            result = await session.execute(
                select(Conversation)
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
            )
            conversations = result.scalars().all()
            return [
                {
                    "session_id": c.session_id,
                    "message_count": len(c.get_messages()),
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                    "updated_at": c.updated_at.isoformat() if c.updated_at else None,
                }
                for c in conversations
            ]


# Singleton instance
_store_instance: Optional[ConversationStore] = None


async def get_store() -> ConversationStore:
    """Get the global conversation store instance."""
    global _store_instance
    if _store_instance is None:
        _store_instance = ConversationStore()
        await _store_instance.initialize()
    return _store_instance


async def initialize_store(database_url: str = "sqlite+aiosqlite:///./data/conversations.db") -> ConversationStore:
    """Initialize the global conversation store."""
    global _store_instance
    _store_instance = ConversationStore(database_url)
    await _store_instance.initialize()
    return _store_instance
