from app.llm.base import LLMProvider


class HuggingFaceLLMProvider(LLMProvider):
    def generate(self, prompt: str, system_prompt: str, temperature: float) -> str:
        raise NotImplementedError("TODO: Implement Hugging Face LLM provider.")
