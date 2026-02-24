import requests

from app.core.config import get_settings
from app.llm.base import LLMProvider


class OllamaLLMProvider(LLMProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_llm_model

    def generate(self, prompt: str, system_prompt: str, temperature: float) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        response = requests.post(
            f"{self.base_url}/api/generate", json=payload, timeout=120
        )
        response.raise_for_status()
        data = response.json()
        return data.get("response", "").strip()
