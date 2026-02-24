from typing import Dict, List, Tuple

from app.core.config import get_settings
from app.llm.base import LLMProvider
from app.rag.prompt import SYSTEM_PROMPT

settings = get_settings()


def generate_answer(
    query: str, evidence: List[Dict[str, str]], llm: LLMProvider
) -> Tuple[str, List[Dict[str, str]], bool]:
    if not evidence:
        return _refuse(), [], True

    context_blocks = []
    citations = []
    for item in evidence:
        citations.append(
            {
                "dataset_id": item["dataset_id"],
                "row_id": item["row_id"],
                "doc_id": item["doc_id"],
                "chunk_id": item["chunk_id"],
            }
        )
        context_blocks.append(item["text"])

    prompt = (
        f"Question: {query}\n\n"
        "Context:\n"
        + "\n\n".join(context_blocks)
    )

    answer = llm.generate(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT,
        temperature=settings.rag_temperature,
    )
    if not answer:
        return _refuse(), citations, True
    return answer, citations, False


def _refuse() -> str:
    return (
        "I do not have enough evidence in the retrieved context to answer that. "
        "Please try rephrasing or ingest more data."
    )
