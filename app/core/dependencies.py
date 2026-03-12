from typing import Optional

from app.embeddings.base import EmbeddingProvider
from app.embeddings.ollama import OllamaEmbeddingProvider
from app.insights.base import SentimentProvider
from app.insights.sentiment_hf import HFSentimentProvider
from app.llm.base import LLMProvider
from app.llm.ollama import OllamaLLMProvider
from app.qdrant.bp_client import BusinessPriorityVectorStore
from app.qdrant.client import QdrantVectorStore

_embedding_provider: Optional[EmbeddingProvider] = None
_llm_provider: Optional[LLMProvider] = None
_vector_store: Optional[QdrantVectorStore] = None
_sentiment_provider: Optional[SentimentProvider] = None
_openai_llm_provider: Optional[LLMProvider] = None
_gemini_llm_provider: Optional[LLMProvider] = None
_bp_vector_store: Optional[BusinessPriorityVectorStore] = None


def get_embedding_provider() -> EmbeddingProvider:
    global _embedding_provider
    if _embedding_provider is None:
        _embedding_provider = OllamaEmbeddingProvider()
    return _embedding_provider


def get_llm_provider() -> LLMProvider:
    global _llm_provider
    if _llm_provider is None:
        _llm_provider = OllamaLLMProvider()
    return _llm_provider


def get_vector_store() -> QdrantVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = QdrantVectorStore()
    return _vector_store


def get_sentiment_provider() -> SentimentProvider:
    global _sentiment_provider
    if _sentiment_provider is None:
        _sentiment_provider = HFSentimentProvider()
    return _sentiment_provider


def get_openai_llm_provider() -> LLMProvider:
    global _openai_llm_provider
    if _openai_llm_provider is None:
        from app.llm.openai_provider import OpenAILLMProvider

        _openai_llm_provider = OpenAILLMProvider()
    return _openai_llm_provider


def get_gemini_llm_provider() -> LLMProvider:
    global _gemini_llm_provider
    if _gemini_llm_provider is None:
        from app.llm.gemini_provider import GeminiLLMProvider

        _gemini_llm_provider = GeminiLLMProvider()
    return _gemini_llm_provider


def get_bp_vector_store() -> BusinessPriorityVectorStore:
    global _bp_vector_store
    if _bp_vector_store is None:
        _bp_vector_store = BusinessPriorityVectorStore()
    return _bp_vector_store
