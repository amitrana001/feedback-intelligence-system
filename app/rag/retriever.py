from typing import Dict, List, Optional, Tuple

from sqlmodel import Session

from app.core.config import get_settings
from app.db.crud import get_chunks_by_ids
from app.qdrant.client import QdrantVectorStore
from app.qdrant.schema import QueryFilters

settings = get_settings()


def retrieve_evidence(
    *,
    session: Session,
    vector_store: QdrantVectorStore,
    query_embedding: List[float],
    dataset_id: str,
    top_k: int,
    filters: Optional[QueryFilters] = None,
) -> Tuple[List[Dict[str, str]], List[float]]:
    results = vector_store.search(
        query_vector=query_embedding,
        top_k=top_k,
        dataset_id=dataset_id,
        filters=filters,
    )
    chunk_ids = [str(result.id) for result in results]
    chunks = get_chunks_by_ids(session, chunk_ids)
    chunk_map = {chunk.id: chunk for chunk in chunks}

    evidence: List[Dict[str, str]] = []
    scores: List[float] = []
    for result in results:
        chunk_id = str(result.id)
        chunk = chunk_map.get(chunk_id)
        if not chunk:
            continue
        payload = result.payload or {}
        evidence.append(
            {
                "dataset_id": payload.get("dataset_id", dataset_id),
                "row_id": payload.get("row_id", chunk.row_id),
                "doc_id": payload.get("doc_id", chunk.doc_id),
                "chunk_id": payload.get("chunk_id", chunk.id),
                "text": chunk.text,
                "snippet": _build_snippet(chunk.text),
                "score": float(result.score or 0.0),
            }
        )
        scores.append(float(result.score or 0.0))
    return evidence, scores


def should_refuse(scores: List[float]) -> bool:
    if not scores:
        return True
    return max(scores) < settings.rag_min_score


def _build_snippet(text: str, max_len: int = 300) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len].rstrip() + "..."
