"""backend/tests/test_api_errors.py

Tests the HTTP layer's error handling — every case here is reachable
without a real GEMINI_API_KEY or GITHUB_TOKEN, since they test the
clean-error paths themselves (missing config, not-found repos, invalid
input), not successful LLM/GitHub calls.
"""

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_clone_invalid_url_returns_422():
    r = client.post("/repository/clone", json={"repo_url": "not-a-url"})
    assert r.status_code == 422


def test_scan_uncloned_repo_returns_404():
    r = client.get("/repository/definitely-not-cloned-xyz/scan")
    assert r.status_code == 404


def test_readiness_uncloned_repo_returns_404():
    r = client.get("/repository/definitely-not-cloned-xyz/readiness")
    assert r.status_code == 404


def test_docker_generate_uncloned_repo_returns_404():
    r = client.post("/docker/definitely-not-cloned-xyz/generate")
    assert r.status_code == 404


def test_infra_generate_invalid_platform_returns_422(sample_repo):
    r = client.post(f"/infra/{sample_repo}/generate", params={"target_platform": "heroku"})
    assert r.status_code == 422


def test_conversations_create_and_fetch_empty():
    r = client.post("/conversations", json={"repo_name": "pytest-repo"})
    assert r.status_code == 200
    session_id = r.json()["session_id"]

    r = client.get(f"/conversations/{session_id}/messages")
    assert r.status_code == 200
    assert r.json() == []

    r = client.delete(f"/conversations/{session_id}")
    assert r.status_code == 200


def test_conversations_unknown_session_returns_404():
    r = client.get("/conversations/does-not-exist/messages")
    assert r.status_code == 404


def test_route_with_invalid_session_id_returns_404(bare_repo):
    r = client.post(
        f"/agents/{bare_repo}/route",
        json={"question": "test", "session_id": "not-a-real-session"},
    )
    assert r.status_code == 404
