# Feedback Intelligence (Sprint 1)

Local-first RAG system for ingesting feedback CSVs and exploring evidence-grounded answers.

## What is included
- FastAPI backend with `/datasets/ingest`, `/datasets`, `/query`.
- Streamlit UI with two tabs: Data Ingestion and Evidence Explorer.
- SQLite metadata store (SQLModel).
- Qdrant vector store (docker-compose).
- Ollama LLM + embedding providers (HF providers stubbed).
- Basic tests for PII redaction, chunker, and retrieval.

## Setup

### 1) Create environment and install dependencies
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) Start Qdrant
```bash
docker compose up -d
```

### 3) Pull Ollama models
```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

### 4) Run the API
```bash
uvicorn app.main:app --reload
```

### 5) Run the UI
```bash
streamlit run ui/app.py
```

## Quick test
Use the sample CSV at [data/sample_reviews.csv](data/sample_reviews.csv).

1. Open the UI.
2. Upload the sample CSV in Data Ingestion.
3. Query in Evidence Explorer (e.g., "Which issues were most common?").

## Configuration
Copy `.env.example` to `.env` and adjust as needed.

Key settings:
- `OLLAMA_LLM_MODEL` (default: `llama3.2`)
- `OLLAMA_EMBED_MODEL` (default: `nomic-embed-text`)
- `QDRANT_URL` (default: `http://localhost:6333`)
- `DB_URL` (default: `sqlite:///./data/app.db`)
- `STORE_RAW_TEXT` (default: `false`)

## Tests
```bash
pytest
```

## Working rules
- Do not merge directly to `main`.
- Create a new branch, open a PR, and merge only after approval.

## API payloads

### POST /datasets/ingest
Multipart form:
- `dataset_name`: string
- `file`: CSV file

### POST /query
```json
{
  "dataset_id": "...",
  "query": "...",
  "top_k": 5,
  "filters": {
    "rating_min": 2,
    "rating_max": 5,
    "timestamp_start": "2025-11-01T00:00:00",
    "timestamp_end": "2025-12-01T00:00:00"
  }
}
```
