"""Voice-specific LangGraph chatbot with shorter responses."""

from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

from .state import ChatState
from .prompts import VOICE_SYSTEM_PROMPT, RELEVANCE_CHECK_PROMPT, VOICE_POLITE_DECLINE
from .rag import get_company_retriever


def create_voice_chatbot_graph(model_name: str = "gpt-4o-mini", temperature: float = 0.7):
    """
    Create the LangGraph voice chatbot workflow.
    
    Similar to text chatbot but optimized for shorter, conversational responses.
    
    Args:
        model_name: OpenAI model to use
        temperature: Temperature for response generation
        
    Returns:
        Compiled LangGraph workflow
    """
    
    # Initialize LLMs
    llm = ChatOpenAI(model=model_name, temperature=temperature)
    classifier_llm = ChatOpenAI(model=model_name, temperature=0)
    
    def relevance_check(state: ChatState) -> ChatState:
        """Check if the user's query is relevant to 1buy.ai."""
        query = state["current_query"]
        company_name = state.get("company_name", "1buy")
        
        prompt = RELEVANCE_CHECK_PROMPT.format(company_name=company_name, query=query)
        response = classifier_llm.invoke([HumanMessage(content=prompt)])
        
        is_relevant = "RELEVANT" in response.content.upper()
        
        return {
            **state,
            "is_relevant": is_relevant
        }
    
    def rag_retrieval(state: ChatState) -> ChatState:
        """Retrieve relevant context from the knowledge base."""
        query = state["current_query"]
        company_name = state.get("company_name", "1buy")  # Default safely
        
        try:
            retriever = get_company_retriever(company_name)
            context = retriever.retrieve(query)
        except Exception as e:
            print(f"⚠️ Voice RAG failed for {company_name}: {e}")
            context = "No documents available."
        
        return {
            **state,
            "context": context
        }
    
    def generate_voice_response(state: ChatState) -> ChatState:
        """Generate a SHORT response optimized for voice."""
        context = state.get("context", "")
        company_name = state.get("company_name", "1buy")
        messages = list(state.get("messages", []))
        
        # Use voice-specific system prompt
        system_message = SystemMessage(content=VOICE_SYSTEM_PROMPT.format(company_name=company_name, context=context))
        
        # Build conversation for LLM
        llm_messages = [system_message] + messages
        
        # Generate response
        response = llm.invoke(llm_messages)
        
        # Clean up response for voice (remove markdown)
        clean_response = response.content
        clean_response = clean_response.replace("**", "")
        clean_response = clean_response.replace("*", "")
        clean_response = clean_response.replace("- ", "")
        clean_response = clean_response.replace("•", "")
        
        ai_message = AIMessage(content=clean_response)
        
        return {
            **state,
            "messages": [ai_message]
        }
    
    def polite_decline(state: ChatState) -> ChatState:
        """Politely decline to answer irrelevant questions."""
        company_name = state.get("company_name", "1buy")
        ai_message = AIMessage(content=VOICE_POLITE_DECLINE.format(company_name=company_name))
        
        return {
            **state,
            "messages": [ai_message]
        }
    
    def route_by_relevance(state: ChatState) -> Literal["rag_retrieval", "polite_decline"]:
        """Route based on query relevance."""
        if state.get("is_relevant", False):
            return "rag_retrieval"
        return "polite_decline"
    
    # Build the graph
    graph = StateGraph(ChatState)
    
    # Add nodes
    graph.add_node("relevance_check", relevance_check)
    graph.add_node("rag_retrieval", rag_retrieval)
    graph.add_node("generate_voice_response", generate_voice_response)
    graph.add_node("polite_decline", polite_decline)
    
    # Add edges
    graph.add_edge(START, "relevance_check")
    graph.add_conditional_edges(
        "relevance_check",
        route_by_relevance,
        {
            "rag_retrieval": "rag_retrieval",
            "polite_decline": "polite_decline"
        }
    )
    graph.add_edge("rag_retrieval", "generate_voice_response")
    graph.add_edge("generate_voice_response", END)
    graph.add_edge("polite_decline", END)
    
    return graph.compile()


# Singleton graph instance
_voice_graph_instance = None


def get_voice_chatbot_graph():
    """Get the singleton voice chatbot graph instance."""
    global _voice_graph_instance
    if _voice_graph_instance is None:
        _voice_graph_instance = create_voice_chatbot_graph()
    return _voice_graph_instance


def initialize_voice_graph(model_name: str = "gpt-4o-mini", temperature: float = 0.7):
    """Initialize the singleton voice chatbot graph."""
    global _voice_graph_instance
    _voice_graph_instance = create_voice_chatbot_graph(model_name, temperature)
    return _voice_graph_instance
