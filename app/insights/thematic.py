from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from statistics import mean
from typing import Any, Dict, List, Sequence

from sqlmodel import Session

from app.core.config import get_settings
from app.core.dependencies import (
    get_bp_vector_store,
    get_embedding_provider,
    get_llm_provider,
    get_vector_store,
)
from app.db.crud import (
    add_theme_evidence,
    create_theme,
    get_latest_theme_run_id,
    list_business_priorities,
    list_documents_by_dataset,
)
from app.db.models import Theme, ThemeEvidence
from app.utils.ids import uuid4_str

logger = logging.getLogger(__name__)
settings = get_settings()


def run_thematic_analysis(
    *,
    session: Session,
    dataset_id: str,
    max_themes: int,
    top_k_per_theme: int,
    similarity_threshold: float,
    w_count: float,
    w_sim: float,
    product_name: str | None = None,
    w_biz: float = 0.0,
) -> Dict[str, Any]:
    logger.info(
        "thematic_run_start dataset_id=%s max_themes=%s top_k=%s threshold=%s w_count=%s w_sim=%s product_name=%s w_biz=%s",
        dataset_id,
        max_themes,
        top_k_per_theme,
        similarity_threshold,
        w_count,
        w_sim,
        product_name,
        w_biz,
    )
    documents = list_documents_by_dataset(session, dataset_id)
    if not documents:
        logger.warning("thematic_run_no_documents dataset_id=%s", dataset_id)
        return {"run_id": None, "theme_ids": [], "theme_count": 0}

    document_by_row = {document.row_id: document for document in documents}
    prompt_text = _load_theme_prompt()
    prompt_hash = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()[:16]

    llm = get_llm_provider()
    embedding_provider = get_embedding_provider()
    vector_store = get_vector_store()

    corpus_rows = [
        {
            "row_id": document.row_id,
            "rating": document.rating,
            "title": document.title or "",
            "text": document.text,
        }
        for document in documents
    ]
    batches = _build_review_batches(corpus_rows, max_chars=12000)
    logger.info(
        "thematic_batches_prepared dataset_id=%s batch_count=%s row_count=%s",
        dataset_id,
        len(batches),
        len(corpus_rows),
    )

    candidates: List[Dict[str, str]] = []
    for index, batch in enumerate(batches):
        extracted = _extract_candidate_themes(
            llm=llm,
            instruction=prompt_text,
            rows=batch,
            max_themes=max_themes,
        )
        logger.info(
            "thematic_batch_extracted dataset_id=%s batch_index=%s candidate_count=%s",
            dataset_id,
            index,
            len(extracted),
        )
        candidates.extend(extracted)

    merged_themes = _merge_themes(candidates, max_themes=max_themes)
    logger.info(
        "thematic_merge_complete dataset_id=%s merged_theme_count=%s",
        dataset_id,
        len(merged_themes),
    )

    theme_rows: List[Dict[str, Any]] = []
    for theme in merged_themes:
        query_text = f"Theme: {theme['name']}\nSummary: {theme['summary']}"
        query_embedding = embedding_provider.embed_texts([query_text])[0]
        results = vector_store.search(
            query_vector=query_embedding,
            top_k=top_k_per_theme,
            dataset_id=dataset_id,
            filters=None,
        )
        grouped_rows = group_row_evidence(results, similarity_threshold)

        evidence_rows: List[Dict[str, Any]] = []
        for row in grouped_rows:
            row_id = row["row_id"]
            document = document_by_row.get(row_id)
            if not document:
                continue
            evidence_rows.append(
                {
                    "row_id": row_id,
                    "similarity": row["similarity"],
                    "text": document.text,
                    "sentiment_label": document.sentiment_label,
                    "sentiment_confidence": document.sentiment_confidence,
                }
            )

        evidence_count = len(evidence_rows)
        avg_similarity = (
            mean(item["similarity"] for item in evidence_rows)
            if evidence_rows
            else 0.0
        )

        logger.info(
            "thematic_evidence_mapped dataset_id=%s theme=%s retrieved=%s filtered=%s avg_similarity=%.4f",
            dataset_id,
            theme["name"],
            len(results),
            evidence_count,
            avg_similarity,
        )

        theme_rows.append(
            {
                "name": theme["name"],
                "summary": theme["summary"],
                "evidence": evidence_rows,
                "evidence_count": evidence_count,
                "avg_similarity": avg_similarity,
                "query_embedding": query_embedding,
            }
        )

    # --- Business-scoped scoring (when product_name is provided) ---
    if product_name:
        bp_vector_store = get_bp_vector_store()
        bp_records = list_business_priorities(session, product_name)
        bp_names = {bp.id: bp.priority_name for bp in bp_records}

        for theme_row in theme_rows:
            qvec = theme_row["query_embedding"]
            bp_results = bp_vector_store.search(
                query_vector=qvec,
                top_k=max(len(bp_records), 10),
                product_name=product_name,
            )
            per_bp_sims: List[Dict[str, Any]] = []
            for hit in bp_results:
                payload = getattr(hit, "payload", None) or {}
                bp_id = payload.get("business_priority_id")
                bp_name = bp_names.get(bp_id, payload.get("priority_name", "unknown"))
                sim = float(getattr(hit, "score", 0.0) or 0.0)
                per_bp_sims.append({"priority_name": bp_name, "similarity_score": round(sim, 4)})

            per_bp_sims.sort(key=lambda x: -x["similarity_score"])
            biz_avg = mean(s["similarity_score"] for s in per_bp_sims) if per_bp_sims else 0.0
            theme_row["theme_evidence_similarity_avg"] = theme_row["avg_similarity"]
            theme_row["theme_business_scope_similarity_avg"] = round(biz_avg, 4)
            theme_row["business_priority_similarities"] = per_bp_sims

        logger.info(
            "thematic_business_scoring_complete dataset_id=%s product=%s bp_count=%s",
            dataset_id,
            product_name,
            len(bp_records),
        )

    scored_rows = build_theme_priority_records(theme_rows, w_count=w_count, w_sim=w_sim, w_biz=w_biz)
    run_id = uuid4_str()

    settings_blob = json.dumps(
        {
            "top_k_per_theme": top_k_per_theme,
            "similarity_threshold": similarity_threshold,
            "w_count": w_count,
            "w_sim": w_sim,
            "w_biz": w_biz,
            "product_name": product_name,
            "embedding_model": settings.ollama_embed_model,
            "prompt_hash": prompt_hash,
        }
    )

    created_theme_ids: List[str] = []
    for row in scored_rows:
        theme_model = Theme(
            run_id=run_id,
            dataset_id=dataset_id,
            name=row["name"],
            summary=row["summary"],
            priority_score=row["priority_score"],
            evidence_count=row["evidence_count"],
            avg_similarity=row["avg_similarity"],
            scoped_product_name=product_name,
            theme_evidence_similarity_avg=row.get("theme_evidence_similarity_avg"),
            theme_business_scope_similarity_avg=row.get("theme_business_scope_similarity_avg"),
            business_priority_similarities_json=(
                json.dumps(row["business_priority_similarities"])
                if row.get("business_priority_similarities") is not None
                else None
            ),
            settings_json=settings_blob,
        )
        theme_model = create_theme(session, theme_model)
        created_theme_ids.append(theme_model.id)

        evidence_models = [
            ThemeEvidence(
                theme_id=theme_model.id,
                run_id=run_id,
                dataset_id=dataset_id,
                row_id=item["row_id"],
                similarity=item["similarity"],
                sentiment_label=item.get("sentiment_label"),
                sentiment_confidence=item.get("sentiment_confidence"),
                text=item.get("text", ""),
            )
            for item in row["evidence"]
        ]
        add_theme_evidence(session, evidence_models)

    logger.info(
        "thematic_run_complete dataset_id=%s run_id=%s created_themes=%s",
        dataset_id,
        run_id,
        len(created_theme_ids),
    )

    return {
        "run_id": run_id,
        "theme_ids": created_theme_ids,
        "theme_count": len(created_theme_ids),
    }


def get_latest_run_id(session: Session, dataset_id: str) -> str | None:
    return get_latest_theme_run_id(session, dataset_id)


def group_row_evidence(
    results: Sequence[Any], similarity_threshold: float
) -> List[Dict[str, Any]]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for result in results:
        payload = getattr(result, "payload", None) or {}
        row_id = payload.get("row_id")
        if not row_id:
            continue
        similarity = float(getattr(result, "score", 0.0) or 0.0)
        existing = grouped.get(row_id)
        if existing is None or similarity > existing["similarity"]:
            grouped[row_id] = {"row_id": row_id, "similarity": similarity}

    filtered = [
        value
        for value in grouped.values()
        if value["similarity"] >= similarity_threshold
    ]
    filtered.sort(key=lambda item: (-item["similarity"], item["row_id"]))
    return filtered


def build_theme_priority_records(
    rows: Sequence[Dict[str, Any]], w_count: float, w_sim: float, w_biz: float = 0.0
) -> List[Dict[str, Any]]:
    max_evidence_count = max((row["evidence_count"] for row in rows), default=0)
    max_evidence_count = max(max_evidence_count, 1)

    scored = []
    for row in rows:
        count_norm = float(row["evidence_count"]) / float(max_evidence_count)
        sim_norm = float(row["avg_similarity"])
        biz_norm = float(row.get("theme_business_scope_similarity_avg", 0.0) or 0.0)
        raw = 100.0 * ((w_count * count_norm) + (w_sim * sim_norm) + (w_biz * biz_norm))
        priority = min(100.0, max(0.0, raw))
        scored.append(
            {
                **row,
                "count_norm": count_norm,
                "sim_norm": sim_norm,
                "biz_norm": biz_norm,
                "priority_score": round(priority, 4),
            }
        )

    scored.sort(
        key=lambda item: (
            -item["priority_score"],
            -item["evidence_count"],
            -item["avg_similarity"],
            item["name"].lower(),
        )
    )
    return scored


def _load_theme_prompt() -> str:
    root = Path(__file__).resolve().parents[2]
    prompt_path = root / "agent_instructions" / "slack_reviews.md"
    return prompt_path.read_text(encoding="utf-8")


def _build_review_batches(rows: Sequence[Dict[str, Any]], max_chars: int) -> List[List[Dict[str, Any]]]:
    batches: List[List[Dict[str, Any]]] = []
    current_batch: List[Dict[str, Any]] = []
    current_size = 0

    for row in rows:
        row_str = (
            f"ID: {row['row_id']}\n"
            f"Rating: {row.get('rating')}\n"
            f"Title: {row.get('title', '')}\n"
            f"Text: {row.get('text', '')}\n"
        )
        row_size = len(row_str)
        if current_batch and (current_size + row_size) > max_chars:
            batches.append(current_batch)
            current_batch = []
            current_size = 0
        current_batch.append(row)
        current_size += row_size

    if current_batch:
        batches.append(current_batch)
    return batches


def _extract_candidate_themes(
    *,
    llm,
    instruction: str,
    rows: Sequence[Dict[str, Any]],
    max_themes: int,
) -> List[Dict[str, str]]:
    reviews = []
    for row in rows:
        reviews.append(
            (
                f"ID: {row['row_id']}\n"
                f"Rating: {row.get('rating')}\n"
                f"Title: {row.get('title', '')}\n"
                f"Text: {row.get('text', '')}"
            )
        )

    user_prompt = (
        "Return STRICT JSON only with this schema: "
        '{"themes":[{"name":"...","summary":"..."}]}. '
        f"Return at most {max_themes} themes.\n\n"
        "Reviews:\n"
        + "\n\n".join(reviews)
    )
    raw = llm.generate(
        prompt=user_prompt,
        system_prompt=instruction,
        temperature=0.0,
    )
    return _parse_theme_json(raw)


def _parse_theme_json(raw: str) -> List[Dict[str, str]]:
    payload = raw.strip()
    start = payload.find("{")
    end = payload.rfind("}")
    if start != -1 and end != -1 and end > start:
        payload = payload[start : end + 1]

    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        logger.warning("thematic_json_parse_failed")
        return []

    themes = parsed.get("themes", []) if isinstance(parsed, dict) else []
    cleaned: List[Dict[str, str]] = []
    for theme in themes:
        if not isinstance(theme, dict):
            continue
        name = str(theme.get("name", "")).strip()
        summary = str(theme.get("summary", "")).strip()
        if not name:
            continue
        cleaned.append({"name": name, "summary": summary or name})
    return cleaned


def _merge_themes(candidates: Sequence[Dict[str, str]], max_themes: int) -> List[Dict[str, str]]:
    merged: Dict[str, Dict[str, str]] = {}
    for candidate in candidates:
        key = candidate["name"].strip().lower()
        if key not in merged:
            merged[key] = {
                "name": candidate["name"].strip(),
                "summary": candidate["summary"].strip(),
            }

    ordered = list(merged.values())
    ordered.sort(key=lambda item: item["name"].lower())
    return ordered[:max_themes]
