from typing import Protocol, TypedDict


class SentimentResult(TypedDict):
    label: str
    confidence: float


class SentimentProvider(Protocol):
    def predict(self, text: str) -> SentimentResult:
        ...
