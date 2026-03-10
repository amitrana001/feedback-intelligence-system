from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from ui.components.layout import render_sidebar_dataset_selector, render_top_header
from ui.state.session import init_state

st.set_page_config(page_title="Settings", layout="wide")
init_state()
render_sidebar_dataset_selector()
render_top_header("Settings")

st.markdown("### UI Preferences")
st.caption("UI-only controls. These do not change backend behavior.")

st.session_state["settings_top_k_default"] = st.slider(
    "Default evidence depth",
    min_value=1,
    max_value=10,
    value=st.session_state.get("settings_top_k_default", 5),
)
st.session_state["settings_sentiment_n_default"] = st.slider(
    "Default top reviews per sentiment",
    min_value=1,
    max_value=20,
    value=st.session_state.get("settings_sentiment_n_default", 3),
)

st.success("Preferences saved for this session.")
