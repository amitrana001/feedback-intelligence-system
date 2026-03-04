from dataclasses import dataclass
from typing import Any, Dict

from app.insights.thematic import build_theme_priority_records, group_row_evidence


@dataclass
class FakeResult:
    score: float
    payload: Dict[str, Any]


def test_priority_sorting_reproducibility():
    rows = [
        {
            "name": "Theme A",
            "summary": "A",
            "evidence": [{"row_id": "r1", "similarity": 0.8}],
            "evidence_count": 1,
            "avg_similarity": 0.8,
        },
        {
            "name": "Theme B",
            "summary": "B",
            "evidence": [{"row_id": "r2", "similarity": 0.7}, {"row_id": "r3", "similarity": 0.6}],
            "evidence_count": 2,
            "avg_similarity": 0.65,
        },
    ]

    first = build_theme_priority_records(rows, w_count=0.7, w_sim=0.3)
    second = build_theme_priority_records(rows, w_count=0.7, w_sim=0.3)

    assert [item["name"] for item in first] == [item["name"] for item in second]
    assert [item["priority_score"] for item in first] == [item["priority_score"] for item in second]


def test_evidence_filtering_by_similarity_threshold():
    results = [
        FakeResult(score=0.4, payload={"row_id": "r1"}),
        FakeResult(score=0.9, payload={"row_id": "r1"}),
        FakeResult(score=0.34, payload={"row_id": "r2"}),
        FakeResult(score=0.5, payload={"row_id": "r3"}),
    ]

    filtered = group_row_evidence(results, similarity_threshold=0.35)

    assert len(filtered) == 2
    assert filtered[0]["row_id"] == "r1"
    assert filtered[0]["similarity"] == 0.9
    assert filtered[1]["row_id"] == "r3"
