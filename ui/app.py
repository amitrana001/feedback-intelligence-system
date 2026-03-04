import os
import threading
import time
from typing import Any, Dict
import requests
import streamlit as st

st.set_page_config(page_title="Feedback Intelligence", layout="wide")

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")


def _run_ingestion_request(
    file_name: str, file_bytes: bytes, dataset_name: str, result: Dict[str, Any]
) -> None:
    try:
        files = {"file": (file_name, file_bytes, "text/csv")}
        data = {"dataset_name": dataset_name}
        response = requests.post(
            f"{API_BASE_URL}/datasets/ingest", files=files, data=data, timeout=300
        )
        result["status_code"] = response.status_code
        if response.status_code == 200:
            result["payload"] = response.json()
        else:
            result["text"] = response.text
    except requests.RequestException as exc:
        result["error"] = str(exc)
    finally:
        result["done"] = True

st.title("Feedback Intelligence")


tab_ingest, tab_query, tab_insights = st.tabs(
    ["Data Ingestion", "Evidence Explorer", "Insights Dashboard"]
)

with tab_ingest:
    st.subheader("Upload CSV")
    dataset_name = st.text_input("Dataset name", value="Customer Feedback")
    upload_file = st.file_uploader("Select CSV", type=["csv"])
    if st.button("Run ingestion", disabled=upload_file is None):
        if not upload_file:
            st.warning("Please upload a CSV file.")
        else:
            file_bytes = upload_file.getvalue()
            result: Dict[str, Any] = {"done": False}

            progress_bar = st.progress(0, text="Preparing ingestion...")
            worker = threading.Thread(
                target=_run_ingestion_request,
                args=(upload_file.name, file_bytes, dataset_name, result),
                daemon=True,
            )
            worker.start()

            progress = 0
            while not result.get("done", False):
                progress = min(progress + 3, 95)
                progress_bar.progress(progress, text="Ingesting dataset...")
                time.sleep(0.2)

            progress_bar.progress(100, text="Ingestion complete.")
            if result.get("status_code") == 200 and "payload" in result:
                st.success("Ingestion complete")
                st.json(result["payload"])
            else:
                error_text = (
                    result.get("text")
                    or result.get("error")
                    or "Ingestion failed."
                )
                st.error(error_text)

    st.subheader("Existing datasets")
    datasets = []
    try:
        dataset_response = requests.get(f"{API_BASE_URL}/datasets", timeout=30)
        if dataset_response.status_code == 200:
            datasets = dataset_response.json()
            st.table(datasets)
        else:
            st.error(dataset_response.text)
    except requests.RequestException as exc:
        st.error(f"Failed to load datasets: {exc}")

    st.subheader("Delete dataset")
    if datasets:
        dataset_options = {d["name"]: d["id"] for d in datasets}
        delete_name = st.selectbox("Select dataset", list(dataset_options.keys()))
        confirm = st.checkbox("I understand this will permanently delete the dataset")
        if st.button("Delete dataset", disabled=not confirm):
            delete_id = dataset_options[delete_name]
            response = requests.delete(
                f"{API_BASE_URL}/datasets/{delete_id}", timeout=60
            )
            if response.status_code != 200:
                st.error(response.text)
            else:
                st.success("Dataset deleted")
    else:
        st.info("No datasets available to delete.")

with tab_query:
    st.subheader("Ask a question")
    datasets = []
    try:
        dataset_response = requests.get(f"{API_BASE_URL}/datasets", timeout=30)
        if dataset_response.status_code == 200:
            datasets = dataset_response.json()
    except requests.RequestException:
        datasets = []

    dataset_options = {d["name"]: d["id"] for d in datasets}
    if dataset_options:
        selected_name = st.selectbox("Dataset", list(dataset_options.keys()))
        dataset_id = dataset_options[selected_name]
    else:
        dataset_id = None
        st.info("No datasets available yet. Ingest data first.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if dataset_id:
        if st.session_state.get("chat_dataset_id") != dataset_id:
            st.session_state.chat_history = []
            st.session_state.chat_dataset_id = dataset_id

    col_left, col_right = st.columns([1, 1])
    with col_left:
        top_k = st.slider("Top K", min_value=1, max_value=10, value=5)
    with col_right:
        if st.button("New chat"):
            st.session_state.chat_history = []

    for idx, message in enumerate(st.session_state.chat_history):
        with st.chat_message(message["role"]):
            st.write(message["content"])
            if message["role"] == "assistant":
                evidence = message.get("evidence", [])
                if evidence:
                    st.markdown("**Evidence**")
                    for ev_idx, item in enumerate(evidence):
                        with st.expander(
                            f"Score {item['score']:.3f} | Row {item['row_id']} | Chunk {item['chunk_id']}",
                            expanded=False,
                        ):
                            st.write(item["snippet"])

    prompt = st.chat_input("Ask a question", disabled=not dataset_id)
    if prompt and dataset_id:
        st.session_state.chat_history.append(
            {"role": "user", "content": prompt}
        )
        payload = {"dataset_id": dataset_id, "query": prompt, "top_k": top_k}
        with st.spinner("Searching..."):
            response = requests.post(
                f"{API_BASE_URL}/query", json=payload, timeout=120
            )
            if response.status_code != 200:
                st.error(response.text)
            else:
                result = response.json()
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": result.get("answer", ""),
                        "evidence": result.get("evidence", []),
                    }
                )
        st.rerun()

with tab_insights:
    st.subheader("Insights Dashboard")
    sentiment_tab, thematic_tab, actions_tab = st.tabs(
        ["Sentiment Insights", "Thematic Insights", "Action Items"]
    )

    with sentiment_tab:
        datasets = []
        try:
            dataset_response = requests.get(f"{API_BASE_URL}/datasets", timeout=30)
            if dataset_response.status_code == 200:
                datasets = dataset_response.json()
        except requests.RequestException:
            datasets = []

        dataset_options = {d["name"]: d["id"] for d in datasets}
        if not dataset_options:
            st.info("No datasets available yet. Ingest data first.")
        else:
            selected_name = st.selectbox(
                "Dataset",
                list(dataset_options.keys()),
                key="sentiment_dataset_selector",
            )
            dataset_id = dataset_options[selected_name]
            rows_per_sentiment = st.slider(
                "Rows per sentiment",
                min_value=1,
                max_value=20,
                value=5,
                key="sentiment_rows_per_class",
            )

            try:
                response = requests.get(
                    f"{API_BASE_URL}/datasets/{dataset_id}/insights/sentiment",
                    params={"top_n": rows_per_sentiment},
                    timeout=60,
                )
                if response.status_code != 200:
                    st.error(response.text)
                else:
                    payload = response.json()
                    for label in ["positive", "neutral", "negative"]:
                        st.markdown(f"### {label.title()}")
                        rows = payload.get(label, [])
                        if not rows:
                            st.caption("No rows available.")
                            continue
                        table_rows = [
                            {
                                "row_id": item.get("row_id"),
                                "doc_id": item.get("doc_id"),
                                "rating": item.get("rating"),
                                "confidence": round(float(item.get("confidence", 0.0)), 3),
                                "text": item.get("text"),
                            }
                            for item in rows
                        ]
                        st.dataframe(table_rows, use_container_width=True)
            except requests.RequestException as exc:
                st.error(f"Failed to load sentiment insights: {exc}")

    with thematic_tab:
        datasets = []
        try:
            dataset_response = requests.get(f"{API_BASE_URL}/datasets", timeout=30)
            if dataset_response.status_code == 200:
                datasets = dataset_response.json()
        except requests.RequestException:
            datasets = []

        dataset_options = {d["name"]: d["id"] for d in datasets}
        if not dataset_options:
            st.info("No datasets available yet. Ingest data first.")
        else:
            selected_name = st.selectbox(
                "Dataset",
                list(dataset_options.keys()),
                key="theme_dataset_selector",
            )
            dataset_id = dataset_options[selected_name]

            col1, col2, col3 = st.columns(3)
            with col1:
                max_themes = st.slider(
                    "Max themes",
                    1,
                    20,
                    20,
                    help="Upper bound on number of final themes. Fewer themes may be returned if the dataset has limited distinct signals.",
                )
                top_k_per_theme = st.slider(
                    "Top K per theme",
                    10,
                    100,
                    50,
                    step=5,
                    help="How many vector matches to retrieve per theme before grouping by row_id and filtering by threshold.",
                )
            with col2:
                similarity_threshold = st.slider(
                    "Similarity threshold",
                    0.0,
                    1.0,
                    0.35,
                    step=0.01,
                    help="Minimum similarity score for evidence inclusion. Higher values increase precision and reduce evidence count.",
                )
                w_count = st.slider(
                    "Weight count",
                    0.0,
                    1.0,
                    0.7,
                    step=0.05,
                    help="Priority weight for evidence_count (coverage). Default emphasizes frequency of supporting evidence.",
                )
            with col3:
                w_sim = st.slider(
                    "Weight similarity",
                    0.0,
                    1.0,
                    0.3,
                    step=0.05,
                    help="Priority weight for avg_similarity (strength). Increase to favor tighter semantic matches.",
                )
                normalize_sum = w_count + w_sim
                if normalize_sum == 0:
                    st.warning("At least one weight must be greater than 0.")
                st.caption(f"Weight sum: {normalize_sum:.2f}")

            if st.button("Run Thematic Analysis", key="run_themes_button"):
                payload = {
                    "max_themes": max_themes,
                    "top_k_per_theme": top_k_per_theme,
                    "similarity_threshold": similarity_threshold,
                    "w_count": w_count,
                    "w_sim": w_sim,
                }
                with st.spinner("Running thematic analysis..."):
                    response = requests.post(
                        f"{API_BASE_URL}/datasets/{dataset_id}/themes/run",
                        json=payload,
                        timeout=300,
                    )
                if response.status_code != 200:
                    st.error(response.text)
                else:
                    result = response.json()
                    st.success(
                        f"Thematic analysis complete. Themes created: {result.get('theme_count', 0)}"
                    )

            themes_response = requests.get(
                f"{API_BASE_URL}/datasets/{dataset_id}/themes", timeout=120
            )
            if themes_response.status_code != 200:
                st.error(themes_response.text)
            else:
                themes = themes_response.json()
                if not themes:
                    st.info("No themes found. Run thematic analysis first.")
                else:
                    table_rows = []
                    for item in themes:
                        preview = item.get("supporting_row_ids_preview", [])
                        total_rows = int(item.get("supporting_row_ids_count", 0))
                        preview_text = ", ".join(preview)
                        if total_rows > len(preview):
                            preview_text = f"{preview_text} +{total_rows - len(preview)} more"
                        table_rows.append(
                            {
                                "priority_score": round(float(item.get("priority_score", 0.0)), 3),
                                "name": item.get("name"),
                                "evidence_count": item.get("evidence_count"),
                                "avg_similarity": round(float(item.get("avg_similarity", 0.0)), 3),
                                "supporting_rows": preview_text,
                                "summary": item.get("summary"),
                            }
                        )
                    st.dataframe(table_rows, use_container_width=True)

                    theme_options = {
                        f"{item['name']} ({item['theme_id']})": item["theme_id"]
                        for item in themes
                    }
                    selected_theme = st.selectbox(
                        "Select theme for details",
                        list(theme_options.keys()),
                        key="theme_detail_selector",
                    )
                    if st.button("View Theme Details", key="view_theme_details"):
                        st.session_state["selected_theme_id"] = theme_options[selected_theme]

                    selected_theme_id = st.session_state.get("selected_theme_id")
                    if selected_theme_id:
                        detail_response = requests.get(
                            f"{API_BASE_URL}/themes/{selected_theme_id}", timeout=120
                        )
                        if detail_response.status_code != 200:
                            st.error(detail_response.text)
                        else:
                            detail = detail_response.json()
                            st.markdown(f"### Theme: {detail['name']}")
                            st.write(detail.get("summary", ""))
                            st.caption(
                                f"Priority: {detail.get('priority_score', 0):.2f} | "
                                f"Evidence count: {detail.get('evidence_count', 0)} | "
                                f"Avg similarity: {detail.get('avg_similarity', 0):.3f} | "
                                f"Threshold: {detail.get('threshold')}"
                            )

                            evidence_table = []
                            for ev in detail.get("evidence", []):
                                text = ev.get("text", "")
                                truncated = text if len(text) <= 180 else text[:180] + "..."
                                evidence_table.append(
                                    {
                                        "row_id": ev.get("row_id"),
                                        "similarity": round(float(ev.get("similarity", 0.0)), 3),
                                        "sentiment_label": ev.get("sentiment_label"),
                                        "sentiment_confidence": ev.get("sentiment_confidence"),
                                        "text": truncated,
                                    }
                                )
                            st.dataframe(evidence_table, use_container_width=True)

                            with st.expander("Expand full evidence text"):
                                for ev in detail.get("evidence", []):
                                    st.markdown(f"**{ev.get('row_id')}** (sim={ev.get('similarity', 0):.3f})")
                                    st.write(ev.get("text", ""))

                            st.markdown("#### Create Action Item")
                            team_name = st.text_input(
                                "Team name",
                                key=f"team_name_{selected_theme_id}",
                            )
                            status = st.selectbox(
                                "Status",
                                ["open", "closed"],
                                index=0,
                                key=f"status_{selected_theme_id}",
                            )
                            priority_level = st.selectbox(
                                "Priority level",
                                ["low", "mid", "high", "critical"],
                                index=1,
                                key=f"priority_level_{selected_theme_id}",
                            )
                            if st.button("Create Action Item", key=f"create_action_{selected_theme_id}"):
                                if not team_name.strip():
                                    st.warning("Please provide a team name.")
                                else:
                                    action_response = requests.post(
                                        f"{API_BASE_URL}/themes/{selected_theme_id}/action-items",
                                        json={
                                            "team_name": team_name.strip(),
                                            "status": status,
                                            "priority_level": priority_level,
                                        },
                                        timeout=120,
                                    )
                                    if action_response.status_code != 200:
                                        st.error(action_response.text)
                                    else:
                                        st.success("Action item created.")

    with actions_tab:
        datasets = []
        try:
            dataset_response = requests.get(f"{API_BASE_URL}/datasets", timeout=30)
            if dataset_response.status_code == 200:
                datasets = dataset_response.json()
        except requests.RequestException:
            datasets = []

        dataset_options = {d["name"]: d["id"] for d in datasets}
        if not dataset_options:
            st.info("No datasets available yet. Ingest data first.")
        else:
            selected_name = st.selectbox(
                "Dataset",
                list(dataset_options.keys()),
                key="action_dataset_selector",
            )
            dataset_id = dataset_options[selected_name]

            response = requests.get(
                f"{API_BASE_URL}/datasets/{dataset_id}/action-items", timeout=120
            )
            if response.status_code != 200:
                st.error(response.text)
            else:
                items = response.json()
                if not items:
                    st.info("No action items found yet.")
                else:
                    clear_confirm = st.checkbox(
                        "I understand this will permanently clear all action items for this dataset",
                        key=f"clear_action_confirm_{dataset_id}",
                    )
                    if st.button("Clear Action Items", key=f"clear_action_items_{dataset_id}", disabled=not clear_confirm):
                        clear_response = requests.delete(
                            f"{API_BASE_URL}/datasets/{dataset_id}/action-items",
                            timeout=120,
                        )
                        if clear_response.status_code != 200:
                            st.error(clear_response.text)
                        else:
                            payload = clear_response.json()
                            st.success(f"Cleared {payload.get('deleted_count', 0)} action items.")
                            st.rerun()

                    table_rows = [
                        {
                            "priority_score": round(float(item.get("priority_score", 0.0)), 3),
                            "priority_level": item.get("priority_level", "mid"),
                            "title": item.get("title"),
                            "team_name": item.get("team_name"),
                            "status": item.get("status"),
                            "created_at": item.get("created_at"),
                            "evidence_count": len(item.get("evidence_row_ids", [])),
                        }
                        for item in items
                    ]
                    st.dataframe(table_rows, use_container_width=True)

                    action_options = {
                        f"{item['title']} ({item['action_item_id']})": item["action_item_id"]
                        for item in items
                    }
                    selected_action_label = st.selectbox(
                        "Select action item",
                        list(action_options.keys()),
                        key="action_item_selector",
                    )
                    selected_action_id = action_options[selected_action_label]

                    detail_response = requests.get(
                        f"{API_BASE_URL}/action-items/{selected_action_id}", timeout=60
                    )
                    if detail_response.status_code == 200:
                        detail = detail_response.json()
                        st.markdown(f"### {detail.get('title')}")
                        st.write(detail.get("description", ""))
                        st.caption(
                            f"Priority: {detail.get('priority_score', 0):.2f} | "
                            f"Priority level: {detail.get('priority_level', 'mid')} | "
                            f"Team: {detail.get('team_name')} | "
                            f"Status: {detail.get('status')}"
                        )
                        new_priority = st.selectbox(
                            "Edit priority level",
                            ["low", "mid", "high", "critical"],
                            index=["low", "mid", "high", "critical"].index(
                                detail.get("priority_level", "mid")
                            ) if detail.get("priority_level", "mid") in ["low", "mid", "high", "critical"] else 1,
                            key=f"edit_priority_{selected_action_id}",
                        )
                        if st.button("Update Priority", key=f"update_priority_{selected_action_id}"):
                            update_response = requests.patch(
                                f"{API_BASE_URL}/action-items/{selected_action_id}/priority",
                                json={"priority_level": new_priority},
                                timeout=60,
                            )
                            if update_response.status_code != 200:
                                st.error(update_response.text)
                            else:
                                st.success("Priority level updated.")
                                st.rerun()
                        st.markdown("**Evidence Row IDs**")
                        st.write(detail.get("evidence_row_ids", []))
