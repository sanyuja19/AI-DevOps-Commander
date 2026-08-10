"""
frontend/api_client.py

Thin wrapper around the FastAPI backend's HTTP API. Every page imports
this instead of calling `requests` directly — keeps error handling
(turning FastAPI's {"detail": "..."} error bodies into a consistent
exception) in one place, and means the backend URL is configured once.
"""

import requests
import streamlit as st

DEFAULT_BACKEND_URL = "http://localhost:8000"


class BackendError(Exception):
    """Raised when the backend returns a non-2xx response. Carries the
    backend's own error message (from FastAPI's HTTPException detail)."""


def _base_url() -> str:
    return st.session_state.get("backend_url", DEFAULT_BACKEND_URL)


def _request(method: str, path: str, **kwargs) -> dict:
    url = f"{_base_url()}{path}"
    try:
        response = requests.request(method, url, timeout=120, **kwargs)
    except requests.RequestException as exc:
        raise BackendError(f"Could not reach backend at {url}: {exc}") from exc

    if response.status_code >= 400:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise BackendError(detail)

    return response.json()


# ---- Repository ----

def clone_repository(repo_url: str) -> dict:
    return _request("POST", "/repository/clone", json={"repo_url": repo_url})


def list_repositories() -> list[dict]:
    return _request("GET", "/repository/list")


def get_readiness(repo_name: str) -> dict:
    return _request("GET", f"/repository/{repo_name}/readiness")


# ---- Agent router (chat) ----

def route_question(repo_name: str, question: str, top_k: int = 5) -> dict:
    return _request(
        "POST", f"/agents/{repo_name}/route",
        json={"question": question, "top_k": top_k},
    )


# ---- Docker Agent ----

def generate_docker(repo_name: str) -> dict:
    return _request("POST", f"/docker/{repo_name}/generate")


def open_docker_pr(repo_name: str) -> dict:
    return _request("POST", f"/docker/{repo_name}/pr")


# ---- CI/CD Agent ----

def generate_cicd(repo_name: str) -> dict:
    return _request("POST", f"/cicd/{repo_name}/generate")


def open_cicd_pr(repo_name: str) -> dict:
    return _request("POST", f"/cicd/{repo_name}/pr")


# ---- Infrastructure Agent ----

def recommend_infra(repo_name: str) -> dict:
    return _request("GET", f"/infra/{repo_name}/recommend")


def generate_infra(repo_name: str, target_platform: str) -> dict:
    return _request("POST", f"/infra/{repo_name}/generate", params={"target_platform": target_platform})


def open_infra_pr(repo_name: str, target_platform: str) -> dict:
    return _request("POST", f"/infra/{repo_name}/pr", params={"target_platform": target_platform})


# ---- Log Agent ----

def analyze_logs(log_text: str, repo_name: str | None = None) -> dict:
    payload = {"log_text": log_text}
    if repo_name:
        payload["repo_name"] = repo_name
    return _request("POST", "/logs/analyze", json=payload)
