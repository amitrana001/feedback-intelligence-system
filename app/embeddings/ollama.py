from typing import List
import requests

from app.core.config import get_settings
from app.embeddings.base import EmbeddingProvider


class OllamaEmbeddingProvider(EmbeddingProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_embed_model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        payload = {"model": self.model, "input": texts}
        response = requests.post(
            f"{self.base_url}/api/embed", json=payload, timeout=60
        )
        response.raise_for_status()
        data = response.json()
        if "embeddings" in data:
            return data["embeddings"]
        if "embedding" in data:
            return [data["embedding"]]
        raise ValueError("Unexpected Ollama embed response")
