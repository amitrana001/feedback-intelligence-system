from __future__ import annotations

import streamlit as st

from ui.components.layout import render_top_header
from ui.services.api_client import (
    ApiError,
    create_business_priority,
    delete_business_priority,
    extract_business_priorities,
    list_business_priorities,
    list_scoped_products,
    update_business_priority,
)
from ui.services.cache import invalidate_all_cache
from ui.state.session import init_state

st.set_page_config(page_title="Business Scoping", layout="wide")
init_state()
render_top_header("Business Scoping")

# ── Product selector / input ─────────────────────────────────────────────

st.subheader("1. Select or Enter Product / Company")

existing_products: list[str] = []
try:
    existing_products = list_scoped_products()
except ApiError:
    pass

col_select, col_new = st.columns(2)
with col_select:
    if existing_products:
        chosen = st.selectbox(
            "Previously scoped products",
            ["— new product —"] + existing_products,
            key="bp_product_selector",
        )
        if chosen != "— new product —":
            st.session_state["business_scoping_product_name"] = chosen

with col_new:
    new_product = st.text_input(
        "Product / Company Name",
        value=st.session_state.get("business_scoping_product_name") or "",
        key="bp_product_input",
        help="Enter a company or product name to extract business priorities.",
    )
    if new_product:
        st.session_state["business_scoping_product_name"] = new_product

product_name: str = (st.session_state.get("business_scoping_product_name") or "").strip()

# ── Optional resources ────────────────────────────────────────────────────

with st.expander("Optional: Provide Reference URLs", expanded=False):
    st.caption(
        "Add URLs to company pages, press releases, annual reports, etc. "
        "One URL per line. The system will try to fetch and use them as context."
    )
    resource_text = st.text_area(
        "Reference URLs",
        height=100,
        key="bp_resources",
        label_visibility="collapsed",
    )

# ── Extract button ────────────────────────────────────────────────────────

st.subheader("2. Extract Business Priorities")

extract_disabled = not product_name
if st.button(
    "Get Business Priorities",
    use_container_width=True,
    disabled=extract_disabled,
    key="bp_extract_btn",
):
    resources = [
        line.strip()
        for line in (resource_text or "").splitlines()
        if line.strip()
    ] or None
    with st.spinner("Extracting business priorities… This may take a minute."):
        try:
            result = extract_business_priorities(
                {"product_name": product_name, "resources": resources}
            )
            invalidate_all_cache()
            msg = result.get("message")
            if msg:
                st.warning(msg)
            count = len(result.get("priorities", []))
            if count:
                st.success(f"Extracted {count} business priorities for **{product_name}**.")
            st.rerun()
        except ApiError as exc:
            st.error(f"Extraction failed: {exc}")

if extract_disabled:
    st.info("Enter a product or company name above to enable extraction.")

# ── Display existing priorities ───────────────────────────────────────────

st.divider()
st.subheader("3. Business Priorities")

if not product_name:
    st.info("Enter a product name to view or manage its business priorities.")
    st.stop()

try:
    priorities = list_business_priorities(product_name)
except ApiError as exc:
    st.error(f"Could not load priorities: {exc}")
    priorities = []

_all_names = [p["priority_name"] for p in priorities]
selected_priority = st.selectbox(
    "Filter by business priority",
    ["All"] + _all_names,
    index=0,
    key="bp_filter_priority",
)
if selected_priority != "All":
    priorities = [p for p in priorities if p["priority_name"] == selected_priority]

show_refs = st.toggle("Show References", value=False, key="bp_show_refs")

if not priorities:
    st.info(
        f"No business priorities found for **{product_name}**. "
        "Click **Get Business Priorities** to extract them, or add one manually below."
    )
else:
    for idx, p in enumerate(priorities):
        with st.container(border=True):
            hcol, bcol = st.columns([5, 1])
            with hcol:
                source_badge = {
                    "auto": "🤖 Auto",
                    "manual": "✍️ Manual",
                    "edited": "✏️ Edited",
                }.get(p.get("source_type", ""), p.get("source_type", ""))
                st.markdown(f"**{p['priority_name']}** &nbsp; `{source_badge}`")
            with bcol:
                edit_key = f"bp_edit_{p['id']}"
                del_key = f"bp_del_{p['id']}"
                ecol, dcol = st.columns(2)
                with ecol:
                    if st.button("Edit", key=edit_key, use_container_width=True):
                        st.session_state[f"bp_editing_{p['id']}"] = True
                with dcol:
                    if st.button("🗑️", key=del_key, use_container_width=True):
                        try:
                            delete_business_priority(p["id"])
                            invalidate_all_cache()
                            st.toast(f"Deleted: {p['priority_name']}")
                            st.rerun()
                        except ApiError as exc:
                            st.error(f"Delete failed: {exc}")

            st.write(p.get("priority_description", ""))

            if show_refs:
                refs = p.get("references", [])
                if refs:
                    with st.expander("References", expanded=False):
                        for ref in refs:
                            st.markdown(f"- {ref}")

            # ── Inline edit form ──
            if st.session_state.get(f"bp_editing_{p['id']}"):
                st.divider()
                with st.form(key=f"bp_edit_form_{p['id']}"):
                    st.markdown("**Edit Priority**")
                    new_name = st.text_input(
                        "Name", value=p["priority_name"], key=f"bp_en_{p['id']}"
                    )
                    new_desc = st.text_area(
                        "Description",
                        value=p.get("priority_description", ""),
                        height=120,
                        key=f"bp_ed_{p['id']}",
                    )
                    new_refs_text = st.text_area(
                        "References (one URL per line)",
                        value="\n".join(p.get("references", [])),
                        height=80,
                        key=f"bp_er_{p['id']}",
                    )
                    sc, cc = st.columns(2)
                    with sc:
                        save_submitted = st.form_submit_button(
                            "Save", use_container_width=True
                        )
                    with cc:
                        cancel_submitted = st.form_submit_button(
                            "Cancel", use_container_width=True
                        )
                    if save_submitted:
                        new_refs = [
                            r.strip()
                            for r in new_refs_text.splitlines()
                            if r.strip()
                        ]
                        payload = {
                            "priority_name": new_name,
                            "priority_description": new_desc,
                            "references": new_refs,
                        }
                        try:
                            update_business_priority(p["id"], payload)
                            invalidate_all_cache()
                            st.session_state.pop(f"bp_editing_{p['id']}", None)
                            st.toast("Priority updated.")
                            st.rerun()
                        except ApiError as exc:
                            st.error(f"Update failed: {exc}")
                    if cancel_submitted:
                        st.session_state.pop(f"bp_editing_{p['id']}", None)
                        st.rerun()

# ── Manual add ────────────────────────────────────────────────────────────

st.divider()
st.subheader("4. Add Priority Manually")

with st.form(key="bp_add_form", clear_on_submit=True):
    add_name = st.text_input("Priority Name", key="bp_add_name")
    add_desc = st.text_area("Description", height=120, key="bp_add_desc")
    add_refs_text = st.text_area(
        "References (optional, one URL per line)", height=80, key="bp_add_refs"
    )
    submitted = st.form_submit_button("Add Priority", use_container_width=True)
    if submitted:
        if not add_name.strip():
            st.warning("Priority name is required.")
        elif not product_name:
            st.warning("Enter a product name at the top first.")
        else:
            add_refs = [
                r.strip() for r in add_refs_text.splitlines() if r.strip()
            ]
            payload = {
                "product_name": product_name,
                "priority_name": add_name.strip(),
                "priority_description": add_desc.strip(),
                "references": add_refs or None,
            }
            try:
                create_business_priority(payload)
                invalidate_all_cache()
                st.success(f"Added: **{add_name.strip()}**")
                st.rerun()
            except ApiError as exc:
                st.error(f"Failed to add priority: {exc}")
