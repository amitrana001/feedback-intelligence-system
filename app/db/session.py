import os
from sqlalchemy import text
from sqlmodel import SQLModel, create_engine, Session

from app.core.config import get_settings
from app.db.models import BusinessPriority  # noqa: F401 — ensure table is registered

settings = get_settings()


def _ensure_db_dir() -> None:
    if settings.db_url.startswith("sqlite"):
        db_path = settings.db_url.replace("sqlite:///", "")
        dir_path = os.path.dirname(db_path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)


def init_db() -> None:
    _ensure_db_dir()
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    _migrate_document_table(engine)
    _migrate_action_item_table(engine)
    _migrate_theme_table(engine)


def get_engine():
    return create_engine(settings.db_url, echo=False)


def get_session():
    engine = get_engine()
    with Session(engine) as session:
        yield session


def _migrate_document_table(engine) -> None:
    if not settings.db_url.startswith("sqlite"):
        return
    with engine.begin() as connection:
        rows = connection.execute(text("PRAGMA table_info(document)")).fetchall()
        existing_columns = {row[1] for row in rows}
        if "sentiment_label" not in existing_columns:
            connection.execute(
                text("ALTER TABLE document ADD COLUMN sentiment_label VARCHAR")
            )
        if "sentiment_confidence" not in existing_columns:
            connection.execute(
                text("ALTER TABLE document ADD COLUMN sentiment_confidence FLOAT")
            )


def _migrate_action_item_table(engine) -> None:
    if not settings.db_url.startswith("sqlite"):
        return
    with engine.begin() as connection:
        tables = connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='actionitem'")
        ).fetchall()
        if not tables:
            return
        rows = connection.execute(text("PRAGMA table_info(actionitem)")).fetchall()
        existing_columns = {row[1] for row in rows}
        if "priority_level" not in existing_columns:
            connection.execute(
                text("ALTER TABLE actionitem ADD COLUMN priority_level VARCHAR DEFAULT 'mid'")
            )


def _migrate_theme_table(engine) -> None:
    if not settings.db_url.startswith("sqlite"):
        return
    with engine.begin() as connection:
        tables = connection.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name='theme'")
        ).fetchall()
        if not tables:
            return
        rows = connection.execute(text("PRAGMA table_info(theme)")).fetchall()
        existing_columns = {row[1] for row in rows}
        new_columns = {
            "scoped_product_name": "VARCHAR",
            "theme_evidence_similarity_avg": "FLOAT",
            "theme_business_scope_similarity_avg": "FLOAT",
            "business_priority_similarities_json": "TEXT",
        }
        for col_name, col_type in new_columns.items():
            if col_name not in existing_columns:
                connection.execute(
                    text(f"ALTER TABLE theme ADD COLUMN {col_name} {col_type}")
                )
