from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from ui.components.formatters import score, truncate
from ui.components.layout import render_empty_state, render_sidebar_dataset_selector, render_top_header, stamp_status
from ui.services.api_client import ApiError, query_evidence
from ui.state.session import clear_chat, init_state, reset_chat_for_dataset

st.set_page_config(page_title="Evidence Explorer", layout="wide")
init_state()
dataset_id, _ = render_sidebar_dataset_selector()
render_top_header("Evidence Explorer")

if not dataset_id:
    render_empty_state("No dataset selected")
    st.stop()

reset_chat_for_dataset(dataset_id)

presets = [
    "Ask about notifications",
    "Top crashes/performance",
    "Login / auth issues",
]

left, right = st.columns([1.3, 1])
with left:
    st.markdown("### Query & answer")
    top_k = st.slider("Evidence depth", min_value=1, max_value=10, value=st.session_state.get("settings_top_k_default", 5))

    preset_cols = st.columns(len(presets))
    for idx, text in enumerate(presets):
        if preset_cols[idx].button(text, key=f"preset_{idx}"):
            st.session_state["pending_prompt"] = text

    if st.button("New conversation"):
        clear_chat()

    prompt = st.chat_input("Ask a product question")
    if not prompt:
        prompt = st.session_state.pop("pending_prompt", None)

    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        payload = {"dataset_id": dataset_id, "query": prompt, "top_k": top_k}
        try:
            with st.spinner("Gathering grounded evidence..."):
                result = query_evidence(payload)
            stamp_status("Query complete")
            answer = result.get("answer", "")
            evidence = result.get("evidence", [])
            citations = result.get("citations", [])
            st.session_state.chat_history.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "evidence": evidence,
                    "citations": citations,
                    "refused": result.get("refused", False),
                }
            )
            st.rerun()
        except ApiError as exc:
            st.error(f"Search failed: {exc}")

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message.get("content", ""))
            if message["role"] == "assistant" and message.get("refused"):
                st.warning("The model could not find enough grounded evidence for a strong answer.")

with right:
    st.markdown("### Ranked evidence")
    last_assistant = next(
        (m for m in reversed(st.session_state.chat_history) if m["role"] == "assistant"),
        None,
    )
    evidence = (last_assistant or {}).get("evidence", [])
    citations = (last_assistant or {}).get("citations", [])

    if not evidence:
        render_empty_state("No evidence yet. Ask a question to see ranked supporting snippets.")
    else:
        for index, ev in enumerate(evidence, start=1):
            with st.container(border=True):
                h1, h2, h3 = st.columns([1, 1, 2.3])
                h1.caption(f"Row: {ev.get('row_id')}")
                h2.caption(f"Similarity: {score(ev.get('score', 0), 3)}")
                h3.caption(f"Chunk: {ev.get('chunk_id')}")
                st.caption("Sentiment: unavailable from query evidence payload")
                st.write(truncate(ev.get("snippet", ""), 220))
                full_text = ev.get("snippet", "")
                with st.expander("Expand snippet"):
                    st.write(full_text)
                copy_col1, copy_col2 = st.columns(2)
                copy_col1.code(full_text, language=None)
                copy_col2.code(f"[row_id={ev.get('row_id')}, chunk_id={ev.get('chunk_id')}]", language=None)

    if citations:
        with st.expander("Citations", expanded=True):
            for c in citations:
                st.caption(
                    f"row_id={c.get('row_id')} | doc_id={c.get('doc_id')} | chunk_id={c.get('chunk_id')}"
                )
