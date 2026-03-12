import logging

from openai import OpenAI

from app.core.config import get_settings
from app.llm.base import LLMProvider

logger = logging.getLogger(__name__)


class OpenAILLMProvider(LLMProvider):
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable is required for business scoping"
            )
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=120.0)
        self.model = settings.openai_model

    def generate(self, prompt: str, system_prompt: str, temperature: float) -> str:
        logger.info("openai_generate model=%s", self.model)
        response = self.client.responses.create(
            model=self.model,
            instructions=system_prompt,
            input=prompt,
            tools=[{"type": "web_search_preview"}],
            temperature=temperature,
        )
        output_text = response.output_text
        return output_text.strip() if output_text else ""
