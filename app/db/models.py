from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel

from app.utils.ids import uuid4_str


class Dataset(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    rows: int = 0
    chunks: int = 0
    store_raw_text: bool = False


class Document(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    dataset_id: str = Field(index=True)
    row_id: str = Field(index=True)
    title: Optional[str] = None
    text: str
    text_raw: Optional[str] = None
    rating: Optional[float] = None
    timestamp: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Chunk(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    dataset_id: str = Field(index=True)
    doc_id: str = Field(index=True)
    row_id: str = Field(index=True)
    chunk_index: int
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
