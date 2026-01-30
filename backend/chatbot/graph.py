"""LangGraph chatbot definition with proper state management."""

from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

from .state import ChatState
from .prompts import SYSTEM_PROMPT, RELEVANCE_CHECK_PROMPT, POLITE_DECLINE_PROMPT
from .rag import get_company_retriever


def create_chatbot_graph(model_name: str = "gpt-4o-mini", temperature: float = 0.7):
    """
    Create the LangGraph chatbot workflow.
    
    The graph has the following structure:
    START -> relevance_check -> (conditional) -> rag_retrieval -> generate_response -> END
                             -> polite_decline -> END
    
    Args:
        model_name: OpenAI model to use
        temperature: Temperature for response generation
        
    Returns:
        Compiled LangGraph workflow
    """
    
    # Initialize LLMs
    llm = ChatOpenAI(model=model_name, temperature=temperature)
    classifier_llm = ChatOpenAI(model=model_name, temperature=0)  # Deterministic for classification
    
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
            # Fallback if no documents or retriever error
            print(f"⚠️ RAG Retrieval failed for {company_name}: {e}")
            context = "No knowledge base documents found for this company. Please upload documents to enable RAG."
        
        return {
            **state,
            "context": context
        }
    
    def generate_response(state: ChatState) -> ChatState:
        """Generate a response using the LLM with RAG context."""
        context = state.get("context", "")
        company_name = state.get("company_name", "1buy")
        messages = list(state.get("messages", []))
        
        # Create system message with context
        system_message = SystemMessage(content=SYSTEM_PROMPT.format(company_name=company_name, context=context))
        
        # Build conversation for LLM
        llm_messages = [system_message] + messages
        
        # Generate response
        response = llm.invoke(llm_messages)
        
        # Add AI response to messages
        ai_message = AIMessage(content=response.content)
        
        return {
            **state,
            "messages": [ai_message]  # add_messages will handle accumulation
        }
    
    def polite_decline(state: ChatState) -> ChatState:
        """Politely decline to answer irrelevant questions."""
        company_name = state.get("company_name", "1buy")
        ai_message = AIMessage(content=POLITE_DECLINE_PROMPT.format(company_name=company_name))
        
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
    graph.add_node("generate_response", generate_response)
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
    graph.add_edge("rag_retrieval", "generate_response")
    graph.add_edge("generate_response", END)
    graph.add_edge("polite_decline", END)
    
    # Compile and return
    return graph.compile()


# Singleton graph instance
_graph_instance = None


def get_chatbot_graph():
    """Get the singleton chatbot graph instance."""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = create_chatbot_graph()
    return _graph_instance


def initialize_graph(model_name: str = "gpt-4o-mini", temperature: float = 0.7):
    """Initialize the singleton chatbot graph."""
    global _graph_instance
    _graph_instance = create_chatbot_graph(model_name, temperature)
    return _graph_instance
