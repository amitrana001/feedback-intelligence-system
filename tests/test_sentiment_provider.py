import app.insights.sentiment_hf as sentiment_module


def test_sentiment_provider_label_mapping(monkeypatch):
    class FakePipeline:
        def __call__(self, text):
            return [{"label": "LABEL_2", "score": 0.91}]

    monkeypatch.setattr(sentiment_module, "pipeline", lambda *args, **kwargs: FakePipeline())

    provider = sentiment_module.HFSentimentProvider()
    result = provider.predict("Great experience")

    assert result["label"] == "positive"
    assert result["confidence"] == 0.91
