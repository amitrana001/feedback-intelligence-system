from typing import Protocol


class LLMProvider(Protocol):
    def generate(self, prompt: str, system_prompt: str, temperature: float) -> str:
        ...
