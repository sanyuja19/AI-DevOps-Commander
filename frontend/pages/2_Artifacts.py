"""
frontend/pages/2_Artifacts.py

Preview and (optionally) auto-PR Docker, CI/CD, and Infrastructure
artifacts. Every "Open PR" button requires an explicit confirmation
checkbox first — opening a real pull request on GitHub is a real,
external-world action and should never be one accidental click away,
consistent with how the backend itself only opens PRs via an explicit
endpoint, never implicitly through chat.
"""

import streamlit as st
from api_client import (
    BackendError,
    generate_docker, open_docker_pr,
    generate_cicd, open_cicd_pr,
    recommend_infra, generate_infra, open_infra_pr,
)

st.set_page_config(page_title="Artifacts — AI DevOps Commander", page_icon="📄", layout="wide")
st.title("📄 Artifacts")

active_repo = st.session_state.get("repo_name")
if not active_repo:
    st.info("Go to the Home page and clone or select a repository first.")
    st.stop()

st.caption(f"Generating for: **{active_repo}**")

tab_docker, tab_cicd, tab_infra = st.tabs(["🐳 Docker", "⚙️ CI/CD", "☁️ Infrastructure"])


def _pr_button(label: str, confirm_key: str, action_fn):
    confirmed = st.checkbox(
        f"I understand this will push a branch and open a real pull request on GitHub "
        f"(requires GITHUB_TOKEN with write access to this repo)",
        key=confirm_key,
    )
    if st.button(label, disabled=not confirmed):
        try:
            with st.spinner("Committing, pushing, and opening PR..."):
                result = action_fn()
            st.success(f"Pull request opened: {result['pr_url']}")
            st.json(result)
        except BackendError as exc:
            st.error(str(exc))


with tab_docker:
    if st.button("Generate Dockerfile + docker-compose.yml"):
        try:
            with st.spinner("Generating..."):
                st.session_state["docker_artifacts"] = generate_docker(active_repo)
        except BackendError as exc:
            st.error(str(exc))

    artifacts = st.session_state.get("docker_artifacts")
    if artifacts:
        st.caption(f"Detected stack: {artifacts['stack']}")
        st.code(artifacts["dockerfile"], language="dockerfile")
        if artifacts["docker_compose"]:
            st.code(artifacts["docker_compose"], language="yaml")
        st.divider()
        _pr_button("Open Pull Request", "confirm_docker_pr", lambda: open_docker_pr(active_repo))

with tab_cicd:
    if st.button("Generate GitHub Actions workflow"):
        try:
            with st.spinner("Generating..."):
                st.session_state["cicd_artifacts"] = generate_cicd(active_repo)
        except BackendError as exc:
            st.error(str(exc))

    artifacts = st.session_state.get("cicd_artifacts")
    if artifacts:
        st.caption(f"Detected stack: {artifacts['stack']}")
        st.code(artifacts["workflow_yaml"], language="yaml")
        st.divider()
        _pr_button("Open Pull Request", "confirm_cicd_pr", lambda: open_cicd_pr(active_repo))

with tab_infra:
    if st.button("Get platform recommendation"):
        try:
            with st.spinner("Analyzing..."):
                st.session_state["infra_recommendation"] = recommend_infra(active_repo)
        except BackendError as exc:
            st.error(str(exc))

    rec = st.session_state.get("infra_recommendation")
    if rec:
        st.metric("Detected stack", rec["stack"])
        st.metric("Readiness Score", f"{rec['readiness_score']}/100")
        st.markdown(rec["recommendation"])

    st.divider()
    platform = st.selectbox(
        "Target platform for Terraform + Kubernetes generation",
        ["aws", "azure", "render", "railway", "digitalocean"],
    )
    if st.button("Generate Terraform + Kubernetes manifests"):
        try:
            with st.spinner("Generating..."):
                st.session_state["infra_artifacts"] = generate_infra(active_repo, platform)
        except BackendError as exc:
            st.error(str(exc))

    artifacts = st.session_state.get("infra_artifacts")
    if artifacts:
        st.caption(f"Target: {artifacts['target_platform']}")
        st.code(artifacts["terraform"], language="hcl")
        if artifacts["kubernetes_manifests"]:
            st.code(artifacts["kubernetes_manifests"], language="yaml")
        st.divider()
        _pr_button("Open Pull Request", "confirm_infra_pr", lambda: open_infra_pr(active_repo, platform))
