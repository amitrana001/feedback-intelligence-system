from __future__ import annotations

from typing import Any

import streamlit as st

from ui.services import api_client


@st.cache_data(ttl=30)
def cached_datasets() -> list[dict[str, Any]]:
    return api_client.list_datasets()


@st.cache_data(ttl=30)
def cached_sentiment_insights(dataset_id: str, top_n: int) -> dict[str, Any]:
    return api_client.get_sentiment_insights(dataset_id, top_n)


@st.cache_data(ttl=30)
def cached_themes(dataset_id: str) -> list[dict[str, Any]]:
    return api_client.list_themes(dataset_id)


@st.cache_data(ttl=30)
def cached_theme_detail(theme_id: str) -> dict[str, Any]:
    return api_client.get_theme_detail(theme_id)


@st.cache_data(ttl=30)
def cached_action_items(dataset_id: str) -> list[dict[str, Any]]:
    return api_client.list_action_items(dataset_id)


@st.cache_data(ttl=30)
def cached_action_item_detail(action_item_id: str) -> dict[str, Any]:
    return api_client.get_action_item_detail(action_item_id)


def invalidate_all_cache() -> None:
    st.cache_data.clear()


@st.cache_data(ttl=30)
def cached_business_priorities(product_name: str) -> list[dict[str, Any]]:
    return api_client.list_business_priorities(product_name)


@st.cache_data(ttl=30)
def cached_scoped_products() -> list[str]:
    return api_client.list_scoped_products()
