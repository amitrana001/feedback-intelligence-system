import os
import requests
import streamlit as st

st.set_page_config(page_title="Feedback Intelligence", layout="wide")

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")

st.title("Feedback Intelligence")


tab_ingest, tab_query = st.tabs(["Data Ingestion", "Evidence Explorer"])

with tab_ingest:
    st.subheader("Upload CSV")
    dataset_name = st.text_input("Dataset name", value="Customer Feedback")
    upload_file = st.file_uploader("Select CSV", type=["csv"])
    if st.button("Run ingestion", disabled=upload_file is None):
        if not upload_file:
            st.warning("Please upload a CSV file.")
        else:
            with st.spinner("Ingesting..."):
                files = {"file": (upload_file.name, upload_file.getvalue(), "text/csv")}
                data = {"dataset_name": dataset_name}
                response = requests.post(f"{API_BASE_URL}/datasets/ingest", files=files, data=data, timeout=300)
                if response.status_code != 200:
                    st.error(response.text)
                else:
                    payload = response.json()
                    st.success("Ingestion complete")
                    st.json(payload)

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
