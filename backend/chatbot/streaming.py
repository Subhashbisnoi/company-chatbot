"""Streaming LangGraph chatbot with token-by-token output."""

import asyncio
from typing import Literal, AsyncGenerator
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

from .state import ChatState
from .prompts import SYSTEM_PROMPT, RELEVANCE_CHECK_PROMPT, POLITE_DECLINE_PROMPT
from .rag import get_company_retriever


async def stream_chatbot_response(
    query: str,
    messages: list,
    session_id: str,
    model_name: str = "gpt-4o-mini",
    temperature: float = 0.7,
    company_name: str = "1buy"
) -> AsyncGenerator[str, None]:
    """
    Stream chatbot response token by token.
    
    Args:
        query: User's current query
        messages: Conversation history
        session_id: Session identifier
        model_name: OpenAI model to use
        temperature: Response temperature
        company_name: Company to retrieve context for
        
    Yields:
        Response tokens one at a time
    """
    
    # Initialize LLMs
    llm = ChatOpenAI(model=model_name, temperature=temperature, streaming=True)
    classifier_llm = ChatOpenAI(model=model_name, temperature=0)
    
    # Step 1: Check relevance
    relevance_prompt = RELEVANCE_CHECK_PROMPT.format(company_name=company_name, query=query)
    relevance_response = classifier_llm.invoke([HumanMessage(content=relevance_prompt)])
    is_relevant = "RELEVANT" in relevance_response.content.upper()
    
    if not is_relevant:
        # Stream polite decline
        decline_msg = POLITE_DECLINE_PROMPT.format(company_name=company_name)
        for char in decline_msg:
            yield char
            await asyncio.sleep(0.01)  # Small delay for effect
        return
    
    # Step 2: RAG retrieval
    try:
        retriever = get_company_retriever(company_name)
        context = retriever.retrieve(query)
    except Exception as e:
        print(f"⚠️ Streaming RAG failed for {company_name}: {e}")
        context = "No knowledge base documents found for this company."
    
    # Step 3: Build messages with context
    system_message = SystemMessage(content=SYSTEM_PROMPT.format(company_name=company_name, context=context))
    llm_messages = [system_message] + messages
    
    # Step 4: Stream the response
    async for chunk in llm.astream(llm_messages):
        if chunk.content:
            yield chunk.content


async def get_full_response(
    query: str,
    messages: list,
    session_id: str,
    model_name: str = "gpt-4o-mini",
    temperature: float = 0.7,
    company_name: str = "1buy"
) -> tuple[str, bool]:
    """
    Get complete response (non-streaming version for saving).
    
    Returns:
        Tuple of (response_text, is_relevant)
    """
    
    classifier_llm = ChatOpenAI(model=model_name, temperature=0)
    llm = ChatOpenAI(model=model_name, temperature=temperature)
    
    # Check relevance
    relevance_prompt = RELEVANCE_CHECK_PROMPT.format(company_name=company_name, query=query)
    relevance_response = classifier_llm.invoke([HumanMessage(content=relevance_prompt)])
    is_relevant = "RELEVANT" in relevance_response.content.upper()
    
    if not is_relevant:
        return POLITE_DECLINE_PROMPT.format(company_name=company_name), False
    
    # RAG retrieval
    try:
        retriever = get_company_retriever(company_name)
        context = retriever.retrieve(query)
    except Exception as e:
        context = "No documents found."
    
    # Generate response
    system_message = SystemMessage(content=SYSTEM_PROMPT.format(company_name=company_name, context=context))
    llm_messages = [system_message] + messages
    
    response = llm.invoke(llm_messages)
    return response.content, True
