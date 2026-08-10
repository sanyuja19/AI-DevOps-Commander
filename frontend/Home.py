"""
frontend/Home.py

Main entry point. Run with: streamlit run Home.py (from inside frontend/)

Responsibilities:
- Configure/verify the backend URL
- Clone a repository, or pick a previously-cloned one
- Show the DevOps Readiness Score for the active repo

The "active repo" is stored in st.session_state["repo_name"] and shared
across every page in pages/ — that's how a single selection here drives
the Chat, Artifacts, and Logs pages without re-selecting each time.
"""

import streamlit as st
from api_client import (
    DEFAULT_BACKEND_URL,
    BackendError,
    clone_repository,
    list_repositories,
    get_readiness,
)

st.set_page_config(page_title="AI DevOps Commander", page_icon="🛠️", layout="wide")

# ---- Session state defaults ----
st.session_state.setdefault("backend_url", DEFAULT_BACKEND_URL)
st.session_state.setdefault("repo_name", None)

st.title("🛠️ AI DevOps Commander")
st.caption("Agentic RAG-Based DevOps Automation Platform")

with st.sidebar:
    st.subheader("Backend connection")
    st.session_state["backend_url"] = st.text_input(
        "Backend URL", value=st.session_state["backend_url"]
    )

    st.subheader("Repository")
    repo_url = st.text_input("GitHub repository URL", placeholder="https://github.com/owner/repo")
    if st.button("Clone", use_container_width=True):
        if not repo_url:
            st.warning("Enter a repository URL first.")
        else:
            try:
                with st.spinner("Cloning..."):
                    result = clone_repository(repo_url)
                st.session_state["repo_name"] = result["repo_name"]
                st.success(result["message"])
            except BackendError as exc:
                st.error(str(exc))

    st.divider()
    st.subheader("Or pick a cloned repo")
    try:
        repos = list_repositories()
    except BackendError as exc:
        repos = []
        st.error(f"Could not reach backend: {exc}")

    repo_names = [r["repo_name"] for r in repos]
    if repo_names:
        current = st.session_state["repo_name"]
        index = repo_names.index(current) if current in repo_names else 0
        selected = st.selectbox("Cloned repositories", repo_names, index=index)
        st.session_state["repo_name"] = selected
    else:
        st.caption("No repositories cloned yet.")

active_repo = st.session_state["repo_name"]

if not active_repo:
    st.info("👈 Clone a repository in the sidebar to get started.")
    st.stop()

st.header(f"Overview: {active_repo}")

try:
    with st.spinner("Loading readiness score..."):
        readiness = get_readiness(active_repo)
except BackendError as exc:
    st.error(f"Could not load readiness score: {exc}")
    st.stop()

col1, col2 = st.columns([1, 2])
with col1:
    st.metric("DevOps Readiness Score", f"{readiness['score']}/100", readiness["grade"])

with col2:
    st.subheader("Checklist")
    for check in readiness["checks"]:
        icon = "✅" if check["passed"] else "❌"
        line = f"{icon} **{check['label']}** ({check['points_earned']}/{check['points_possible']} pts)"
        st.markdown(line)
        if not check["passed"] and check["recommendation"]:
            st.caption(f"   ↳ {check['recommendation']}")

st.divider()
st.caption(
    "Use the pages in the sidebar for Chat, Artifacts (Docker/CI-CD/Infra), "
    "and Log Analysis."
)
