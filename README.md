# ProofLock

ProofLock is a full-stack retrieval-augmented generation (RAG) knowledge assistant. It ingests documents, creates embeddings, stores vectors in Qdrant, retrieves relevant evidence with hybrid search, and generates grounded answers with source citations.

## Features

- TXT, Markdown, and PDF document ingestion
- Text extraction, normalization, and chunking
- Google Gemini embeddings
- Persistent embedded Qdrant vector storage
- Dense cosine-similarity retrieval
- BM25 keyword retrieval with Reciprocal Rank Fusion
- Tenant and ACL filtering
- Grounded answer generation with Ollama
- Source citation and abstention handling
- Responsive React dashboard with dark/light themes
- Browser-local conversation history
- Document, health, and knowledge-base status pages

## Architecture

```text
React/Vite frontend
        |
        | REST API
        v
FastAPI backend
        |
        +-- Document ingestion -> chunking -> embeddings
        |
        +-- Qdrant vector collection
        |
        +-- Hybrid retrieval (Qdrant + BM25 + RRF)
        |
        +-- Ollama chat completion
```

## Technology

- Frontend: React, Vite, Tailwind CSS, React Router, React Markdown, Lucide
- Backend: Python, FastAPI, Pydantic, Uvicorn
- Vector database: Embedded Qdrant
- Embeddings: Google `gemini-embedding-001`
- Answer generation: Local Ollama `llama3.1:latest`

## Configuration

Copy `.env.example` to `.env` and provide your Google API key:

```env
LLM_PROVIDER=local
LLM_MODEL=llama3.1:latest
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama

EMBEDDING_PROVIDER=google
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_BASE_URL=https://generativelanguage.googleapis.com/v1beta
EMBEDDING_API_KEY=your_google_api_key

QDRANT_PATH=data/qdrant
QDRANT_COLLECTION_NAME=prooflock_chunks

VITE_API_BASE_URL=http://127.0.0.1:8000
```

The backend automatically migrates existing records from `data/processed/index.json` into Qdrant on startup.

## Run locally

### Backend

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -e .
python -m uvicorn prooflock.api.main:app --host 127.0.0.1 --port 8000
```

Ensure Ollama is running with the configured model:

```powershell
ollama pull llama3.1:latest
```

### Frontend

```powershell
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`.

## API

- `GET /health` — backend, provider, and vector database status
- `POST /query` — grounded RAG question answering
- `POST /documents/upload` — upload and index a TXT, MD, or PDF file
- `GET /documents` — list indexed documents and chunk counts

## Notes

- The embedded Qdrant database is suitable for local and small-scale deployments.
- `data/qdrant` and generated indexes are intentionally excluded from Git.
- Keep `.env` private and use `.env.example` as the committed configuration template.
