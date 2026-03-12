from __future__ import annotations

import os
from typing import Any

import requests

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


class ApiError(RuntimeError):
    pass


def _parse_response(response: requests.Response) -> Any:
    if response.status_code >= 400:
        raise ApiError(response.text)
    if response.content:
        return response.json()
    return None


def list_datasets() -> list[dict[str, Any]]:
    response = requests.get(f"{API_BASE_URL}/datasets", timeout=30)
    return _parse_response(response)


def ingest_dataset(file_name: str, file_bytes: bytes, dataset_name: str) -> dict[str, Any]:
    files = {"file": (file_name, file_bytes, "text/csv")}
    data = {"dataset_name": dataset_name}
    response = requests.post(
        f"{API_BASE_URL}/datasets/ingest",
        files=files,
        data=data,
        timeout=300,
    )
    return _parse_response(response)


def delete_dataset(dataset_id: str) -> dict[str, Any]:
    response = requests.delete(f"{API_BASE_URL}/datasets/{dataset_id}", timeout=60)
    return _parse_response(response)


def query_evidence(payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(f"{API_BASE_URL}/query", json=payload, timeout=120)
    return _parse_response(response)


def get_sentiment_insights(dataset_id: str, top_n: int) -> dict[str, Any]:
    response = requests.get(
        f"{API_BASE_URL}/datasets/{dataset_id}/insights/sentiment",
        params={"top_n": top_n},
        timeout=60,
    )
    return _parse_response(response)


def run_thematic_analysis(dataset_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(
        f"{API_BASE_URL}/datasets/{dataset_id}/themes/run",
        json=payload,
        timeout=300,
    )
    return _parse_response(response)


def list_themes(dataset_id: str) -> list[dict[str, Any]]:
    response = requests.get(f"{API_BASE_URL}/datasets/{dataset_id}/themes", timeout=120)
    return _parse_response(response)


def get_theme_detail(theme_id: str) -> dict[str, Any]:
    response = requests.get(f"{API_BASE_URL}/themes/{theme_id}", timeout=120)
    return _parse_response(response)


def create_action_item(theme_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(
        f"{API_BASE_URL}/themes/{theme_id}/action-items",
        json=payload,
        timeout=120,
    )
    return _parse_response(response)


def list_action_items(dataset_id: str) -> list[dict[str, Any]]:
    response = requests.get(
        f"{API_BASE_URL}/datasets/{dataset_id}/action-items",
        timeout=120,
    )
    return _parse_response(response)


def get_action_item_detail(action_item_id: str) -> dict[str, Any]:
    response = requests.get(f"{API_BASE_URL}/action-items/{action_item_id}", timeout=60)
    return _parse_response(response)


def clear_action_items(dataset_id: str) -> dict[str, Any]:
    response = requests.delete(
        f"{API_BASE_URL}/datasets/{dataset_id}/action-items",
        timeout=120,
    )
    return _parse_response(response)


def delete_action_item(action_item_id: str) -> dict[str, Any]:
    response = requests.delete(f"{API_BASE_URL}/action-items/{action_item_id}", timeout=60)
    return _parse_response(response)


def update_action_item_priority(action_item_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.patch(
        f"{API_BASE_URL}/action-items/{action_item_id}/priority",
        json=payload,
        timeout=60,
    )
    return _parse_response(response)


# ---------------------------------------------------------------------------
# Business Scoping
# ---------------------------------------------------------------------------


def extract_business_priorities(payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(
        f"{API_BASE_URL}/business-scoping/extract",
        json=payload,
        timeout=300,
    )
    return _parse_response(response)


def list_business_priorities(product_name: str) -> list[dict[str, Any]]:
    response = requests.get(
        f"{API_BASE_URL}/business-scoping/priorities",
        params={"product_name": product_name},
        timeout=30,
    )
    return _parse_response(response)


def create_business_priority(payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.post(
        f"{API_BASE_URL}/business-scoping/priorities",
        json=payload,
        timeout=60,
    )
    return _parse_response(response)


def update_business_priority(priority_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    response = requests.patch(
        f"{API_BASE_URL}/business-scoping/priorities/{priority_id}",
        json=payload,
        timeout=60,
    )
    return _parse_response(response)


def delete_business_priority(priority_id: str) -> dict[str, Any]:
    response = requests.delete(
        f"{API_BASE_URL}/business-scoping/priorities/{priority_id}",
        timeout=60,
    )
    return _parse_response(response)


def list_scoped_products() -> list[str]:
    response = requests.get(
        f"{API_BASE_URL}/business-scoping/products", timeout=30
    )
    return _parse_response(response)
