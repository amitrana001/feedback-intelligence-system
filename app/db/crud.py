import json
from typing import Iterable, List, Optional

from sqlmodel import Session, select, delete

from app.db.models import ActionItem, Chunk, Dataset, Document, Theme, ThemeEvidence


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


def get_top_reviews_by_sentiment(
    session: Session, dataset_id: str, sentiment: str, top_n: int
) -> List[Document]:
    statement = (
        select(Document)
        .where(Document.dataset_id == dataset_id)
        .where(Document.sentiment_label == sentiment)
        .order_by(Document.sentiment_confidence.desc())
        .limit(top_n)
    )
    return list(session.exec(statement).all())


def list_documents_by_dataset(session: Session, dataset_id: str) -> List[Document]:
    statement = (
        select(Document)
        .where(Document.dataset_id == dataset_id)
        .order_by(Document.row_id.asc(), Document.created_at.asc())
    )
    return list(session.exec(statement).all())


def create_theme(session: Session, theme: Theme) -> Theme:
    session.add(theme)
    session.commit()
    session.refresh(theme)
    return theme


def add_theme_evidence(session: Session, rows: Iterable[ThemeEvidence]) -> List[ThemeEvidence]:
    evidence_list = list(rows)
    if not evidence_list:
        return []
    session.add_all(evidence_list)
    session.commit()
    return evidence_list


def get_latest_theme_run_id(session: Session, dataset_id: str) -> Optional[str]:
    statement = (
        select(Theme)
        .where(Theme.dataset_id == dataset_id)
        .order_by(Theme.created_at.desc())
        .limit(1)
    )
    latest = session.exec(statement).first()
    return latest.run_id if latest else None


def list_themes_by_run(session: Session, dataset_id: str, run_id: str) -> List[Theme]:
    statement = (
        select(Theme)
        .where(Theme.dataset_id == dataset_id)
        .where(Theme.run_id == run_id)
        .order_by(
            Theme.priority_score.desc(),
            Theme.evidence_count.desc(),
            Theme.avg_similarity.desc(),
            Theme.name.asc(),
        )
    )
    return list(session.exec(statement).all())


def get_theme(session: Session, theme_id: str) -> Optional[Theme]:
    return session.get(Theme, theme_id)


def list_theme_evidence(session: Session, theme_id: str) -> List[ThemeEvidence]:
    statement = (
        select(ThemeEvidence)
        .where(ThemeEvidence.theme_id == theme_id)
        .order_by(ThemeEvidence.similarity.desc(), ThemeEvidence.row_id.asc())
    )
    return list(session.exec(statement).all())


def create_action_item(session: Session, item: ActionItem) -> ActionItem:
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def list_action_items(session: Session, dataset_id: str) -> List[ActionItem]:
    statement = (
        select(ActionItem)
        .where(ActionItem.dataset_id == dataset_id)
        .order_by(ActionItem.priority_score.desc(), ActionItem.created_at.desc())
    )
    return list(session.exec(statement).all())


def get_action_item(session: Session, action_item_id: str) -> Optional[ActionItem]:
    return session.get(ActionItem, action_item_id)


def create_action_item_from_theme(
    session: Session,
    *,
    theme: Theme,
    team_name: str,
    status: str,
    priority_level: str,
    evidence_row_ids: List[str],
) -> ActionItem:
    action_item = ActionItem(
        dataset_id=theme.dataset_id,
        theme_id=theme.id,
        title=theme.name,
        description=theme.summary,
        team_name=team_name,
        priority_score=theme.priority_score,
        priority_level=priority_level or "mid",
        evidence_row_ids_json=json.dumps(evidence_row_ids),
        status=status or "open",
    )
    return create_action_item(session, action_item)


def clear_action_items(session: Session, dataset_id: str) -> int:
    rows = list_action_items(session, dataset_id)
    for row in rows:
        session.delete(row)
    session.commit()
    return len(rows)


def update_action_item_priority(
    session: Session, action_item_id: str, priority_level: str
) -> Optional[ActionItem]:
    row = get_action_item(session, action_item_id)
    if not row:
        return None
    row.priority_level = priority_level
    session.add(row)
    session.commit()
    session.refresh(row)
    return row
