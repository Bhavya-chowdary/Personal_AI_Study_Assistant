# AI StudyMate

AI StudyMate is a single-user academic PDF question-answering application. It ingests PDFs, stores page text and vector chunks, retrieves relevant passages, and generates answers grounded in uploaded study materials.

## Features

- PDF upload with extension, size, PDF-signature and SHA256 duplicate checks.
- Page-by-page PDF text extraction using PyMuPDF.
- Recursive text chunking with page metadata.
- Sentence Transformers embeddings (`all-MiniLM-L6-v2`) and persistent ChromaDB.
- Hybrid retrieval using BM25 + semantic search, Reciprocal Rank Fusion (RRF), and CrossEncoder reranking.
- LangGraph workflow with retrieval, per-chunk relevance grading, grounded answer generation and a no-relevant-context fallback.
- Citation-label validation against retrieved source labels.
- FastAPI endpoints and Streamlit user interface.
- SQLite document metadata and persistent chat sessions/messages.
- Pytest checks for chat persistence and citation validation.

## Architecture

```mermaid
flowchart TD
    A[PDF upload in Streamlit] --> B[FastAPI upload API]
    B --> C[Validate PDF and SHA256]
    C --> D[SQLite document metadata]
    C --> E[PDF stored on disk]
    E --> F[PyMuPDF page extraction]
    F --> G[SQLite page text]
    G --> H[Chunking with page metadata]
    H --> I[Sentence Transformer embeddings]
    I --> J[ChromaDB persistent vector store]

    U[Student question] --> V[FastAPI ask API]
    V --> W[LangGraph RAG workflow]
    W --> X[Hybrid retrieval: BM25 + vector search]
    X --> Y[RRF fusion]
    Y --> Z[CrossEncoder reranking]
    Z --> AA[LLM relevance grading]
    AA -->|Relevant chunks| AB[Groq answer generation]
    AA -->|No relevant chunks| AC[Fallback answer]
    AB --> AD[Citation label validation]
    AD --> AE[Answer and page sources]
    AC --> AE
```

## Project structure

```text
backend/
  api/                 # Health and persistent chat APIs
  core/                # Settings and Groq LLM setup
  database/            # SQLite connection and schema
  guardrails/          # Citation validation
  ingestion/            # Upload, extraction, chunk indexing and document APIs
  rag/                  # Retrieval, LangGraph and ask/search APIs
  vectorstore/          # Embedding model and ChromaDB
frontend/
  app.py                # Streamlit interface
evaluation/
  evaluate_rag.py       # Retrieval and answer evaluation
  test_dataset.json     # Evaluation question set
tests/
  test_chat_api.py
  test_guardrails.py
```

## Prerequisites

- Python 3.11 recommended.
- A Groq API key.
- Windows, macOS or Linux.

## Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env`, then set your own Groq key:

```env
GROQ_API_KEY=your_real_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Do not commit `.env` or share it. The application reads the key through Pydantic Settings; the Python source has an empty default and does not need a hardcoded key.

### 4. Start FastAPI

From the project root:

```bash
uvicorn backend.main:app --reload
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

### 5. Start Streamlit

In a second terminal, with the same virtual environment active:

```bash
streamlit run frontend/app.py
```

## Typical workflow

1. Upload a PDF in the Streamlit sidebar.
2. Select the uploaded document.
3. Click **Extract PDF Text**.
4. Click **Generate Embeddings & Index**.
5. Ask questions using **Selected document** or **All indexed documents**.
6. Review source filenames and page numbers in the answer.

A PDF upload alone does not make it searchable. Extraction and indexing must complete first.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Health check (see Swagger for exact route) |
| POST | `/api/v1/documents/upload` | Upload PDF |
| POST | `/api/v1/documents/{id}/process` | Extract page text |
| POST | `/api/v1/documents/{id}/index` | Chunk, embed and index |
| GET | `/api/v1/documents` | List documents |
| GET | `/api/v1/documents/{id}` | Document details |
| DELETE | `/api/v1/documents/{id}` | Delete document and associated data |
| POST | `/api/v1/ask` | Ask a question |
| POST/GET | `/api/v1/chat/sessions` | Create/list chat sessions |
| GET/POST/DELETE | `/api/v1/chat/sessions/{id}...` | Read, save or delete chat history |

Use `/docs` as the authoritative list of registered routes.

## Tests

Run from the project root:

```bash
pytest -q
```

The included tests cover citation-label validation and SQLite chat-session/message persistence. They do not yet constitute full end-to-end tests of PDF ingestion, ChromaDB retrieval or Groq generation.

## Evaluation

The `evaluation` directory contains an evaluation script and dataset. Run it according to the arguments/options implemented in `evaluation/evaluate_rag.py`. Review the metric definitions in that file before comparing scores; retrieval metrics depend on how relevant chunks/pages are counted, and LLM-judge scores are estimates rather than ground truth.

## Important limitations

- This is a local, single-user learning project. It does not implement user authentication or per-user document isolation.
- Citation validation checks that answer citation labels refer to retrieved source labels. It does not prove that every cited passage semantically supports every claim.
- Relevance grading and answer generation use the configured Groq model and require API access.
- The retriever builds a BM25 corpus from ChromaDB contents at query time. This is suitable for a learning-scale collection, not an optimized large-scale production index.
- ChromaDB and SQLite do not participate in one shared transaction. A failure during document deletion or re-indexing can require cleanup/recovery.
- Scanned PDFs requiring OCR are not supported by the current text extraction pipeline.
- Chat history is stored locally in SQLite and is not protected by user-level authorization.

## Security

- Keep `.env` private and rotate any API key that has been exposed.
- Do not upload confidential or regulated documents to this demo without reviewing the data handling requirements.
- Do not expose the local API publicly without authentication, authorization, rate limits, and deployment hardening.
"# Personal_AI_Study_Assistant" 
