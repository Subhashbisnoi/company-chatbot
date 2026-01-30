"""
1Buy.AI Chatbot - FastAPI Backend

A LangGraph-based intelligent chatbot for 1Buy.AI with RAG, 
state management, conversation persistence, and voice support.
"""

import os
import uuid
import base64
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from langchain_core.messages import HumanMessage, AIMessage
from dotenv import load_dotenv

from config import get_settings, Settings
from schemas import (
    ChatRequest, 
    ChatResponse, 
    ConversationHistory, 
    ChatMessage,
    SessionListResponse,
    SessionInfo,
    HealthResponse,
    VoiceChatRequest,
    VoiceChatResponse
)
from chatbot.rag import get_company_retriever, reset_company_retriever
from chatbot.graph import initialize_graph, get_chatbot_graph
from chatbot.voice_graph import initialize_voice_graph, get_voice_chatbot_graph
from chatbot.persistence import initialize_store, get_store
from chatbot.state import ChatState
from chatbot.streaming import stream_chatbot_response, get_full_response
from chatbot.suggestions import generate_suggestions, get_default_suggestions
from chatbot.company_manager import get_company_manager, CompanyInfo

# Load environment variables
load_dotenv()

# Global flag for voice enablement
_voice_enabled = False
_elevenlabs_service = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown."""
    global _voice_enabled, _elevenlabs_service
    
    settings = get_settings()
    
    # Create data directory
    Path("data").mkdir(exist_ok=True)
    
    print("🚀 Starting 1Buy.AI Chatbot Backend (Multi-Tenant)...")
    
    # Initialize Company Manager
    print("🏢 Initializing Company Manager...")
    company_manager = get_company_manager()
    companies = company_manager.list_companies()
    print(f"   Found {len(companies)} companies: {', '.join(companies)}")
    
    # Initialize LangGraph (text)
    print("🤖 Initializing LangGraph chatbot...")
    initialize_graph(settings.openai_model, settings.temperature)
    
    # Initialize Voice LangGraph
    print("🎤 Initializing Voice chatbot...")
    initialize_voice_graph(settings.openai_model, settings.temperature)
    
    # Initialize conversation store
    print("💾 Initializing conversation store...")
    await initialize_store(settings.database_url)
    
    # Initialize ElevenLabs if API key is provided
    if settings.elevenlabs_api_key:
        try:
            from chatbot.elevenlabs import initialize_elevenlabs
            _elevenlabs_service = initialize_elevenlabs(
                settings.elevenlabs_api_key,
                settings.elevenlabs_voice_id
            )
            _voice_enabled = True
            print("🔊 ElevenLabs voice initialized!")
        except Exception as e:
            print(f"⚠️ ElevenLabs initialization failed: {e}")
            _voice_enabled = False
    else:
        print("ℹ️ ElevenLabs API key not provided, voice disabled")
    
    print("✅ 1Buy.AI Chatbot Backend ready!")
    
    yield
    
    print("👋 Shutting down 1Buy.AI Chatbot Backend...")


# Create FastAPI app
app = FastAPI(
    title="1Buy.AI Chatbot API",
    description="Intelligent chatbot for 1Buy.AI - The Operating System for Electronics Procurement",
    version="2.0.0",
    lifespan=lifespan
)

# Configure CORS
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Check the health status of the API."""
    settings = get_settings()
    
    try:
        retriever = get_retriever()
        rag_ok = retriever.vectorstore is not None
    except Exception:
        rag_ok = False
    
    try:
        store = await get_store()
        db_ok = store is not None
    except Exception:
        db_ok = False
    
    return HealthResponse(
        status="healthy" if (rag_ok and db_ok) else "degraded",
        version=settings.app_version,
        rag_initialized=rag_ok,
        database_connected=db_ok,
        voice_enabled=_voice_enabled
    )


@app.post("/{company_name}/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(company_name: str, request: ChatRequest):
    """
    Send a message to the 1Buy.AI chatbot for a specific company.
    """
    # Verify company exists (optional, or auto-create handled in logic)
    manager = get_company_manager()
    if not manager.get_company_info(company_name):
        manager.create_company(company_name)

    # Get or create session ID
    session_id = request.session_id or str(uuid.uuid4())
    
    # Get conversation store
    store = await get_store()
    
    # Load existing conversation history
    existing_messages = await store.get_messages(session_id)
    
    # Add user message
    user_message = HumanMessage(content=request.message)
    messages = existing_messages + [user_message]
    
    # Get chatbot graph
    graph = get_chatbot_graph()
    
    # Create initial state
    initial_state: ChatState = {
        "session_id": session_id,
        "messages": messages,
        "context": "",
        "is_relevant": False,
        "current_query": request.message,
        "company_name": company_name # Add company_name to state
    }
    
    try:
        # Run the graph
        result = graph.invoke(initial_state)
        
        # Extract response
        response_messages = result.get("messages", [])
        if response_messages:
            ai_response = None
            for msg in reversed(response_messages):
                if isinstance(msg, AIMessage):
                    ai_response = msg.content
                    break
            
            if ai_response is None:
                ai_response = "I apologize, but I couldn't generate a response. Please try again."
        else:
            ai_response = "I apologize, but I couldn't generate a response. Please try again."
        
        # Save updated conversation
        updated_messages = messages + [AIMessage(content=ai_response)]
        await store.save_messages(session_id, updated_messages, company_name=company_name)
        
        return ChatResponse(
            response=ai_response,
            session_id=session_id,
            is_relevant=result.get("is_relevant", True)
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing message: {str(e)}"
        )


@app.post("/{company_name}/chat/stream", tags=["Chat"])
async def chat_stream(company_name: str, request: ChatRequest):
    """
    Stream chat response token by token (like ChatGPT) for a specific company.
    
    Uses Server-Sent Events (SSE) for real-time streaming.
    Also includes follow-up suggestions after the response.
    """
    # Verify company
    manager = get_company_manager()
    if not manager.get_company_info(company_name):
        manager.create_company(company_name)

    session_id = request.session_id or str(uuid.uuid4())
    
    store = await get_store()
    existing_messages = await store.get_messages(session_id)
    
    user_message = HumanMessage(content=request.message)
    messages = existing_messages + [user_message]
    
    settings = get_settings()
    
    async def generate():
        full_response = ""
        
        # Send session_id first
        yield f"data: {{\"type\": \"session\", \"session_id\": \"{session_id}\"}}\n\n"
        
        # Stream the response tokens
        # We need to pass company_name context to the graph or streaming function
        # stream_chatbot_response needs to be updated to accept company_name
        async for token in stream_chatbot_response(
            query=request.message,
            messages=messages,
            session_id=session_id,
            model_name=settings.openai_model,
            temperature=settings.temperature,
            company_name=company_name
        ):
            full_response += token
            # Escape special characters for JSON
            escaped_token = token.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
            yield f"data: {{\"type\": \"token\", \"content\": \"{escaped_token}\"}}\n\n"
        
        # Send done signal
        yield f"data: {{\"type\": \"done\"}}\n\n"
        
        # Generate and send follow-up suggestions
        try:
            suggestions = await generate_suggestions(
                query=request.message,
                response=full_response,
                model_name=settings.openai_model,
                company_name=company_name
            )
            import json
            suggestions_json = json.dumps(suggestions)
            yield f"data: {{\"type\": \"suggestions\", \"questions\": {suggestions_json}}}\n\n"
        except Exception as e:
            print(f"Error generating suggestions: {e}")
        
        # Save conversation after streaming is complete
        ai_message = AIMessage(content=full_response)
        updated_messages = messages + [ai_message]
        await store.save_messages(session_id, updated_messages, company_name=company_name)
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@app.post("/{company_name}/voice/chat", response_model=VoiceChatResponse, tags=["Voice"])
async def voice_chat(company_name: str, request: VoiceChatRequest):
    """
    Send a message to the voice chatbot for a specific company.
    
    Returns a shorter, conversational response optimized for speech.
    """
    # Verify company
    manager = get_company_manager()
    if not manager.get_company_info(company_name):
        manager.create_company(company_name)

    session_id = request.session_id or f"voice-{uuid.uuid4()}"
    
    store = await get_store()
    existing_messages = await store.get_messages(session_id)
    
    user_message = HumanMessage(content=request.message)
    messages = existing_messages + [user_message]
    
    # Use voice-optimized graph
    graph = get_voice_chatbot_graph()
    
    initial_state: ChatState = {
        "session_id": session_id,
        "messages": messages,
        "context": "",
        "is_relevant": False,
        "current_query": request.message,
        "company_name": company_name
    }
    
    try:
        result = graph.invoke(initial_state)
        
        response_messages = result.get("messages", [])
        ai_response = None
        for msg in reversed(response_messages):
            if isinstance(msg, AIMessage):
                ai_response = msg.content
                break
        
        if ai_response is None:
            ai_response = "I'm sorry, I couldn't process that. Please try again."
        
        # Save conversation
        updated_messages = messages + [AIMessage(content=ai_response)]
        await store.save_messages(session_id, updated_messages, company_name=company_name)
        
        return VoiceChatResponse(
            response=ai_response,
            session_id=session_id,
            is_relevant=result.get("is_relevant", True),
            audio_url=None
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing voice message: {str(e)}"
        )


@app.post("/voice/tts", tags=["Voice"])
async def text_to_speech(text: str = Form(...)):
    """
    Convert text to speech using ElevenLabs.
    
    Returns audio as MP3.
    """
    if not _voice_enabled or _elevenlabs_service is None:
        raise HTTPException(
            status_code=503,
            detail="Voice service not available. Please configure ELEVENLABS_API_KEY."
        )
    
    try:
        audio_bytes = await _elevenlabs_service.text_to_speech(text)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "inline; filename=response.mp3"}
        )
    except Exception as e:
        import traceback
        print(f"TTS Error: {e}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail=f"TTS error: {str(e)}"
        )


@app.post("/voice/tts/stream", tags=["Voice"])
async def text_to_speech_stream(text: str = Form(...)):
    """
    Stream text to speech for lower latency.
    
    Returns streaming audio as MP3.
    """
    if not _voice_enabled or _elevenlabs_service is None:
        raise HTTPException(
            status_code=503,
            detail="Voice service not available"
        )
    
    try:
        return StreamingResponse(
            _elevenlabs_service.text_to_speech_stream(text),
            media_type="audio/mpeg"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"TTS stream error: {str(e)}"
        )


@app.post("/voice/stt", tags=["Voice"])
async def speech_to_text(audio: UploadFile = File(...)):
    """
    Convert speech to text using OpenAI Whisper.
    
    Accepts audio file (webm, mp3, wav).
    """
    if not _voice_enabled or _elevenlabs_service is None:
        raise HTTPException(
            status_code=503,
            detail="Voice service not available"
        )
    
    try:
        audio_data = await audio.read()
        
        # Get file extension
        filename = audio.filename or "audio.webm"
        ext = filename.split(".")[-1] if "." in filename else "webm"
        
        transcript = await _elevenlabs_service.speech_to_text(audio_data, ext)
        
        return {"text": transcript}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"STT error: {str(e)}"
        )


@app.get("/conversations/{session_id}", response_model=ConversationHistory, tags=["Conversations"])
async def get_conversation(session_id: str):
    """Get the full conversation history for a session."""
    store = await get_store()
    messages = await store.get_messages(session_id)
    
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    chat_messages = [
        ChatMessage(
            role="user" if isinstance(msg, HumanMessage) else "assistant",
            content=msg.content
        )
        for msg in messages
    ]
    
    return ConversationHistory(
        session_id=session_id,
        messages=chat_messages
    )


@app.delete("/conversations/{session_id}", tags=["Conversations"])
async def clear_conversation(session_id: str):
    """Clear the conversation history for a session."""
    store = await get_store()
    await store.clear_conversation(session_id)
    return {"message": "Conversation cleared", "session_id": session_id}


@app.get("/conversations/{session_id}/export", tags=["Conversations"])
async def export_chat(session_id: str, format: str = "text"):
    """
    Export conversation in specified format.
    
    Formats: text, json, pdf
    """
    from chatbot.export import export_conversation
    
    store = await get_store()
    messages = await store.get_messages(session_id)
    
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    valid_formats = ["text", "json", "pdf"]
    if format not in valid_formats:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid format. Use one of: {', '.join(valid_formats)}"
        )
    
    try:
        content, content_type, filename = export_conversation(messages, session_id, format)
        return Response(
            content=content,
            media_type=content_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except ImportError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions", response_model=SessionListResponse, tags=["Conversations"])
async def list_sessions(limit: int = 50):
    """List recent conversation sessions."""
    store = await get_store()
    sessions = await store.list_sessions(limit)
    
    return SessionListResponse(
        sessions=[SessionInfo(**s) for s in sessions],
        total=len(sessions)
    )


# --- Admin Endpoints ---

@app.post("/admin/companies", tags=["Admin"])
async def create_company(company_name: str):
    """Create a new company workspace."""
    manager = get_company_manager()
    info = manager.create_company(company_name)
    return {"message": f"Company '{company_name}' created", "info": info}


@app.get("/admin/companies", tags=["Admin"])
async def list_companies():
    """List all registered companies."""
    manager = get_company_manager()
    companies = manager.list_companies()
    return {"companies": companies}


@app.post("/admin/companies/{company_name}/ingest", tags=["Admin"])
async def ingest_document(company_name: str, file: UploadFile = File(...)):
    """
    Upload and ingest a document for a specific company.
    
    This will:
    1. Save the file to the company's source_docs directory.
    2. Re-initialize the company's RAG retriever to index the new document.
    """
    manager = get_company_manager()
    
    # Ensure company exists
    if not manager.get_company_info(company_name):
        manager.create_company(company_name)
    
    # Save file
    content = await file.read()
    filename = file.filename or "uploaded_doc.docx"
    
    # Simple validation
    if not filename.endswith(".docx"):
         raise HTTPException(status_code=400, detail="Only .docx files are currently supported.")
    
    file_path = manager.save_document(company_name, content, filename)
    
    # Re-initialize RAG
    try:
        # Force reload/rebuild
        reset_company_retriever(company_name)
        retriever = get_company_retriever(company_name) # This triggers build
        
        return {
            "message": f"Document '{filename}' ingested successfully for '{company_name}'",
            "file_path": file_path,
            "chunks": len(retriever.documents) if retriever.documents else 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
