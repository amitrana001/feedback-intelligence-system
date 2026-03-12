# Feedback Intelligence System

A local-first, RAG-powered platform for ingesting customer feedback, extracting actionable themes, and aligning insights with business priorities — built for product managers and leadership teams.

![System Architecture](images/architecture.png)

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Using the Application](#using-the-application)
- [Configuration](#configuration)
- [Testing](#testing)

---

## Overview

Feedback Intelligence System transforms unstructured customer reviews into structured, evidence-grounded insights. It combines retrieval-augmented generation (RAG), sentiment analysis, and LLM-driven thematic extraction to surface priorities that matter — with full traceability back to source evidence.

---

## Key Features

| Capability | Description |
|---|---|
| **Data Ingestion** | Upload CSV datasets with automatic chunking, PII redaction, embedding generation, and sentiment classification. |
| **Thematic Analysis** | LLM-driven theme extraction with configurable scoring weights for evidence count, similarity, and business alignment. |
| **Business Scoping** | Extract and manage business priorities per product/company (via OpenAI or Gemini), then score themes against those priorities using vector similarity. |
| **Priority Scoring** | Composite priority scores normalized to 0–100 with auto-derived priority levels (Critical, High, Medium, Low). |
| **Sentiment Analysis** | Per-review sentiment classification (positive, neutral, negative) using a Hugging Face transformer model, with color-coded visualization. |
| **Evidence Explorer** | RAG-powered Q&A interface with citation-backed answers and ranked evidence cards. |
| **Action Item Management** | Create, prioritize, and manage action items linked to themes and supporting evidence. |
| **Inline Theme Details** | Expand theme details directly inline with business-alignment breakdowns, evidence tables, and action item creation. |

---

## Technology Stack

| Layer | Technology |
|---|---|
| **Backend API** | FastAPI, Uvicorn |
| **Frontend** | Streamlit (multi-page app) |
| **Database** | SQLite via SQLModel |
| **Vector Store** | Qdrant (Docker) |
| **LLM** | Ollama (llama3.2) — local inference |
| **Embeddings** | Ollama (nomic-embed-text) |
| **Sentiment Model** | HuggingFace `cardiffnlp/twitter-xlm-roberta-base-sentiment` |
| **Business Scoping LLM** | OpenAI GPT-4 (primary), Google Gemini (fallback) |
| **Language** | Python 3.11 |

---

## Project Structure

```
├── app/
│   ├── api/                  # FastAPI routes and Pydantic schemas
│   │   ├── routes/
│   │   │   ├── datasets.py   # Dataset ingestion and listing
│   │   │   ├── query.py      # RAG query endpoint
│   │   │   ├── themes.py     # Thematic analysis, action items
│   │   │   └── business_scoping.py  # Business priority CRUD
│   │   └── schemas.py        # Request/response models
│   ├── core/                 # Configuration and dependency injection
│   ├── db/                   # SQLModel models, CRUD operations, session
│   ├── embeddings/           # Embedding providers (Ollama, HF stub)
│   ├── ingestion/            # CSV parsing, chunking, cleaning, PII redaction
│   ├── insights/             # Sentiment analysis, thematic extraction, scoring
│   ├── llm/                  # LLM providers (Ollama, OpenAI, Gemini)
│   ├── qdrant/               # Qdrant vector store client and schemas
│   ├── rag/                  # Retrieval, prompt construction, answer generation
│   ├── services/             # Business scoping service
│   └── utils/                # ID generation, text utilities, URL fetching
├── ui/
│   ├── System_Overview.py    # Streamlit entry point
│   ├── pages/
│   │   ├── 1_Data_Ingestion.py
│   │   ├── 2_Business_Scoping.py
│   │   ├── 3_Evidence_Explorer.py
│   │   ├── 4_Insights_Dashboard.py
│   │   ├── 5_Action_Items.py
│   │   └── 6_Settings.py
│   ├── components/           # Shared UI formatters and layout helpers
│   ├── services/             # API client and caching layer
│   └── state/                # Session state management
├── data/                     # Sample datasets
├── tests/                    # Unit and integration tests
├── agent_instructions/       # LLM prompt templates
├── docker-compose.yml        # Qdrant service definition
├── requirements.txt
└── .env.example              # Environment variable template
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Docker (for Qdrant)
- Ollama installed locally
- OpenAI API key (for business scoping; Gemini API key optional as fallback)

### 1. Install Dependencies

```bash
conda create -n fis python=3.11 -y
conda activate fis
pip install -r requirements.txt
```

### 2. Start Qdrant

```bash
docker compose up -d
```

### 3. Pull Ollama Models

```bash
ollama pull llama3.2
ollama pull nomic-embed-text
```

> **Note:** The first ingestion run will also download the HuggingFace sentiment model (`cardiffnlp/twitter-xlm-roberta-base-sentiment`) automatically.

### 4. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` to add your API keys and adjust settings as needed.

### 5. Start the API Server

```bash
uvicorn app.main:app --reload
```

### 6. Start the UI

```bash
streamlit run ui/System_Overview.py
```

---

## Using the Application

### Data Ingestion
Upload a CSV file containing customer reviews. The system automatically chunks text, redacts PII, generates embeddings, and classifies sentiment for each review.

### Business Scoping
Enter a product or company name to extract business priorities using an LLM. Priorities are stored in both the relational database and a dedicated vector collection. Use the filter dropdown to browse individual priorities, and edit or delete them as needed.

### Insights Dashboard

- **Thematic Insights** — Generate themes with configurable scoring parameters. Each theme displays a normalized priority score (0–100), an auto-derived priority level, evidence count, and similarity metrics. When business scoping is active, additional columns show average evidence and business-priority similarity. Click **View details** to expand inline with full evidence, business-alignment breakdown, and action item creation.
- **Sentiment Insights** — View top positive, neutral, and negative reviews side-by-side with color-coded cards (green, yellow, red).
- **Action Items** — Review a prioritized backlog. Expand details, update priority levels, or delete individual items.

### Evidence Explorer
Ask natural-language questions about your feedback data. The RAG pipeline retrieves relevant evidence chunks, ranks them by similarity, and generates a grounded answer with citations.

### Settings
Configure session-level defaults for evidence depth and sentiment sample size.

---

## Configuration

Copy `.env.example` to `.env` and adjust values as needed.

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_LLM_MODEL` | `llama3.2` | Local LLM for theme extraction and RAG |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Embedding model for vector search |
| `QDRANT_URL` | `http://localhost:6333` | Qdrant server endpoint |
| `DB_URL` | `sqlite:///./data/app.db` | SQLite database path |
| `STORE_RAW_TEXT` | `false` | Whether to persist raw review text in the database |
| `SENTIMENT_MODEL` | `cardiffnlp/twitter-xlm-roberta-base-sentiment` | HuggingFace sentiment model |
| `SENTIMENT_DEVICE` | `-1` | Torch device (`-1` for CPU, `0` for GPU) |
| `OPENAI_API_KEY` | — | OpenAI API key for business priority extraction |
| `OPENAI_MODEL` | `gpt-4` | OpenAI model for business scoping |
| `GEMINI_API_KEY` | — | Google Gemini API key (fallback) |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model for business scoping |
| `API_BASE_URL` | `http://localhost:8000` | Backend API URL used by the UI |

---

## Testing

Run the test suite:

```bash
pytest tests/ -q
```

Test coverage includes:
- PII redaction
- Text chunking
- Data ingestion and sentiment classification
- Sentiment provider behavior
- Thematic priority scoring and normalization
- Evidence retrieval
- Action item creation

---

## Sample Data

A sample dataset is provided at [`data/sample_reviews.csv`](data/sample_reviews.csv) for quick evaluation.

1. Upload the CSV via **Data Ingestion**.
2. Navigate to **Insights Dashboard** and click **Generate Insights**.
3. Explore themes, expand details, and create action items.
4. Use **Evidence Explorer** to ask questions like _"What are the most common complaints?"_
5. Optionally, set up **Business Scoping** for a product to see business-aligned scoring.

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
