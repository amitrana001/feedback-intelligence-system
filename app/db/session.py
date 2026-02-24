import os
from sqlmodel import SQLModel, create_engine, Session

from app.core.config import get_settings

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


def get_engine():
    return create_engine(settings.db_url, echo=False)


def get_session():
    engine = get_engine()
    with Session(engine) as session:
        yield session
