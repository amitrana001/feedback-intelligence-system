from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlmodel import Session

from app.core.dependencies import (
    get_bp_vector_store,
    get_embedding_provider,
    get_gemini_llm_provider,
    get_openai_llm_provider,
)
from app.db.crud import (
    bulk_create_business_priorities,
    create_business_priority,
    get_business_priority,
    update_business_priority,
)
from app.db.models import BusinessPriority
from app.utils.ids import uuid4_str
from app.utils.url_fetcher import fetch_resources

logger = logging.getLogger(__name__)

_AGENT_INSTRUCTION_PATH = (
    Path(__file__).resolve().parents[2] / "agent_instructions" / "business_priority.md"
)


def _load_agent_instruction() -> str:
    return _AGENT_INSTRUCTION_PATH.read_text(encoding="utf-8")


def _build_user_prompt(
    product_name: str,
    fetched_resources: List[Dict[str, object]] | None = None,
    raw_resource_urls: List[str] | None = None,
) -> str:
    parts = [
        f"Company / Product: {product_name}",
        "",
        "Return STRICT JSON only using the schema described in your instructions.",
    ]
    if fetched_resources:
        successful = [r for r in fetched_resources if r["success"]]
        failed = [r for r in fetched_resources if not r["success"]]
        if successful:
            parts.append("")
            parts.append("== Fetched Reference Content ==")
            for res in successful:
                parts.append(f"\n--- Source: {res['url']} ---")
                text = str(res["text"] or "")
                if len(text) > 6000:
                    text = text[:6000] + "\n[truncated]"
                parts.append(text)
        if failed:
            parts.append("")
            parts.append("== Additional Reference URLs (could not be fetched, use as hints) ==")
            for res in failed:
                parts.append(f"- {res['url']}")
    elif raw_resource_urls:
        parts.append("")
        parts.append("== User-Provided Reference URLs (use as hints for your web search) ==")
        for url in raw_resource_urls:
            parts.append(f"- {url}")

    return "\n".join(parts)


def _parse_extraction_response(raw: str) -> List[Dict[str, Any]]:
    payload = raw.strip()
    start = payload.find("{")
    end = payload.rfind("}")
    if start != -1 and end != -1 and end > start:
        payload = payload[start : end + 1]
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        logger.warning("business_scoping_json_parse_failed")
        return []
    priorities = parsed.get("business_priorities", []) if isinstance(parsed, dict) else []
    cleaned: List[Dict[str, Any]] = []
    for item in priorities:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        description = str(item.get("description", "")).strip()
        references = item.get("references", [])
        if not isinstance(references, list):
            references = []
        references = [str(r) for r in references if r]
        if not name:
            continue
        cleaned.append(
            {"name": name, "description": description or name, "references": references}
        )
    return cleaned


def _embed_and_upsert_priority(priority: BusinessPriority, session: Session) -> None:
    embedding_provider = get_embedding_provider()
    bp_vector_store = get_bp_vector_store()

    text_to_embed = f"{priority.priority_name}\n{priority.priority_description}"
    embeddings = embedding_provider.embed_texts([text_to_embed])
    if not embeddings:
        logger.warning("business_scoping_embedding_empty priority_id=%s", priority.id)
        return
    vector = embeddings[0]
    bp_vector_store.ensure_collection(len(vector))

    references = json.loads(priority.references_json) if priority.references_json else []
    payload = {
        "business_priority_id": priority.id,
        "product_name": priority.product_name,
        "priority_name": priority.priority_name,
        "source_type": priority.source_type,
        "references": references,
        "created_at": priority.created_at.isoformat(),
        "updated_at": priority.updated_at.isoformat(),
    }
    bp_vector_store.upsert_priority(priority.id, vector, payload)
    update_business_priority(session, priority.id, embedding_status="stored")


def extract_business_priorities(
    *,
    product_name: str,
    resources: Optional[List[str]],
    session: Session,
) -> Dict[str, Any]:
    logger.info("business_scoping_extract_start product=%s", product_name)
    instruction = _load_agent_instruction()

    fetched = None
    if resources:
        fetched = fetch_resources(resources)

    user_prompt = _build_user_prompt(
        product_name,
        fetched_resources=fetched,
        raw_resource_urls=resources if not fetched else None,
    )

    llm = get_openai_llm_provider()
    try:
        raw_response = llm.generate(
            prompt=user_prompt, system_prompt=instruction, temperature=0.1
        )
    except Exception as exc:
        logger.warning("openai_failed, falling back to gemini: %s", exc)
        gemini_llm = get_gemini_llm_provider()
        raw_response = gemini_llm.generate(
            prompt=user_prompt, system_prompt=instruction, temperature=0.1
        )

    parsed_priorities = _parse_extraction_response(raw_response)
    if not parsed_priorities:
        logger.warning("business_scoping_no_priorities product=%s", product_name)
        return {
            "product_name": product_name,
            "extraction_run_id": None,
            "priorities": [],
            "message": "No business priorities could be extracted. Try providing reference URLs.",
        }

    run_id = uuid4_str()
    priority_models: List[BusinessPriority] = []
    for item in parsed_priorities:
        model = BusinessPriority(
            product_name=product_name,
            priority_name=item["name"],
            priority_description=item["description"],
            references_json=json.dumps(item["references"]),
            source_type="auto",
            extraction_run_id=run_id,
            embedding_status="pending",
        )
        priority_models.append(model)

    created = bulk_create_business_priorities(session, priority_models)
    logger.info(
        "business_scoping_db_saved product=%s run_id=%s count=%s",
        product_name,
        run_id,
        len(created),
    )

    for priority in created:
        try:
            _embed_and_upsert_priority(priority, session)
        except Exception as exc:
            logger.error(
                "business_scoping_embed_failed priority_id=%s error=%s",
                priority.id,
                exc,
            )

    return {
        "product_name": product_name,
        "extraction_run_id": run_id,
        "priorities": [_priority_to_dict(p) for p in created],
    }


def save_manual_priority(
    *,
    product_name: str,
    priority_name: str,
    priority_description: str,
    references: Optional[List[str]],
    session: Session,
) -> Dict[str, Any]:
    model = BusinessPriority(
        product_name=product_name,
        priority_name=priority_name,
        priority_description=priority_description,
        references_json=json.dumps(references or []),
        source_type="manual",
        embedding_status="pending",
    )
    created = create_business_priority(session, model)
    try:
        _embed_and_upsert_priority(created, session)
    except Exception as exc:
        logger.error(
            "business_scoping_manual_embed_failed priority_id=%s error=%s",
            created.id,
            exc,
        )
    return _priority_to_dict(created)


def update_priority(
    *,
    priority_id: str,
    priority_name: Optional[str],
    priority_description: Optional[str],
    references: Optional[List[str]],
    session: Session,
) -> Optional[Dict[str, Any]]:
    refs_json = json.dumps(references) if references is not None else None
    updated = update_business_priority(
        session,
        priority_id,
        priority_name=priority_name,
        priority_description=priority_description,
        references_json=refs_json,
        source_type="edited",
        embedding_status="pending",
    )
    if not updated:
        return None
    try:
        _embed_and_upsert_priority(updated, session)
    except Exception as exc:
        logger.error(
            "business_scoping_update_embed_failed priority_id=%s error=%s",
            updated.id,
            exc,
        )
    return _priority_to_dict(updated)


def _priority_to_dict(p: BusinessPriority) -> Dict[str, Any]:
    return {
        "id": p.id,
        "product_name": p.product_name,
        "priority_name": p.priority_name,
        "priority_description": p.priority_description,
        "references": json.loads(p.references_json) if p.references_json else [],
        "source_type": p.source_type,
        "extraction_run_id": p.extraction_run_id,
        "embedding_status": p.embedding_status,
        "is_active": p.is_active,
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat(),
    }
