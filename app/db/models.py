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
    sentiment_label: Optional[str] = Field(default=None, index=True)
    sentiment_confidence: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Chunk(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    dataset_id: str = Field(index=True)
    doc_id: str = Field(index=True)
    row_id: str = Field(index=True)
    chunk_index: int
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Theme(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    run_id: str = Field(index=True)
    dataset_id: str = Field(index=True)
    name: str = Field(index=True)
    summary: str
    priority_score: float = 0.0
    evidence_count: int = 0
    avg_similarity: float = 0.0
    scoped_product_name: Optional[str] = Field(default=None, index=True)
    theme_evidence_similarity_avg: Optional[float] = None
    theme_business_scope_similarity_avg: Optional[float] = None
    business_priority_similarities_json: Optional[str] = Field(default=None)
    settings_json: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ThemeEvidence(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    theme_id: str = Field(index=True)
    run_id: str = Field(index=True)
    dataset_id: str = Field(index=True)
    row_id: str = Field(index=True)
    similarity: float
    sentiment_label: Optional[str] = None
    sentiment_confidence: Optional[float] = None
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ActionItem(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    dataset_id: str = Field(index=True)
    theme_id: Optional[str] = Field(default=None, index=True)
    title: str
    description: str
    team_name: str
    priority_score: float
    priority_level: str = Field(default="mid", index=True)
    evidence_row_ids_json: str
    status: str = Field(default="open", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BusinessPriority(SQLModel, table=True):
    id: str = Field(default_factory=uuid4_str, primary_key=True)
    product_name: str = Field(index=True)
    priority_name: str
    priority_description: str
    references_json: str = Field(default="[]")
    source_type: str = Field(default="auto", index=True)
    extraction_run_id: Optional[str] = Field(default=None, index=True)
    embedding_status: str = Field(default="pending")
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
