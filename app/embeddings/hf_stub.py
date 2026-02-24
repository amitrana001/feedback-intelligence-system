from typing import List

from app.embeddings.base import EmbeddingProvider


class HuggingFaceEmbeddingProvider(EmbeddingProvider):
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError(
            "TODO: Implement Hugging Face embedding provider for Sprint 2."
        )
