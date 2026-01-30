# Multi-Tenant AI Chatbot

An intelligent, multi-tenant LangGraph-based chatbot platform designed for enterprise assistance. Originally built for 1Buy.AI, now generalized to support any company with dynamic knowledge bases.

## Features

- 🏢 **Multi-Tenancy** - Support multiple companies with isolated knowledge bases and contexts
- 🤖 **LangGraph-powered AI** - Intelligent conversation flow with state management
- 📚 **Dynamic RAG** - Context-aware responses from company-specific documents
- 💾 **Conversation Persistence** - SQLite-based session storage per company
- � **Adaptive UI** - Interface automatically brands itself based on the company URL
- 🎤 **Voice Support** - Real-time speech-to-text and text-to-speech capabilities

## Project Structure

```
company_chatbot/
├── backend/                    # FastAPI Backend
│   ├── chatbot/               # LangGraph chatbot module
│   │   ├── graph.py          # LangGraph workflow
│   │   ├── company_manager.py # Multi-tenant manager
│   │   ├── rag.py            # Dynamic RAG retrieval
│   │   ├── prompts.py        # Brand voice prompts
│   │   └── persistence.py    # Conversation storage
│   ├── main.py               # FastAPI application
│   ├── config.py             # Configuration
│   ├── schemas.py            # Pydantic models
│   └── requirements.txt      # Python dependencies
│
├── frontend/                  # React Frontend
│   ├── src/
│   │   ├── components/       # Adaptive React components
│   │   ├── hooks/            # Custom hooks
│   │   ├── api/              # API service with dynamic routing
│   │   └── App.jsx           # Main app
│   └── package.json
│
└── data/                      # Persistent storage
    ├── companies/            # Company-specific data
    └── conversations.db      # Chat history
```

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the backend
python main.py
```

The API will be available at `http://localhost:8000`

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The frontend will be available at `http://localhost:5173/{company_name}` (e.g., `http://localhost:5173/1buy` or `http://localhost:5173/acme`)

## API Endpoints

| Method | Endpoint                         | Description                                   |
| ------ | -------------------------------- | --------------------------------------------- |
| POST   | `/{company}/chat`                | Send a message to a specific company's bot    |
| POST   | `/{company}/chat/stream`         | Stream response from a specific company's bot |
| GET    | `/admin/companies`               | List all registered companies                 |
| POST   | `/admin/companies`               | Create a new company workspace                |
| POST   | `/admin/companies/{name}/ingest` | Upload knowledge base documents               |
| GET    | `/conversations/{session_id}`    | Get conversation history                      |
| DELETE | `/conversations/{session_id}`    | Clear conversation                            |
| GET    | `/sessions`                      | List recent sessions                          |
| GET    | `/health`                        | Health check                                  |

## Environment Variables

### Backend (.env)

```
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4o-mini
TEMPERATURE=0.7
```

### Frontend (.env)

```
VITE_API_URL=http://localhost:8000
```

## Architecture

```
┌─────────────────┐     ┌─────────────────────────────────────┐
│  React Frontend │────▶│         FastAPI Backend             │
│  (Dynamic URL)  │     │                                     │
│                 │     │  ┌───────────────────────────────┐  │
│  - Adaptive UI  │     │  │      Multi-Tenant Manager     │  │
│  - Generic Orb  │     │  └──────────────┬────────────────┘  │
│                 │     │                 │                   │
└─────────────────┘     │  ┌──────────────▼────────────────┐  │
                        │  │      LangGraph Workflow       │  │
                        │  │ (Context: "{company_name}")   │  │
                        │  └──────────────┬────────────────┘  │
                        │                 │                   │
                        │  ┌──────────────▼────────────────┐  │
                        │  │   Company-Specific Vector DBs │  │
                        │  │     (FAISS / Chroma / etc.)   │  │
                        │  └───────────────────────────────┘  │
                        └─────────────────────────────────────┘
```

## Key Technologies

- **LangGraph**: State machine for conversation flow
- **LangChain**: LLM orchestration and RAG
- **FAISS**: Vector similarity search
- **FastAPI**: High-performance async API
- **React**: Modern frontend with hooks
- **SQLite**: Lightweight conversation persistence

## Scalability Considerations

1. **Vector Store**: FAISS can be replaced with Pinecone/Weaviate for production
2. **Database**: SQLite can be swapped for PostgreSQL
3. **Caching**: Add Redis for session caching
4. **Load Balancing**: Deploy multiple backend instances behind nginx
5. **Message Queue**: Add Celery for async processing

## License

MIT
