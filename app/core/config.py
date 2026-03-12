from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    app_name: str
    db_url: str
    qdrant_url: str
    qdrant_collection: str
    ollama_base_url: str
    ollama_llm_model: str
    ollama_embed_model: str
    rag_temperature: float
    rag_min_score: float
    chunk_size: int
    chunk_overlap: int
    store_raw_text: bool
    api_base_url: str
    sentiment_model: str
    sentiment_device: int
    openai_api_key: str
    openai_model: str
    gemini_api_key: str
    gemini_model: str


def _get_bool(name: str, default: str) -> bool:
    value = os.getenv(name, default).strip().lower()
    return value in {"1", "true", "yes", "y"}


def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "Feedback Intelligence"),
        db_url=os.getenv("DB_URL", "sqlite:///./data/app.db"),
        qdrant_url=os.getenv("QDRANT_URL", "http://localhost:6333"),
        qdrant_collection=os.getenv("QDRANT_COLLECTION", "feedback_chunks"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_llm_model=os.getenv("OLLAMA_LLM_MODEL", "llama3.2"),
        ollama_embed_model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
        rag_temperature=float(os.getenv("RAG_TEMPERATURE", "0.1")),
        rag_min_score=float(os.getenv("RAG_MIN_SCORE", "0.2")),
        chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "200")),
        store_raw_text=_get_bool("STORE_RAW_TEXT", "false"),
        api_base_url=os.getenv("API_BASE_URL", "http://localhost:8000"),
        sentiment_model=os.getenv(
            "SENTIMENT_MODEL",
            "cardiffnlp/twitter-xlm-roberta-base-sentiment",
        ),
        sentiment_device=int(os.getenv("SENTIMENT_DEVICE", "-1")),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
    )
