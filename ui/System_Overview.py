from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
	sys.path.append(str(PROJECT_ROOT))

from ui.components.layout import render_sidebar_dataset_selector, render_top_header
from ui.state.session import init_state

st.set_page_config(page_title="System Overview", page_icon="📊", layout="wide")
init_state()
render_sidebar_dataset_selector()

# ---- Purple page headings only ----
st.markdown(
    """
    <style>
    h1 {
        color: #7C3AED !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Feedback Intelligence System")
st.write(
    "A local product analytics tool that transforms raw customer feedback into actionable insights. "
    "Upload feedback data, automatically extract themes and sentiment, explore evidence with "
    "natural-language queries, and track prioritized action items — all grounded in your data."
)

st.divider()

st.markdown("## Executive Workflow")
col1, col2, col3, col4 = st.columns(4)
col1.markdown("1. **Data Ingestion**")
col1.caption("Upload feedback data and validate quality.")
col2.markdown("2. **Insights Dashboard**")
col2.caption("Review sentiment, themes, and top priorities.")
col3.markdown("3. **Evidence Explorer**")
col3.caption("Ask questions and inspect grounded evidence.")
col4.markdown("4. **Action Items**")
col4.caption("Track prioritized backlog items by team.")

st.divider()
st.markdown("### Navigation")
st.info("Use the left sidebar to move across Data Ingestion, Evidence Explorer, Insights Dashboard, Action Items, and Settings.")

st.markdown("### Trust & Transparency")
st.write("All answers and insights are grounded in backend evidence and citations. This UI does not alter backend processing behavior.")
