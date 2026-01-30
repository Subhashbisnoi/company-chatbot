# CogniScale: The Enterprise AI Ecosystem

_A cloud-native Conversational AI solution demonstrating end-to-end expertise in NLP, system architecture, and product delivery._

![Status](https://img.shields.io/badge/Status-Production%20Ready-success) ![Stack](https://img.shields.io/badge/Stack-FastAPI%20%7C%20React%20%7C%20LangGraph-blue)

## 🚀 Project Overview

This platform represents a **production-ready architecture** for scalable, multi-tenant conversational agents. It was engineered to address the complex need for highly customized, context-aware AI assistants across multiple distinct corporate clients ("tenants") from a single unified codebase.

It serves as a comprehensive demonstration of **Cloud-Based Conversational AI** solutions, bridging the gap between advanced Machine Learning concepts and practical, user-centric business applications.

## 💼 Core Competencies Demonstrated

### 1. Strategic Solution Design & Leadership

- **Executive-Level Problem Solving**: Designed to solve critical integrity and efficiency challenges in procurement (originally for 1Buy.AI), demonstrating an ability to translate business requirements into technical reality.
- **Customer-Centric Architecture**: The "Adaptive UI" feature ensures every tenant feels like they have a bespoke product, reflecting a deep understanding of customer experience requirements.
- **Scalable Vision**: Architected for infinite horizontal scaling, supporting the launch of new chatbot applications without incremental engineering effort.

### 2. Advanced Conversational AI & NLP

- **Stateful Conversation Management**: Leverages **LangGraph** to build deterministic, state-aware conversation flows (Start -> Relevance Check -> Retrieval -> Response), ensuring reliability over stochastic LLM behavior.
- **Retrieval-Augmented Generation (RAG)**: Implements dynamic context retrieval using FAISS and OpenAI embeddings, ensuring hallucinations are minimized and answers are grounded in specific company data.
- **Prompt Engineering**: Utilizes "Brand Voice" templates and strict "Relevance Classification" prompts to maintain professional tone and domain boundaries.

### 3. Cloud-Native & Distributed Systems

- **Multi-Tenancy at Scale**: Designed a sophisticated routing architecture that isolates data and configuration for each tenant (e.g., `/acme/chat`, `/globalcorp/chat`), ensuring data privacy and operational efficiency.
- **API-First Design**: Built on **FastAPI** with fully asynchronous endpoints, supporting high-concurrency for chat and voice streams using Server-Sent Events (SSE).
- **Microservices Ready**: Modular design features separation of concerns (persistence, logic, retrieval, interface) suitable for cloud deployment (AWS/GCP/Azure).

### 4. Voice & Multimodal Experience

- **Voicebot Implementation**: Integrated **ElevenLabs** (TTS) and **OpenAI Whisper** (STT) for an immersive Voice User Interface (VUI) with real-time feedback loops.
- **Latency Optimization**: Optimized response streams for natural, conversational voice interactions.

---

## 🛠 Technical Architecture

```mermaid
graph TD
    User[User / Client] -->|HTTPS / Voice| LB[Load Balancer / API Gateway]
    LB --> API[FastAPI Backend]

    subgraph "Core Services"
        API --> Manager[Multi-Tenant Manager]
        API --> Graph[LangGraph Workflow]
        Graph --> NLP[OpenAI GPT-4o]
        Graph --> Voice[ElevenLabs/Whisper]
    end

    subgraph "Data Layer"
        Manager -->|Route| VDB[(Vector Store - FAISS)]
        Manager -->|Persist| SQL[(Session DB - SQLite/Postgres)]
        VDB -->|Retrieve| Context[Company Knowledge Base]
    end
```

## 🔌 API & Integration

The platform exposes a RESTful API designed for ease of integration:

| Endpoint                      | Function   | Description                                |
| ----------------------------- | ---------- | ------------------------------------------ |
| `POST /{company}/chat`        | **Text**   | Context-aware chat with memory             |
| `POST /{company}/chat/stream` | **Stream** | Server-Sent Events (SSE) for low latency   |
| `POST /{company}/voice/chat`  | **Voice**  | Optimized short-response voice interaction |
| `POST /admin/companies`       | **Admin**  | Provision new tenant workspaces            |

## 📦 Setup & Deployment

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

_API runs on `http://localhost:8000`_

### Frontend

```bash
cd frontend
npm install
npm run dev
```

_UI runs on `http://localhost:5173/{company_name}`_

---

_This project highlights the ability to lead, architect, and deliver complex AI solutions that drive business value._
