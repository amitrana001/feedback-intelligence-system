from sqlmodel import Session, SQLModel, create_engine

from app.db.crud import get_top_reviews_by_sentiment
from app.db.models import Document


def test_get_top_reviews_by_sentiment_sorted_and_limited():
    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(
            Document(
                id="doc-1",
                dataset_id="dataset-1",
                row_id="r1",
                text="text1",
                sentiment_label="negative",
                sentiment_confidence=0.7,
            )
        )
        session.add(
            Document(
                id="doc-2",
                dataset_id="dataset-1",
                row_id="r2",
                text="text2",
                sentiment_label="negative",
                sentiment_confidence=0.9,
            )
        )
        session.add(
            Document(
                id="doc-3",
                dataset_id="dataset-1",
                row_id="r3",
                text="text3",
                sentiment_label="negative",
                sentiment_confidence=0.4,
            )
        )
        session.commit()

        rows = get_top_reviews_by_sentiment(session, "dataset-1", "negative", 2)

        assert len(rows) == 2
        assert rows[0].id == "doc-2"
        assert rows[1].id == "doc-1"
