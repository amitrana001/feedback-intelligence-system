import logging

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class GeminiLLMProvider(LLMProvider):
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY environment variable is required for Gemini fallback"
            )
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model_name = settings.gemini_model

    def generate(self, prompt: str, system_prompt: str, temperature: float) -> str:
        logger.info("gemini_generate model=%s", self.model_name)
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temperature,
            ),
        )
        return response.text.strip() if response.text else ""
