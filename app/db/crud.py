from typing import Iterable, List

from sqlmodel import Session, select, delete

from app.db.models import Chunk, Dataset, Document


def create_dataset(session: Session, name: str, store_raw_text: bool) -> Dataset:
    dataset = Dataset(name=name, store_raw_text=store_raw_text)
    session.add(dataset)
    session.commit()
    session.refresh(dataset)
    return dataset


def list_datasets(session: Session) -> List[Dataset]:
    statement = select(Dataset).order_by(Dataset.created_at.desc())
    return list(session.exec(statement).all())


def add_document(session: Session, document: Document) -> Document:
    session.add(document)
    session.commit()
    session.refresh(document)
    return document


def add_chunks(session: Session, chunks: Iterable[Chunk]) -> List[Chunk]:
    chunks_list = list(chunks)
    session.add_all(chunks_list)
    session.commit()
    return chunks_list


def get_chunks_by_ids(session: Session, chunk_ids: List[str]) -> List[Chunk]:
    if not chunk_ids:
        return []
    statement = select(Chunk).where(Chunk.id.in_(chunk_ids))
    return list(session.exec(statement).all())


def delete_dataset(session: Session, dataset_id: str) -> bool:
    dataset = session.get(Dataset, dataset_id)
    if not dataset:
        return False
    session.exec(delete(Chunk).where(Chunk.dataset_id == dataset_id))
    session.exec(delete(Document).where(Document.dataset_id == dataset_id))
    session.delete(dataset)
    session.commit()
    return True
