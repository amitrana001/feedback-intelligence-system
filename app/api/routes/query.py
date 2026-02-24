from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.api.schemas import QueryRequest, QueryResponse
from app.core.dependencies import (
    get_embedding_provider,
    get_llm_provider,
    get_vector_store,
)
from app.db.session import get_session
from app.qdrant.schema import QueryFilters
from app.rag.answer import generate_answer
from app.rag.retriever import retrieve_evidence, should_refuse

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
def query_dataset_route(
    request: QueryRequest,
    session: Session = Depends(get_session),
):
    embedding_provider = get_embedding_provider()
    vector_store = get_vector_store()
    llm = get_llm_provider()

    query_embedding = embedding_provider.embed_texts([request.query])[0]
    filters = None
    if request.filters:
        filters = QueryFilters(
            rating_min=request.filters.rating_min,
            rating_max=request.filters.rating_max,
            timestamp_start=request.filters.timestamp_start,
            timestamp_end=request.filters.timestamp_end,
        )

    evidence, scores = retrieve_evidence(
        session=session,
        vector_store=vector_store,
        query_embedding=query_embedding,
        dataset_id=request.dataset_id,
        top_k=request.top_k,
        filters=filters,
    )

    if should_refuse(scores):
        answer, citations, _ = generate_answer(request.query, [], llm)
        return QueryResponse(
            answer=answer,
            citations=citations,
            evidence=[
                {
                    "dataset_id": item["dataset_id"],
                    "row_id": item["row_id"],
                    "doc_id": item["doc_id"],
                    "chunk_id": item["chunk_id"],
                    "snippet": item["snippet"],
                    "score": item["score"],
                }
                for item in evidence
            ],
            refused=True,
        )

    answer, citations, refused = generate_answer(request.query, evidence, llm)
    return QueryResponse(
        answer=answer,
        citations=citations,
        evidence=[
            {
                "dataset_id": item["dataset_id"],
                "row_id": item["row_id"],
                "doc_id": item["doc_id"],
                "chunk_id": item["chunk_id"],
                "snippet": item["snippet"],
                "score": item["score"],
            }
            for item in evidence
        ],
        refused=refused,
    )
