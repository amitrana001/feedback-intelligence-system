from typing import List, Optional

from pydantic import BaseModel


class IngestResponse(BaseModel):
    dataset_id: str
    rows_processed: int
    chunks_created: int
    errors: List[str]


class DatasetOut(BaseModel):
    id: str
    name: str
    rows: int
    chunks: int
    created_at: str


class QueryFilters(BaseModel):
    rating_min: Optional[float] = None
    rating_max: Optional[float] = None
    timestamp_start: Optional[str] = None
    timestamp_end: Optional[str] = None


class QueryRequest(BaseModel):
    dataset_id: str
    query: str
    top_k: int = 5
    filters: Optional[QueryFilters] = None


class EvidenceItem(BaseModel):
    dataset_id: str
    row_id: str
    doc_id: str
    chunk_id: str
    snippet: str
    score: float


class Citation(BaseModel):
    dataset_id: str
    row_id: str
    doc_id: str
    chunk_id: str


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    evidence: List[EvidenceItem]
    refused: bool
