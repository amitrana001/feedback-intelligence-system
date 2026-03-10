# Feedback Intelligence (Sprint 1 + Sprint 2)

Local-first RAG system for ingesting feedback CSVs and exploring evidence-grounded answers.

## What is included
- FastAPI backend with `/datasets/ingest`, `/datasets`, `/query`.
- Streamlit executive dashboard UI with sidebar navigation: Data Ingestion, Evidence Explorer, Insights Dashboard, Action Items, and Settings.
- SQLite metadata store (SQLModel).
- Qdrant vector store (docker-compose).
- Ollama LLM + embeddings.
- Hugging Face sentiment analysis using `cardiffnlp/twitter-xlm-roberta-base-sentiment`.
- LLM-driven thematic analysis with grounded evidence mapping and action item generation.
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

### 3b) Sentiment model notes
The first ingestion run that computes sentiment may download the Hugging Face model:
`cardiffnlp/twitter-xlm-roberta-base-sentiment`

### 4) Run the API
```bash
uvicorn app.main:app --reload
```

### 5) Run the UI
```bash
streamlit run ui/app.py
```

## Using the UI

The UI is redesigned for a PM/leadership workflow with progressive disclosure and grounded outputs.

1. **Data Ingestion**
  - Upload a CSV, preview the first 5 rows, and ingest.
  - Use **Dataset Library** cards to select or delete datasets.

2. **Insights Dashboard**
  - Review KPI cards (reviews, sentiment snapshot, themes, action items, top theme).
  - **Thematic Insights**: sort/filter ranked themes, open details, review citations/evidence, and create action items.
  - **Sentiment Insights**: compare Positive / Neutral / Negative example reviews side-by-side.
  - **Action Items** tab: view compact prioritized backlog.

3. **Evidence Explorer**
  - Ask product questions in chat and inspect ranked evidence cards with citations.
  - Use preset prompts for common workflows (notifications, crashes/performance, login/auth).

4. **Action Items**
  - Review a prioritized backlog-style list.
  - Open item detail and update priority levels.

5. **Settings (UI-only)**
  - Set session-level defaults for evidence depth and sentiment sample size.

## Quick test
Use the sample CSV at [data/sample_reviews.csv](data/sample_reviews.csv).

1. Open the UI.
2. Upload the sample CSV in Data Ingestion and run ingestion.
3. Go to Insights Dashboard and click **Generate Insights**.
4. In Thematic Insights, open a theme detail and create an action item.
5. In Evidence Explorer, ask: "Which issues were most common?"
6. In Action Items, verify prioritized backlog and update an item's priority.

## Configuration
Copy `.env.example` to `.env` and adjust as needed.

Key settings:
- `OLLAMA_LLM_MODEL` (default: `llama3.2`)
- `OLLAMA_EMBED_MODEL` (default: `nomic-embed-text`)
- `QDRANT_URL` (default: `http://localhost:6333`)
- `DB_URL` (default: `sqlite:///./data/app.db`)
- `STORE_RAW_TEXT` (default: `false`)
- `SENTIMENT_MODEL` (default: `cardiffnlp/twitter-xlm-roberta-base-sentiment`)
- `SENTIMENT_DEVICE` (default: `-1` for CPU)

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

### GET /datasets/{dataset_id}/insights/sentiment
Query params:
- `top_n` (default: 5)

Returns top `N` rows per sentiment class (`positive`, `neutral`, `negative`) sorted by confidence descending.

### POST /datasets/{dataset_id}/themes/run
Body:
```json
{
  "max_themes": 20,
  "top_k_per_theme": 50,
  "similarity_threshold": 0.35,
  "w_count": 0.7,
  "w_sim": 0.3
}
```

Runs LLM-driven thematic extraction (using `agent_instructions/slack_reviews.md`), maps grounded evidence from vector search, computes priority, and persists a new run.

### GET /datasets/{dataset_id}/themes
Returns latest thematic run themes sorted by priority:
- `priority_score desc`
- `evidence_count desc`
- `avg_similarity desc`
- `name asc`

### GET /themes/{theme_id}
Returns theme details with full evidence list:
- `row_id`
- `similarity`
- `sentiment_label`
- `sentiment_confidence`
- `text`

### POST /themes/{theme_id}/action-items
Body:
```json
{
  "team_name": "Mobile Platform",
  "status": "open"
}
```

Creates an action item from the theme using:
- `title = theme name`
- `description = theme summary`
- `priority_score = theme priority`
- `evidence_row_ids = all theme evidence row IDs`

### GET /datasets/{dataset_id}/action-items
Returns action items sorted by priority descending.

## Priority formula (no sentiment)
Theme priority intentionally excludes sentiment and is based only on evidence strength:

- `evidence_count`: number of supporting row IDs with similarity >= threshold
- `avg_similarity`: average similarity of supporting row IDs
- `count_norm = evidence_count / max_evidence_count_among_themes`
- `priority = 100 * (w_count * count_norm + w_sim * avg_similarity)`

Default weights:
- `w_count = 0.7`
- `w_sim = 0.3`

## Logging and observability
Thematic and action-item APIs include logs for:
- run start/end and configuration
- batch extraction and merge counts
- evidence retrieval/filtering stats
- action item creation events
