"""State management for the LangGraph chatbot."""

from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class ChatState(TypedDict):
    """
    State schema for the 1buy.ai chatbot.
    
    Attributes:
        session_id: Unique identifier for the conversation session
        messages: Full conversation history with proper message accumulation
        context: Retrieved RAG context for the current query
        is_relevant: Whether the current query is about 1buy.ai
        current_query: The user's current question
    """
    session_id: str
    messages: Annotated[Sequence[BaseMessage], add_messages]
    context: str
    is_relevant: bool
    current_query: str
    company_name: str
