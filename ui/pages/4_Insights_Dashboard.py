from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from ui.components.formatters import pct, score, truncate
from ui.components.layout import render_empty_state, render_sidebar_dataset_selector, render_top_header, stamp_status
from ui.services.api_client import ApiError, create_action_item, delete_action_item, run_thematic_analysis
from ui.services.cache import (
    cached_datasets,
    cached_action_items,
    cached_action_item_detail,
    cached_scoped_products,
    cached_sentiment_insights,
    cached_theme_detail,
    cached_themes,
    invalidate_all_cache,
)
from ui.state.session import get_theme_param, init_state, set_theme_param

st.set_page_config(page_title="Insights Dashboard", layout="wide")
init_state()
dataset_id, _ = render_sidebar_dataset_selector()
render_top_header("Insights Dashboard", show_generate_button=False)

# --------------- Sidebar: Generate Insights parameters ---------------
st.sidebar.markdown("---")
st.sidebar.markdown("### Generate Insights")
st.sidebar.caption("Configure parameters before running thematic analysis.")

sb_max_themes = st.sidebar.number_input(
    "Max themes",
    min_value=1,
    max_value=100,
    value=get_theme_param("max_themes", 20),
    step=1,
    help="Maximum number of themes to extract.",
)
sb_top_k = st.sidebar.number_input(
    "Top K per theme",
    min_value=1,
    max_value=200,
    value=get_theme_param("top_k_per_theme", 50),
    step=5,
    help="Number of top evidence chunks per theme.",
)
sb_sim_thresh = st.sidebar.slider(
    "Min similarity threshold",
    min_value=0.0,
    max_value=1.0,
    value=float(get_theme_param("similarity_threshold", 0.35)),
    step=0.01,
    help="Minimum cosine similarity to include evidence.",
)
sb_w_count = st.sidebar.slider(
    "Count weight (w_count)",
    min_value=0.0,
    max_value=1.0,
    value=float(get_theme_param("w_count", 0.7)),
    step=0.05,
    help="Weight given to evidence count when scoring priority.",
)
sb_w_sim = st.sidebar.slider(
    "Similarity weight (w_sim)",
    min_value=0.0,
    max_value=1.0,
    value=float(get_theme_param("w_sim", 0.3)),
    step=0.05,
    help="Weight given to avg similarity when scoring priority.",
)

st.sidebar.markdown("---")
st.sidebar.markdown("### Business Scoping (optional)")
try:
    _scoped_products = cached_scoped_products()
except ApiError:
    _scoped_products = []
_product_options = [""] + _scoped_products
sb_product_name = st.sidebar.selectbox(
    "Scoped product",
    options=_product_options,
    index=0,
    format_func=lambda x: "— None —" if x == "" else x,
    help="Select a product to score themes against its business priorities.",
)
sb_w_biz = st.sidebar.slider(
    "Business weight (w_biz)",
    min_value=0.0,
    max_value=1.0,
    value=float(get_theme_param("w_biz", 0.70)),
    step=0.05,
    help="Weight given to business-priority alignment. Only applies when a product is selected.",
    disabled=not sb_product_name,
)

run_clicked = st.sidebar.button("Generate Insights", use_container_width=True)

# Persist sidebar values into session state
set_theme_param("max_themes", sb_max_themes)
set_theme_param("top_k_per_theme", sb_top_k)
set_theme_param("similarity_threshold", sb_sim_thresh)
set_theme_param("w_count", sb_w_count)
set_theme_param("w_sim", sb_w_sim)
set_theme_param("w_biz", sb_w_biz)

# --------------- Main body ---------------
if not dataset_id:
    render_empty_state("No dataset selected")
    st.stop()

try:
    datasets = cached_datasets()
except ApiError:
    datasets = []

dataset_rows = next((int(d.get("rows", 0)) for d in datasets if d.get("id") == dataset_id), 0)

try:
    themes = cached_themes(dataset_id)
except ApiError as exc:
    st.error(f"Could not load themes: {exc}")
    themes = []

try:
    action_items = cached_action_items(dataset_id)
except ApiError:
    action_items = []

try:
    sentiment_payload = cached_sentiment_insights(dataset_id, st.session_state.get("settings_sentiment_n_default", 3))
except ApiError:
    sentiment_payload = {"positive": [], "neutral": [], "negative": []}

# --------------- KPI Row (3 metrics only) ---------------
k1, k2, k3 = st.columns(3)
k1.metric("Total reviews", f"{dataset_rows:,}")
k2.metric("Themes extracted", f"{len(themes):,}")
k3.metric("Action items", f"{len(action_items):,}")

st.divider()

# --------------- Generate Insights trigger ---------------
if run_clicked:
    payload = {
        "max_themes": sb_max_themes,
        "top_k_per_theme": sb_top_k,
        "similarity_threshold": sb_sim_thresh,
        "w_count": sb_w_count,
        "w_sim": sb_w_sim,
    }
    if sb_product_name:
        payload["product_name"] = sb_product_name
        payload["w_biz"] = sb_w_biz
    try:
        with st.spinner("Generating themes and priorities..."):
            result = run_thematic_analysis(dataset_id, payload)
        invalidate_all_cache()
        stamp_status("Insights generated")
        st.success(f"Generated {result.get('theme_count', 0)} themes.")
        st.rerun()
    except ApiError as exc:
        st.error(f"Could not generate insights: {exc}")

# --------------- Tabs ---------------
tab_theme, tab_sentiment, tab_actions = st.tabs(["Thematic Insights", "Sentiment Insights", "Action Items"])

with tab_theme:
    controls_left, controls_right = st.columns([2, 2])
    with controls_left:
        sort_key = st.selectbox(
            "Sort themes by",
            ["priority_score", "evidence_count", "avg_similarity"],
            index=0,
        )
        search_query = st.text_input("Search theme names")
    with controls_right:
        similarity_floor = st.slider("Min similarity", min_value=0.0, max_value=1.0, value=get_theme_param("similarity_threshold", 0.35), step=0.01)
        set_theme_param("similarity_threshold", similarity_floor)

    filtered = [
        t for t in themes
        if (search_query.lower() in (t.get("name", "").lower()) if search_query else True)
        and float(t.get("avg_similarity", 0.0)) >= similarity_floor
    ]
    filtered.sort(key=lambda item: item.get(sort_key, 0), reverse=True)

    # Detect whether current themes have business scoping
    _is_scoped = any(t.get("scoped_product_name") for t in filtered) if filtered else False

    if not filtered:
        render_empty_state("No themes generated yet")
    else:
        for item in filtered:
            theme_id = item["theme_id"]
            with st.container(border=True):
                # --- Theme summary row ---
                if _is_scoped:
                    a, b, bl, c, d, e = st.columns([2.0, 0.7, 0.7, 0.8, 0.8, 0.8])
                    a.markdown(f"**{item.get('name')}**")
                    a.caption(truncate(item.get("summary", ""), 120))
                    b.metric("Priority", score(item.get("priority_score")))
                    bl.markdown(f"**Level**\n\n`{item.get('priority_level', '')}`")
                    c.metric("Evidence", f"{int(item.get('evidence_count', 0))}")
                    d.metric("Avg Evidence Sim", score(item.get("theme_evidence_similarity_avg") or item.get("avg_similarity"), 3))
                    e.metric("Avg Business Sim", score(item.get("theme_business_scope_similarity_avg"), 3))
                else:
                    a, b, bl, c, d = st.columns([2.0, 0.8, 0.8, 0.8, 0.8])
                    a.markdown(f"**{item.get('name')}**")
                    a.caption(truncate(item.get("summary", ""), 120))
                    b.metric("Priority", score(item.get("priority_score")))
                    bl.markdown(f"**Level**\n\n`{item.get('priority_level', '')}`")
                    c.metric("Evidence", f"{int(item.get('evidence_count', 0))}")
                    d.metric("Avg sim", score(item.get("avg_similarity"), 3))

                # --- Inline detail toggle ---
                _is_open = st.session_state.get("selected_theme_id") == theme_id
                btn_label = "Hide details" if _is_open else "View details"
                if st.button(btn_label, key=f"detail_theme_{theme_id}"):
                    if _is_open:
                        st.session_state["selected_theme_id"] = None
                    else:
                        st.session_state["selected_theme_id"] = theme_id
                    st.rerun()

                # --- Inline detail panel ---
                if _is_open:
                    try:
                        detail = cached_theme_detail(theme_id)
                        st.markdown("---")
                        st.markdown(f"### Theme detail — {detail.get('name')}")
                        st.write(detail.get("summary", ""))
                        p1, p2, p3, p4 = st.columns(4)
                        p1.metric("Priority score", score(detail.get("priority_score")))
                        p2.metric("Priority level", detail.get("priority_level", ""))
                        p3.metric("Evidence count", f"{int(detail.get('evidence_count', 0))}")
                        p4.metric("Avg similarity", score(detail.get("avg_similarity"), 3))

                        # --- Business-alignment detail section ---
                        if detail.get("scoped_product_name"):
                            st.markdown("---")
                            st.markdown(f"#### Business Alignment — {detail.get('scoped_product_name')}")
                            ba1, ba2 = st.columns(2)
                            ba1.metric(
                                "Avg Evidence Similarity",
                                score(detail.get("theme_evidence_similarity_avg") or detail.get("avg_similarity"), 3),
                            )
                            ba2.metric(
                                "Avg Business Similarity",
                                score(detail.get("theme_business_scope_similarity_avg"), 3),
                            )
                            bp_sims = detail.get("business_priority_similarities") or []
                            if bp_sims:
                                st.markdown("**Individual Business Priority Scores**")
                                bp_table = [
                                    {
                                        "Business Priority": bp.get("priority_name", ""),
                                        "Similarity Score": round(float(bp.get("similarity_score", 0)), 4),
                                    }
                                    for bp in bp_sims
                                ]
                                st.dataframe(pd.DataFrame(bp_table), use_container_width=True, hide_index=True)

                        evidence_rows = []
                        for ev in detail.get("evidence", []):
                            evidence_rows.append(
                                {
                                    "row_id": ev.get("row_id"),
                                    "similarity": float(ev.get("similarity", 0.0)),
                                    "sentiment_label": ev.get("sentiment_label"),
                                    "sentiment_confidence": pct(ev.get("sentiment_confidence", 0), 1),
                                    "text": truncate(ev.get("text", ""), 180),
                                }
                            )
                        if evidence_rows:
                            st.dataframe(pd.DataFrame(evidence_rows), use_container_width=True)
                            with st.expander("Expand full evidence text"):
                                for ev in detail.get("evidence", []):
                                    st.markdown(
                                        f"**{ev.get('row_id')}** · sim={score(ev.get('similarity'), 3)} · sentiment={ev.get('sentiment_label')}"
                                    )
                                    st.write(ev.get("text", ""))
                                    st.divider()

                        st.markdown("#### Create Action Item")
                        team_name = st.text_input("Team name", key=f"team_name_{theme_id}")
                        priority_level = st.selectbox("Priority level", ["low", "mid", "high", "critical"], index=1, key=f"priority_{theme_id}")
                        status = st.selectbox("Status", ["open", "closed"], index=0, key=f"status_{theme_id}")
                        st.caption("Confirm what will be saved before creating the action item.")
                        with st.expander("Review save preview", expanded=True):
                            st.write(f"Title: {detail.get('name')}")
                            st.write(f"Summary: {truncate(detail.get('summary', ''), 160)}")
                            st.write(f"Evidence count: {detail.get('evidence_count', 0)}")
                            confirm_save = st.checkbox("I confirm this action item is ready to save", key=f"confirm_action_{theme_id}")

                        if st.button("Create Action Item", key=f"create_action_item_{theme_id}", disabled=not confirm_save):
                            if not team_name.strip():
                                st.warning("Please provide a team name before creating an action item.")
                            else:
                                action_payload = {
                                    "team_name": team_name.strip(),
                                    "status": status,
                                    "priority_level": priority_level,
                                }
                                create_action_item(theme_id, action_payload)
                                invalidate_all_cache()
                                stamp_status("Action item created")
                                st.success("Action item created.")
                                st.rerun()
                    except ApiError as exc:
                        st.error(f"Could not load theme detail: {exc}")

with tab_sentiment:
    n_per_sentiment = st.slider(
        "Reviews per sentiment",
        min_value=1,
        max_value=20,
        value=st.session_state.get("settings_sentiment_n_default", 3),
    )
    try:
        sentiment_payload = cached_sentiment_insights(dataset_id, n_per_sentiment)
    except ApiError as exc:
        st.error(f"Could not load sentiment insights: {exc}")
        sentiment_payload = {"positive": [], "neutral": [], "negative": []}

    _sentiment_colors = {
        "positive": "#d4edda",
        "neutral": "#fff3cd",
        "negative": "#f8d7da",
    }
    c_pos, c_neu, c_neg = st.columns(3)
    for label, container in [("positive", c_pos), ("neutral", c_neu), ("negative", c_neg)]:
        _bg = _sentiment_colors[label]
        with container:
            st.markdown(f"#### {label.title()}")
            rows = sentiment_payload.get(label, [])
            if not rows:
                st.caption("No reviews found.")
                continue
            for row in rows:
                st.markdown(
                    f'<div style="background-color:{_bg};padding:12px;border-radius:8px;margin-bottom:8px;">'
                    f'<span style="font-size:0.85em;color:#555;">row_id: {row.get("row_id")} &middot; confidence: {pct(row.get("confidence", 0), 1)}</span>'
                    f'<p style="margin:6px 0 0;">{truncate(row.get("text", ""), 180)}</p></div>',
                    unsafe_allow_html=True,
                )
                with st.expander("Expand review"):
                    st.write(row.get("text", ""))

with tab_actions:
    if not action_items:
        render_empty_state("No action items created")
    else:
        for item in sorted(action_items, key=lambda i: i.get("priority_score", 0), reverse=True)[:8]:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([1, 2, 1.3, 1.3])
                c1.metric("Priority", score(item.get("priority_score")))
                c2.markdown(f"**{item.get('title')}**")
                c2.caption(f"Team: {item.get('team_name')}")
                c3.caption(f"Evidence: {len(item.get('evidence_row_ids', []))}")
                c4.caption(f"Status: {item.get('status')}")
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
                    except ApiError as exc:
                        st.error(f"Could not load detail: {exc}")
                if st.button("Delete", key=f"del_action_{item['action_item_id']}", type="secondary"):
                    try:
                        delete_action_item(item["action_item_id"])
                        invalidate_all_cache()
                        stamp_status("Action item deleted")
                        st.rerun()
                    except ApiError as exc:
                        st.error(f"Could not delete action item: {exc}")
