from __future__ import annotations

from typing import Any

import streamlit as st


DEFAULT_THEME_PARAMS = {
    "max_themes": 15,
    "top_k_per_theme": 5,
    "similarity_threshold": 0.50,
    "w_count": 0.0,
    "w_sim": 0.3,
}


def init_state() -> None:
    st.session_state.setdefault("selected_dataset_id", None)
    st.session_state.setdefault("selected_dataset_name", None)
    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("chat_dataset_id", None)
    st.session_state.setdefault("selected_theme_id", None)
    st.session_state.setdefault("selected_action_item_id", None)
    st.session_state.setdefault("last_run_status", "Idle")
    st.session_state.setdefault("last_run_time", "—")
    st.session_state.setdefault("theme_params", DEFAULT_THEME_PARAMS.copy())
    st.session_state.setdefault("settings_top_k_default", 5)
    st.session_state.setdefault("settings_sentiment_n_default", 3)
    st.session_state.setdefault("business_scoping_product_name", None)


def set_status(status: str) -> None:
    st.session_state["last_run_status"] = status


def set_last_run_time(value: str) -> None:
    st.session_state["last_run_time"] = value


def set_selected_dataset(dataset_id: str | None) -> None:
    if st.session_state.get("selected_dataset_id") != dataset_id:
        st.session_state["selected_dataset_id"] = dataset_id
        st.session_state["selected_theme_id"] = None
        st.session_state["selected_action_item_id"] = None


def clear_chat() -> None:
    st.session_state["chat_history"] = []


def reset_chat_for_dataset(dataset_id: str | None) -> None:
    if not dataset_id:
        return
    if st.session_state.get("chat_dataset_id") != dataset_id:
        st.session_state["chat_dataset_id"] = dataset_id
        clear_chat()


def get_theme_param(key: str, fallback: Any) -> Any:
    return st.session_state.get("theme_params", {}).get(key, fallback)


def set_theme_param(key: str, value: Any) -> None:
    params = st.session_state.get("theme_params", DEFAULT_THEME_PARAMS.copy())
    params[key] = value
    st.session_state["theme_params"] = params
