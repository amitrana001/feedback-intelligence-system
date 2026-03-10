from __future__ import annotations

from datetime import datetime

import streamlit as st

from ui.services.api_client import ApiError
from ui.services.cache import cached_datasets
from ui.state.session import set_selected_dataset


def render_sidebar_dataset_selector() -> tuple[str | None, list[dict]]:
    st.sidebar.markdown("## Workspace")
    datasets: list[dict] = []
    try:
        datasets = cached_datasets()
    except ApiError as exc:
        st.sidebar.error(f"Could not load datasets: {exc}")

    if not datasets:
        st.sidebar.info("No dataset selected")
        set_selected_dataset(None)
        st.session_state["selected_dataset_name"] = None
        return None, []

    options = {d["name"]: d["id"] for d in datasets}
    selected_dataset = st.session_state.get("selected_dataset_id")
    default_index = 0
    if selected_dataset in options.values():
        default_index = list(options.values()).index(selected_dataset)

    label = st.sidebar.selectbox(
        "Selected dataset",
        list(options.keys()),
        index=default_index,
        key="global_dataset_selector",
    )
    dataset_id = options[label]
    set_selected_dataset(dataset_id)
    st.session_state["selected_dataset_name"] = label
    return dataset_id, datasets


def stamp_status(status: str) -> None:
    st.session_state["last_run_status"] = status
    st.session_state["last_run_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def render_top_header(page_title: str, show_generate_button: bool = False) -> bool:
    """Simplified page header — title + optional generate button."""
    # Purple page headings on every page
    st.markdown(
        "<style>h1 { color: #7C3AED !important; }</style>",
        unsafe_allow_html=True,
    )
    left, action = st.columns([3, 1])
    with left:
        st.title(page_title)
        st.caption("Executive-ready product feedback intelligence")
    with action:
        run_clicked = False
        if show_generate_button:
            run_clicked = st.button("Generate Insights", use_container_width=True)
    st.divider()
    return run_clicked


def render_empty_state(message: str) -> None:
    st.info(message)
