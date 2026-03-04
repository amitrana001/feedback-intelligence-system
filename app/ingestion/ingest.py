from datetime import datetime
from io import BytesIO
from typing import Any, Dict, List

import pandas as pd
from sqlmodel import Session

from app.core.config import get_settings
from app.core.dependencies import (
    get_embedding_provider,
    get_sentiment_provider,
    get_vector_store,
)
from app.db.crud import add_chunks, add_document, create_dataset
from app.db.models import Chunk, Document
from app.ingestion.chunker import chunk_text
from app.ingestion.cleaning import combine_title_text
from app.ingestion.pii import redact_pii
from app.ingestion.schema import detect_columns


settings = get_settings()


def ingest_dataset(file_bytes: bytes, dataset_name: str, session: Session) -> Dict[str, Any]:
    df = pd.read_csv(BytesIO(file_bytes))
    column_map = detect_columns(df)

    dataset = create_dataset(session, dataset_name, settings.store_raw_text)
    embedding_provider = get_embedding_provider()
    sentiment_provider = get_sentiment_provider()
    vector_store = get_vector_store()

    errors: List[str] = []
    total_rows = 0
    total_chunks = 0
    ensured_collection = False

    for index, row in df.iterrows():
        try:
            row_id = _get_row_id(row, column_map.id_col, index)
            title = _get_value(row, column_map.title_col)
            text = _get_value(row, column_map.text_col)
            rating = _parse_float(_get_value(row, column_map.rating_col))
            timestamp = _get_value(row, column_map.timestamp_col)
            timestamp_epoch = _parse_timestamp(timestamp)

            combined = combine_title_text(title, text)
            redacted = redact_pii(combined)
            sentiment = _safe_predict_sentiment(sentiment_provider, redacted)

            document = Document(
                dataset_id=dataset.id,
                row_id=row_id,
                title=title,
                text=redacted,
                text_raw=combined if settings.store_raw_text else None,
                rating=rating,
                timestamp=timestamp,
                sentiment_label=sentiment["label"],
                sentiment_confidence=sentiment["confidence"],
            )
            document = add_document(session, document)

            chunks = chunk_text(redacted, settings.chunk_size, settings.chunk_overlap)
            chunk_models = [
                Chunk(
                    dataset_id=dataset.id,
                    doc_id=document.id,
                    row_id=row_id,
                    chunk_index=chunk_index,
                    text=chunk_text_value,
                )
                for chunk_index, chunk_text_value in enumerate(chunks)
            ]
            add_chunks(session, chunk_models)

            if chunks:
                embeddings = embedding_provider.embed_texts([c.text for c in chunk_models])
                if embeddings and not ensured_collection:
                    vector_store.ensure_collection(len(embeddings[0]))
                    ensured_collection = True
                payloads = [
                    {
                        "dataset_id": dataset.id,
                        "row_id": row_id,
                        "doc_id": document.id,
                        "chunk_id": chunk_models[i].id,
                        "rating": rating,
                        "timestamp": timestamp,
                        "timestamp_epoch": timestamp_epoch,
                    }
                    for i in range(len(chunk_models))
                ]
                vector_store.upsert(
                    [c.id for c in chunk_models], embeddings, payloads
                )

            total_rows += 1
            total_chunks += len(chunk_models)
        except Exception as exc:  # pylint: disable=broad-except
            errors.append(f"Row {index}: {exc}")

    dataset.rows = total_rows
    dataset.chunks = total_chunks
    session.add(dataset)
    session.commit()

    return {
        "dataset_id": dataset.id,
        "rows_processed": total_rows,
        "chunks_created": total_chunks,
        "errors": errors,
    }


def _get_row_id(row: pd.Series, id_col: str | None, index: int) -> str:
    if id_col and pd.notna(row.get(id_col)):
        return str(row.get(id_col))
    return str(index)


def _get_value(row: pd.Series, column: str | None) -> str:
    if not column:
        return ""
    value = row.get(column)
    if pd.isna(value):
        return ""
    return str(value)


def _parse_float(value: str) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _parse_timestamp(value: str) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError:
        return None


def _safe_predict_sentiment(sentiment_provider, text: str) -> Dict[str, Any]:
    try:
        return sentiment_provider.predict(text)
    except Exception:  # pylint: disable=broad-except
        return {"label": "neutral", "confidence": 0.0}
