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


class SentimentReviewItem(BaseModel):
    row_id: str
    doc_id: str
    text: str
    rating: Optional[float] = None
    confidence: float


class SentimentInsightsResponse(BaseModel):
    dataset_id: str
    top_n: int
    positive: List[SentimentReviewItem]
    neutral: List[SentimentReviewItem]
    negative: List[SentimentReviewItem]


class ThemeRunRequest(BaseModel):
    max_themes: int = 20
    top_k_per_theme: int = 50
    similarity_threshold: float = 0.35
    w_count: float = 0.7
    w_sim: float = 0.3
    product_name: Optional[str] = None
    w_biz: float = 0.0


class ThemeRunResponse(BaseModel):
    run_id: Optional[str]
    theme_count: int
    theme_ids: List[str]


class BusinessPrioritySimilarityItem(BaseModel):
    priority_name: str
    similarity_score: float


class ThemeListItem(BaseModel):
    theme_id: str
    run_id: str
    dataset_id: str
    name: str
    summary: str
    priority_score: float
    priority_level: str = ""
    evidence_count: int
    avg_similarity: float
    scoped_product_name: Optional[str] = None
    theme_evidence_similarity_avg: Optional[float] = None
    theme_business_scope_similarity_avg: Optional[float] = None
    supporting_row_ids_preview: List[str]
    supporting_row_ids_count: int


class ThemeEvidenceItem(BaseModel):
    row_id: str
    similarity: float
    sentiment_label: Optional[str] = None
    sentiment_confidence: Optional[float] = None
    text: str


class ThemeDetailResponse(BaseModel):
    theme_id: str
    run_id: str
    dataset_id: str
    name: str
    summary: str
    priority_score: float
    priority_level: str = ""
    evidence_count: int
    avg_similarity: float
    scoped_product_name: Optional[str] = None
    theme_evidence_similarity_avg: Optional[float] = None
    theme_business_scope_similarity_avg: Optional[float] = None
    business_priority_similarities: Optional[List[BusinessPrioritySimilarityItem]] = None
    threshold: Optional[float] = None
    top_k_per_theme: Optional[int] = None
    w_count: Optional[float] = None
    w_sim: Optional[float] = None
    w_biz: Optional[float] = None
    evidence: List[ThemeEvidenceItem]


class ActionItemCreateRequest(BaseModel):
    team_name: str
    status: Optional[str] = "open"
    priority_level: Optional[str] = "mid"


class ActionItemPriorityUpdateRequest(BaseModel):
    priority_level: str


class ActionItemResponse(BaseModel):
    action_item_id: str
    dataset_id: str
    theme_id: Optional[str]
    title: str
    description: str
    team_name: str
    priority_score: float
    priority_level: str
    evidence_row_ids: List[str]
    status: str
    created_at: str


# ---------------------------------------------------------------------------
# Business Scoping
# ---------------------------------------------------------------------------


class BusinessScopingExtractRequest(BaseModel):
    product_name: str
    resources: Optional[List[str]] = None


class BusinessPriorityOut(BaseModel):
    id: str
    product_name: str
    priority_name: str
    priority_description: str
    references: List[str]
    source_type: str
    extraction_run_id: Optional[str] = None
    embedding_status: str
    is_active: bool
    created_at: str
    updated_at: str


class BusinessScopingExtractResponse(BaseModel):
    product_name: str
    extraction_run_id: Optional[str] = None
    priorities: List[BusinessPriorityOut]
    message: Optional[str] = None


class BusinessPriorityCreateRequest(BaseModel):
    product_name: str
    priority_name: str
    priority_description: str
    references: Optional[List[str]] = None


class BusinessPriorityUpdateRequest(BaseModel):
    priority_name: Optional[str] = None
    priority_description: Optional[str] = None
    references: Optional[List[str]] = None
