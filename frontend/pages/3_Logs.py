"""
frontend/pages/3_Logs.py

Paste Docker/CI-CD/Kubernetes/build-failure logs and get a structured
diagnosis. Repo context is optional (see backend Milestone 11 design) —
this page works with or without an active repo selected.
"""

import streamlit as st
from api_client import BackendError, analyze_logs

st.set_page_config(page_title="Log Analyzer — AI DevOps Commander", page_icon="🪵", layout="wide")
st.title("🪵 Log Analyzer")

active_repo = st.session_state.get("repo_name")
use_repo_context = False
if active_repo:
    use_repo_context = st.checkbox(
        f"Ground analysis in the detected stack of **{active_repo}**", value=True
    )
else:
    st.caption("No repository selected — analysis will proceed without repo context, which works fine.")

log_text = st.text_area(
    "Paste logs here (Docker, CI/CD, Kubernetes, or build failure output)",
    height=300,
    placeholder="ERROR: ...",
)

if st.button("Analyze", type="primary"):
    if not log_text.strip():
        st.warning("Paste some log output first.")
    else:
        try:
            with st.spinner("Analyzing..."):
                result = analyze_logs(
                    log_text,
                    repo_name=active_repo if use_repo_context else None,
                )
            if result["truncated"]:
                st.warning("Log was truncated to the most recent portion before analysis.")
            st.markdown(result["analysis"])
        except BackendError as exc:
            st.error(str(exc))
