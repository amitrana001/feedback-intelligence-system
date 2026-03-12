import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.api.schemas import (
    ActionItemCreateRequest,
    ActionItemPriorityUpdateRequest,
    ActionItemResponse,
    BusinessPrioritySimilarityItem,
    ThemeDetailResponse,
    ThemeEvidenceItem,
    ThemeListItem,
    ThemeRunRequest,
    ThemeRunResponse,
)
from app.db.crud import (
    clear_action_items,
    create_action_item_from_theme,
    delete_action_item,
    get_action_item,
    get_latest_theme_run_id,
    get_theme,
    list_action_items,
    list_theme_evidence,
    list_themes_by_run,
    update_action_item_priority,
)
from app.db.session import get_session
from app.insights.thematic import run_thematic_analysis

logger = logging.getLogger(__name__)

# Threshold-based priority level mapping
_PRIORITY_THRESHOLDS = [
    (90, "Critical"),
    (80, "High"),
    (50, "Medium"),
]
_PRIORITY_DEFAULT = "Low"


def _priority_level(score: float) -> str:
    for threshold, label in _PRIORITY_THRESHOLDS:
        if score >= threshold:
            return label
    return _PRIORITY_DEFAULT

router = APIRouter()


@router.post("/datasets/{dataset_id}/themes/run", response_model=ThemeRunResponse)
def run_themes_route(
    dataset_id: str,
    request: ThemeRunRequest,
    session: Session = Depends(get_session),
):
    logger.info(
        "api_theme_run_start dataset_id=%s max_themes=%s top_k=%s threshold=%s",
        dataset_id,
        request.max_themes,
        request.top_k_per_theme,
        request.similarity_threshold,
    )
    result = run_thematic_analysis(
        session=session,
        dataset_id=dataset_id,
        max_themes=request.max_themes,
        top_k_per_theme=request.top_k_per_theme,
        similarity_threshold=request.similarity_threshold,
        w_count=request.w_count,
        w_sim=request.w_sim,
        product_name=request.product_name,
        w_biz=request.w_biz,
    )
    logger.info(
        "api_theme_run_complete dataset_id=%s run_id=%s theme_count=%s",
        dataset_id,
        result["run_id"],
        result["theme_count"],
    )
    return ThemeRunResponse(**result)


@router.get("/datasets/{dataset_id}/themes", response_model=List[ThemeListItem])
def list_themes_route(dataset_id: str, session: Session = Depends(get_session)):
    run_id = get_latest_theme_run_id(session, dataset_id)
    if not run_id:
        return []

    themes = list_themes_by_run(session, dataset_id, run_id)
    output: List[ThemeListItem] = []
    for theme in themes:
        evidence = list_theme_evidence(session, theme.id)
        row_ids = [item.row_id for item in evidence]
        preview = row_ids[:5]
        output.append(
            ThemeListItem(
                theme_id=theme.id,
                run_id=theme.run_id,
                dataset_id=theme.dataset_id,
                name=theme.name,
                summary=theme.summary,
                priority_score=theme.priority_score,
                priority_level=_priority_level(theme.priority_score),
                evidence_count=theme.evidence_count,
                avg_similarity=theme.avg_similarity,
                scoped_product_name=theme.scoped_product_name,
                theme_evidence_similarity_avg=theme.theme_evidence_similarity_avg,
                theme_business_scope_similarity_avg=theme.theme_business_scope_similarity_avg,
                supporting_row_ids_preview=preview,
                supporting_row_ids_count=len(row_ids),
            )
        )
    return output


@router.get("/themes/{theme_id}", response_model=ThemeDetailResponse)
def theme_detail_route(theme_id: str, session: Session = Depends(get_session)):
    theme = get_theme(session, theme_id)
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")

    evidence = list_theme_evidence(session, theme_id)
    parsed_settings = {}
    try:
        parsed_settings = json.loads(theme.settings_json or "{}")
    except json.JSONDecodeError:
        parsed_settings = {}

    bp_sims = None
    if theme.business_priority_similarities_json:
        try:
            raw_sims = json.loads(theme.business_priority_similarities_json)
            bp_sims = [BusinessPrioritySimilarityItem(**s) for s in raw_sims]
        except (json.JSONDecodeError, TypeError):
            bp_sims = None

    return ThemeDetailResponse(
        theme_id=theme.id,
        run_id=theme.run_id,
        dataset_id=theme.dataset_id,
        name=theme.name,
        summary=theme.summary,
        priority_score=theme.priority_score,
        priority_level=_priority_level(theme.priority_score),
        evidence_count=theme.evidence_count,
        avg_similarity=theme.avg_similarity,
        scoped_product_name=theme.scoped_product_name,
        theme_evidence_similarity_avg=theme.theme_evidence_similarity_avg,
        theme_business_scope_similarity_avg=theme.theme_business_scope_similarity_avg,
        business_priority_similarities=bp_sims,
        threshold=parsed_settings.get("similarity_threshold"),
        top_k_per_theme=parsed_settings.get("top_k_per_theme"),
        w_count=parsed_settings.get("w_count"),
        w_sim=parsed_settings.get("w_sim"),
        w_biz=parsed_settings.get("w_biz"),
        evidence=[
            ThemeEvidenceItem(
                row_id=item.row_id,
                similarity=item.similarity,
                sentiment_label=item.sentiment_label,
                sentiment_confidence=item.sentiment_confidence,
                text=item.text,
            )
            for item in evidence
        ],
    )


@router.post(
    "/themes/{theme_id}/action-items",
    response_model=ActionItemResponse,
)
def create_action_item_route(
    theme_id: str,
    request: ActionItemCreateRequest,
    session: Session = Depends(get_session),
):
    theme = get_theme(session, theme_id)
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found")

    evidence = list_theme_evidence(session, theme_id)
    row_ids = [item.row_id for item in evidence]
    action_item = create_action_item_from_theme(
        session,
        theme=theme,
        team_name=request.team_name,
        status=request.status or "open",
        priority_level=request.priority_level or "mid",
        evidence_row_ids=row_ids,
    )
    logger.info(
        "api_action_item_created theme_id=%s action_item_id=%s team=%s",
        theme_id,
        action_item.id,
        request.team_name,
    )
    return ActionItemResponse(
        action_item_id=action_item.id,
        dataset_id=action_item.dataset_id,
        theme_id=action_item.theme_id,
        title=action_item.title,
        description=action_item.description,
        team_name=action_item.team_name,
        priority_score=action_item.priority_score,
        priority_level=action_item.priority_level,
        evidence_row_ids=row_ids,
        status=action_item.status,
        created_at=action_item.created_at.isoformat(),
    )


@router.get(
    "/datasets/{dataset_id}/action-items",
    response_model=List[ActionItemResponse],
)
def list_action_items_route(dataset_id: str, session: Session = Depends(get_session)):
    rows = list_action_items(session, dataset_id)
    output = []
    for row in rows:
        try:
            evidence_row_ids = json.loads(row.evidence_row_ids_json or "[]")
        except json.JSONDecodeError:
            evidence_row_ids = []
        output.append(
            ActionItemResponse(
                action_item_id=row.id,
                dataset_id=row.dataset_id,
                theme_id=row.theme_id,
                title=row.title,
                description=row.description,
                team_name=row.team_name,
                priority_score=row.priority_score,
                priority_level=row.priority_level,
                evidence_row_ids=evidence_row_ids,
                status=row.status,
                created_at=row.created_at.isoformat(),
            )
        )
    return output


@router.get("/action-items/{action_item_id}", response_model=ActionItemResponse)
def action_item_detail_route(
    action_item_id: str, session: Session = Depends(get_session)
):
    row = get_action_item(session, action_item_id)
    if not row:
        raise HTTPException(status_code=404, detail="Action item not found")

    try:
        evidence_row_ids = json.loads(row.evidence_row_ids_json or "[]")
    except json.JSONDecodeError:
        evidence_row_ids = []

    return ActionItemResponse(
        action_item_id=row.id,
        dataset_id=row.dataset_id,
        theme_id=row.theme_id,
        title=row.title,
        description=row.description,
        team_name=row.team_name,
        priority_score=row.priority_score,
        priority_level=row.priority_level,
        evidence_row_ids=evidence_row_ids,
        status=row.status,
        created_at=row.created_at.isoformat(),
    )


@router.delete("/datasets/{dataset_id}/action-items")
def clear_action_items_route(dataset_id: str, session: Session = Depends(get_session)):
    deleted_count = clear_action_items(session, dataset_id)
    logger.info(
        "api_action_items_cleared dataset_id=%s deleted_count=%s",
        dataset_id,
        deleted_count,
    )
    return {"dataset_id": dataset_id, "deleted_count": deleted_count}


@router.delete("/action-items/{action_item_id}")
def delete_action_item_route(
    action_item_id: str, session: Session = Depends(get_session)
):
    deleted = delete_action_item(session, action_item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Action item not found")
    logger.info("api_action_item_deleted action_item_id=%s", action_item_id)
    return {"action_item_id": action_item_id, "deleted": True}


@router.patch(
    "/action-items/{action_item_id}/priority",
    response_model=ActionItemResponse,
)
def update_action_item_priority_route(
    action_item_id: str,
    request: ActionItemPriorityUpdateRequest,
    session: Session = Depends(get_session),
):
    allowed = {"low", "mid", "high", "critical"}
    priority_level = request.priority_level.strip().lower()
    if priority_level not in allowed:
        raise HTTPException(
            status_code=400,
            detail="priority_level must be one of: low, mid, high, critical",
        )
    row = update_action_item_priority(session, action_item_id, priority_level)
    if not row:
        raise HTTPException(status_code=404, detail="Action item not found")

    try:
        evidence_row_ids = json.loads(row.evidence_row_ids_json or "[]")
    except json.JSONDecodeError:
        evidence_row_ids = []

    logger.info(
        "api_action_item_priority_updated action_item_id=%s priority_level=%s",
        action_item_id,
        priority_level,
    )
    return ActionItemResponse(
        action_item_id=row.id,
        dataset_id=row.dataset_id,
        theme_id=row.theme_id,
        title=row.title,
        description=row.description,
        team_name=row.team_name,
        priority_score=row.priority_score,
        priority_level=row.priority_level,
        evidence_row_ids=evidence_row_ids,
        status=row.status,
        created_at=row.created_at.isoformat(),
    )
