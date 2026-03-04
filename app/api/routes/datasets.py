import logging

from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlmodel import Session

from app.api.schemas import (
    DatasetOut,
    IngestResponse,
    SentimentInsightsResponse,
    SentimentReviewItem,
)
from app.core.dependencies import get_vector_store
from app.db.crud import (
    delete_dataset,
    get_top_reviews_by_sentiment,
    list_datasets,
)
from app.db.session import get_session
from app.ingestion.ingest import ingest_dataset

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/datasets/ingest", response_model=IngestResponse)
async def ingest_dataset_route(
    dataset_name: str = Form(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    logger.info("api_ingest_start dataset_name=%s file_name=%s", dataset_name, file.filename)
    file_bytes = await file.read()
    result = ingest_dataset(file_bytes, dataset_name, session)
    logger.info(
        "api_ingest_complete dataset_id=%s rows=%s chunks=%s errors=%s",
        result.get("dataset_id"),
        result.get("rows_processed"),
        result.get("chunks_created"),
        len(result.get("errors", [])),
    )
    return IngestResponse(**result)


@router.get("/datasets", response_model=list[DatasetOut])
def list_datasets_route(session: Session = Depends(get_session)):
    datasets = list_datasets(session)
    logger.info("api_list_datasets count=%s", len(datasets))
    return [
        DatasetOut(
            id=dataset.id,
            name=dataset.name,
            rows=dataset.rows,
            chunks=dataset.chunks,
            created_at=dataset.created_at.isoformat(),
        )
        for dataset in datasets
    ]


@router.delete("/datasets/{dataset_id}")
def delete_dataset_route(
    dataset_id: str, session: Session = Depends(get_session)
):
    logger.info("api_delete_dataset_start dataset_id=%s", dataset_id)
    vector_store = get_vector_store()
    vector_store.delete_dataset(dataset_id)
    deleted = delete_dataset(session, dataset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Dataset not found")
    logger.info("api_delete_dataset_complete dataset_id=%s", dataset_id)
    return {"status": "deleted", "dataset_id": dataset_id}


@router.get(
    "/datasets/{dataset_id}/insights/sentiment",
    response_model=SentimentInsightsResponse,
)
def sentiment_insights_route(
    dataset_id: str,
    top_n: int = 5,
    session: Session = Depends(get_session),
):
    if top_n < 1:
        raise HTTPException(status_code=400, detail="top_n must be at least 1")

    positive_docs = get_top_reviews_by_sentiment(session, dataset_id, "positive", top_n)
    neutral_docs = get_top_reviews_by_sentiment(session, dataset_id, "neutral", top_n)
    negative_docs = get_top_reviews_by_sentiment(session, dataset_id, "negative", top_n)
    logger.info(
        "api_sentiment_insights dataset_id=%s top_n=%s positive=%s neutral=%s negative=%s",
        dataset_id,
        top_n,
        len(positive_docs),
        len(neutral_docs),
        len(negative_docs),
    )

    def _to_items(documents):
        return [
            SentimentReviewItem(
                row_id=document.row_id,
                doc_id=document.id,
                text=document.text,
                rating=document.rating,
                confidence=float(document.sentiment_confidence or 0.0),
            )
            for document in documents
        ]

    return SentimentInsightsResponse(
        dataset_id=dataset_id,
        top_n=top_n,
        positive=_to_items(positive_docs),
        neutral=_to_items(neutral_docs),
        negative=_to_items(negative_docs),
    )
