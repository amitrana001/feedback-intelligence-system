from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from ui.components.layout import render_empty_state, render_sidebar_dataset_selector, render_top_header, stamp_status
from ui.services.api_client import ApiError, delete_dataset, ingest_dataset
from ui.services.cache import cached_datasets, invalidate_all_cache
from ui.state.session import init_state

st.set_page_config(page_title="Data Ingestion", layout="wide")
init_state()
render_sidebar_dataset_selector()
render_top_header("Data Ingestion")

st.markdown("### Step 1 — Upload dataset")
col_input, col_button = st.columns([3, 1])
with col_input:
    dataset_name = st.text_input("Dataset name", value="Customer Feedback")
    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
with col_button:
    start_ingest = st.button("Ingest Dataset", disabled=uploaded_file is None, use_container_width=True)

if start_ingest and uploaded_file is not None:
    try:
        with st.spinner("Ingesting dataset..."):
            result = ingest_dataset(uploaded_file.name, uploaded_file.getvalue(), dataset_name)
        invalidate_all_cache()
        stamp_status("Ingestion complete")
        st.success("Dataset ingested successfully.")
        st.session_state["selected_dataset_id"] = result.get("dataset_id")
        if result.get("errors"):
            st.warning("Ingestion completed with warnings.")
            for err in result.get("errors", []):
                st.error(err)
    except ApiError as exc:
        stamp_status("Ingestion failed")
        st.error(f"Could not ingest dataset: {exc}")

st.markdown("### Step 2 — Confirm schema preview")
if uploaded_file is not None:
    try:
        preview_df = pd.read_csv(uploaded_file).head(5)
        st.dataframe(preview_df, use_container_width=True)
    except Exception:
        st.info("Unable to preview file. Continue ingestion to validate schema.")
else:
    st.caption("Upload a CSV file to preview the first 5 rows.")

st.markdown("### Step 3 — Ingestion status")
st.caption(f"Last run: {st.session_state.get('last_run_time', '—')} | Status: {st.session_state.get('last_run_status', 'Idle')}")

st.divider()
st.markdown("## Dataset Library")

try:
    datasets = cached_datasets()
except ApiError as exc:
    st.error(f"Could not load dataset library: {exc}")
    datasets = []

if not datasets:
    render_empty_state("No datasets available")
else:
    for item in datasets:
        with st.container(border=True):
            c1, c2, c3, c4, c5 = st.columns([2.2, 1.2, 1.2, 1, 1])
            c1.markdown(f"**{item.get('name')}**")
            c2.caption(f"Created: {item.get('created_at', '—')}")
            c3.caption(f"Rows: {item.get('rows', 0):,}")
            if c4.button("Select", key=f"select_dataset_{item['id']}"):
                st.session_state["selected_dataset_id"] = item["id"]
                st.toast("Dataset selected")
            if c5.button("Delete", key=f"delete_dataset_{item['id']}"):
                try:
                    delete_dataset(item["id"])
                    invalidate_all_cache()
                    stamp_status("Dataset deleted")
                    st.toast("Dataset deleted")
                    st.rerun()
                except ApiError as exc:
                    st.error(f"Delete failed: {exc}")
