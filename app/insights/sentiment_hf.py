from transformers import pipeline

from app.core.config import get_settings
from app.insights.base import SentimentProvider, SentimentResult


_LABEL_MAP = {
    "negative": "negative",
    "neutral": "neutral",
    "positive": "positive",
    "label_0": "negative",
    "label_1": "neutral",
    "label_2": "positive",
}


class HFSentimentProvider(SentimentProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self.classifier = pipeline(
            "sentiment-analysis",
            model=settings.sentiment_model,
            tokenizer=settings.sentiment_model,
            device=settings.sentiment_device,
            truncation=True,
        )

    def predict(self, text: str) -> SentimentResult:
        if not text.strip():
            return {"label": "neutral", "confidence": 0.0}
        output = self.classifier(text)[0]
        raw_label = str(output.get("label", "neutral")).strip().lower()
        label = _LABEL_MAP.get(raw_label, "neutral")
        score = float(output.get("score", 0.0))
        return {"label": label, "confidence": score}
