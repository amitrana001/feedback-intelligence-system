from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from ui.components.formatters import score
from ui.components.layout import render_empty_state, render_sidebar_dataset_selector, render_top_header, stamp_status
from ui.services.api_client import ApiError, clear_action_items, update_action_item_priority
from ui.services.cache import cached_action_item_detail, cached_action_items, invalidate_all_cache
from ui.state.session import init_state

st.set_page_config(page_title="Action Items", layout="wide")
init_state()
dataset_id, _ = render_sidebar_dataset_selector()
render_top_header("Action Items")

if not dataset_id:
    render_empty_state("No dataset selected")
    st.stop()

try:
    items = cached_action_items(dataset_id)
except ApiError as exc:
    st.error(f"Could not load action items: {exc}")
    items = []

if not items:
    render_empty_state("No action items created")
    st.stop()

items_sorted = sorted(items, key=lambda i: i.get("priority_score", 0), reverse=True)

st.markdown("## Prioritized Backlog")
if st.button("Clear Action Items"):
    try:
        result = clear_action_items(dataset_id)
        invalidate_all_cache()
        stamp_status("Action items cleared")
        st.success(f"Cleared {result.get('deleted_count', 0)} action items.")
        st.rerun()
    except ApiError as exc:
        st.error(f"Could not clear action items: {exc}")

for item in items_sorted:
    with st.container(border=True):
        c1, c2, c3, c4, c5, c6 = st.columns([0.9, 2, 1.4, 1, 1.4, 1])
        c1.metric("Priority", score(item.get("priority_score")))
        c2.markdown(f"**{item.get('title')}**")
        c3.caption(f"Team: {item.get('team_name')}")
        c4.caption(f"Evidence: {len(item.get('evidence_row_ids', []))}")
        c5.caption(f"Created: {item.get('created_at', '—')}")
        c6.markdown(f"**{item.get('status', 'open').upper()}**")

        with st.expander("Details", expanded=False):
            try:
                detail = cached_action_item_detail(item["action_item_id"])
                st.write(f"**Description:** {detail.get('description', '—')}")
                st.write(f"**Theme ID:** {detail.get('theme_id', '—')}")
                ev_ids = detail.get("evidence_row_ids", [])
                st.write(f"**Evidence row IDs:** {', '.join(ev_ids) if ev_ids else '—'}")
                st.write(f"**Priority level:** {detail.get('priority_level', '—')}")
                st.write(f"**Status:** {detail.get('status', '—')}")
                st.write(f"**Created:** {detail.get('created_at', '—')}")

                new_priority = st.selectbox(
                    "Update priority level",
                    ["low", "mid", "high", "critical"],
                    index=["low", "mid", "high", "critical"].index(detail.get("priority_level", "mid")) if detail.get("priority_level", "mid") in ["low", "mid", "high", "critical"] else 1,
                    key=f"update_priority_{item['action_item_id']}",
                )
                if st.button("Save Priority", key=f"save_priority_{item['action_item_id']}"):
                    update_action_item_priority(item["action_item_id"], {"priority_level": new_priority})
                    invalidate_all_cache()
                    stamp_status("Priority updated")
                    st.success("Priority updated.")
                    st.rerun()

                with st.expander("Advanced"):
                    st.write({
                        "action_item_id": detail.get("action_item_id"),
                        "dataset_id": detail.get("dataset_id"),
                        "priority_score": detail.get("priority_score"),
                        "status": detail.get("status"),
                    })
            except ApiError as exc:
                st.error(f"Could not load detail: {exc}")
