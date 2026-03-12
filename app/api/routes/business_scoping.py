from __future__ import annotations

import json
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.api.schemas import (
    BusinessPriorityCreateRequest,
    BusinessPriorityOut,
    BusinessPriorityUpdateRequest,
    BusinessScopingExtractRequest,
    BusinessScopingExtractResponse,
)
from app.db.crud import (
    delete_business_priority,
    get_business_priority,
    list_business_priorities,
    list_product_names,
)
from app.db.session import get_session
from app.services.business_scoping import (
    extract_business_priorities,
    save_manual_priority,
    update_priority,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/business-scoping")


def _to_out(p) -> BusinessPriorityOut:
    refs = json.loads(p.references_json) if p.references_json else []
    return BusinessPriorityOut(
        id=p.id,
        product_name=p.product_name,
        priority_name=p.priority_name,
        priority_description=p.priority_description,
        references=refs,
        source_type=p.source_type,
        extraction_run_id=p.extraction_run_id,
        embedding_status=p.embedding_status,
        is_active=p.is_active,
        created_at=p.created_at.isoformat(),
        updated_at=p.updated_at.isoformat(),
    )


@router.post("/extract", response_model=BusinessScopingExtractResponse)
def trigger_extraction(
    body: BusinessScopingExtractRequest,
    session: Session = Depends(get_session),
):
    logger.info("api_business_scoping_extract product=%s", body.product_name)
    result = extract_business_priorities(
        product_name=body.product_name,
        resources=body.resources,
        session=session,
    )
    priorities_out: List[BusinessPriorityOut] = []
    for p_dict in result.get("priorities", []):
        priorities_out.append(BusinessPriorityOut(**p_dict))
    return BusinessScopingExtractResponse(
        product_name=result["product_name"],
        extraction_run_id=result.get("extraction_run_id"),
        priorities=priorities_out,
        message=result.get("message"),
    )


@router.get("/priorities", response_model=List[BusinessPriorityOut])
def list_priorities(
    product_name: str,
    session: Session = Depends(get_session),
):
    rows = list_business_priorities(session, product_name)
    return [_to_out(r) for r in rows]


@router.get("/priorities/{priority_id}", response_model=BusinessPriorityOut)
def get_priority(
    priority_id: str,
    session: Session = Depends(get_session),
):
    row = get_business_priority(session, priority_id)
    if not row:
        raise HTTPException(status_code=404, detail="Business priority not found")
    return _to_out(row)


@router.post("/priorities", response_model=BusinessPriorityOut)
def create_priority(
    body: BusinessPriorityCreateRequest,
    session: Session = Depends(get_session),
):
    result = save_manual_priority(
        product_name=body.product_name,
        priority_name=body.priority_name,
        priority_description=body.priority_description,
        references=body.references,
        session=session,
    )
    return BusinessPriorityOut(**result)


@router.patch("/priorities/{priority_id}", response_model=BusinessPriorityOut)
def patch_priority(
    priority_id: str,
    body: BusinessPriorityUpdateRequest,
    session: Session = Depends(get_session),
):
    result = update_priority(
        priority_id=priority_id,
        priority_name=body.priority_name,
        priority_description=body.priority_description,
        references=body.references,
        session=session,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Business priority not found")
    return BusinessPriorityOut(**result)


@router.delete("/priorities/{priority_id}")
def remove_priority(
    priority_id: str,
    session: Session = Depends(get_session),
):
    deleted = delete_business_priority(session, priority_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Business priority not found")
    return {"detail": "Business priority deactivated", "priority_id": priority_id}


@router.get("/products", response_model=List[str])
def get_products(session: Session = Depends(get_session)):
    return list_product_names(session)
