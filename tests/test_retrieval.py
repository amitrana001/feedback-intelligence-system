from dataclasses import dataclass
from typing import Any, Dict, List

from sqlmodel import Session, SQLModel, create_engine

from app.db.models import Chunk
from app.rag.retriever import retrieve_evidence


@dataclass
class FakeResult:
    id: str
    score: float
    payload: Dict[str, Any]


class FakeVectorStore:
    def __init__(self, results: List[FakeResult]) -> None:
        self._results = results

    def search(self, query_vector, top_k, dataset_id, filters=None):
        return self._results[:top_k]


def test_retrieval_returns_k_items():
    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        chunk_a = Chunk(
            id="chunk-a",
            dataset_id="dataset-1",
            doc_id="doc-1",
            row_id="row-1",
            chunk_index=0,
            text="First chunk",
        )
        chunk_b = Chunk(
            id="chunk-b",
            dataset_id="dataset-1",
            doc_id="doc-2",
            row_id="row-2",
            chunk_index=0,
            text="Second chunk",
        )
        session.add(chunk_a)
        session.add(chunk_b)
        session.commit()

        results = [
            FakeResult(
                id="chunk-a",
                score=0.9,
                payload={
                    "dataset_id": "dataset-1",
                    "row_id": "row-1",
                    "doc_id": "doc-1",
                    "chunk_id": "chunk-a",
                },
            ),
            FakeResult(
                id="chunk-b",
                score=0.8,
                payload={
                    "dataset_id": "dataset-1",
                    "row_id": "row-2",
                    "doc_id": "doc-2",
                    "chunk_id": "chunk-b",
                },
            ),
        ]
        vector_store = FakeVectorStore(results)
        evidence, _ = retrieve_evidence(
            session=session,
            vector_store=vector_store,
            query_embedding=[0.1, 0.2],
            dataset_id="dataset-1",
            top_k=2,
            filters=None,
        )
        assert len(evidence) >= 2
