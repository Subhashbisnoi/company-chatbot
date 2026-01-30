"""Follow-up question suggestions generator."""

from typing import List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage


SUGGESTIONS_PROMPT = """You are a helpful assistant for {company_name}.

Based on the user's question and the assistant's response, generate exactly 3 relevant follow-up questions the user might want to ask next.

User Question: {query}

Assistant Response: {response}

Requirements:
1. Questions should be natural and conversational
2. Questions should be related to {company_name} and its domain
3. Questions should help users learn more about the company/platform
4. Keep questions SHORT (under 50 characters each)
5. Output ONLY the 3 questions, one per line, no numbering or bullets

Example output format:
How does pricing work?
What services do you offer?
Can I try a demo?"""


async def generate_suggestions(
    query: str,
    response: str,
    model_name: str = "gpt-4o-mini",
    company_name: str = "1buy"
) -> List[str]:
    """
    Generate follow-up question suggestions based on the conversation.
    
    Args:
        query: User's original question
        response: Assistant's response
        model_name: LLM model to use
        company_name: Company name for context
        
    Returns:
        List of 3 suggested follow-up questions
    """
    llm = ChatOpenAI(model=model_name, temperature=0.7, max_tokens=150)
    
    prompt = SUGGESTIONS_PROMPT.format(company_name=company_name, query=query, response=response[:500])
    
    try:
        result = await llm.ainvoke([HumanMessage(content=prompt)])
        
        # Parse the response into individual questions
        lines = result.content.strip().split("\n")
        suggestions = [line.strip() for line in lines if line.strip()]
        
        # Take only first 3
        return suggestions[:3]
    except Exception as e:
        print(f"Error generating suggestions: {e}")
        # Return generic default suggestions
        return [
            f"What is {company_name}?",
            "How can you help me?",
            "Tell me more about your services"
        ]


def get_default_suggestions() -> List[str]:
    """Get default suggestions for initial conversation."""
    return [
        "What is your company about?",
        "How can you help me?",
        "Tell me about your services",
        "Search for documents"
    ]
