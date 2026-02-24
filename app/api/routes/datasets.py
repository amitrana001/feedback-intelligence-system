from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException
from sqlmodel import Session

from app.api.schemas import DatasetOut, IngestResponse
from app.core.dependencies import get_vector_store
from app.db.crud import delete_dataset, list_datasets
from app.db.session import get_session
from app.ingestion.ingest import ingest_dataset

router = APIRouter()


@router.post("/datasets/ingest", response_model=IngestResponse)
async def ingest_dataset_route(
    dataset_name: str = Form(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    file_bytes = await file.read()
    result = ingest_dataset(file_bytes, dataset_name, session)
    return IngestResponse(**result)


@router.get("/datasets", response_model=list[DatasetOut])
def list_datasets_route(session: Session = Depends(get_session)):
    datasets = list_datasets(session)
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
    vector_store = get_vector_store()
    vector_store.delete_dataset(dataset_id)
    deleted = delete_dataset(session, dataset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"status": "deleted", "dataset_id": dataset_id}
