from sqlmodel import Session, SQLModel, create_engine, select

import app.ingestion.ingest as ingest_module
from app.db.models import Document
from app.ingestion.ingest import ingest_dataset


class FakeEmbeddingProvider:
    def embed_texts(self, texts):
        return [[0.1, 0.2, 0.3] for _ in texts]


class FakeVectorStore:
    def ensure_collection(self, vector_size):
        return None

    def upsert(self, ids, vectors, payloads):
        return None


class FakeSentimentProvider:
    def predict(self, text):
        return {"label": "negative", "confidence": 0.88}


def test_ingest_persists_sentiment_fields(monkeypatch):
    monkeypatch.setattr(ingest_module, "get_embedding_provider", lambda: FakeEmbeddingProvider())
    monkeypatch.setattr(ingest_module, "get_vector_store", lambda: FakeVectorStore())
    monkeypatch.setattr(ingest_module, "get_sentiment_provider", lambda: FakeSentimentProvider())

    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    csv_bytes = b"id,text\nrow1,This app is very bad\n"

    with Session(engine) as session:
        result = ingest_dataset(csv_bytes, "Dataset A", session)
        assert result["rows_processed"] == 1

        doc = session.exec(select(Document)).first()
        assert doc is not None
        assert doc.sentiment_label == "negative"
        assert doc.sentiment_confidence == 0.88
