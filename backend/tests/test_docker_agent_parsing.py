"""backend/tests/test_docker_agent_parsing.py

Tests the parsing logic only (no Gemini call — that's not something a
test suite without an API key should attempt, per docs/testing.md).
"""

from services.docker_agent_service import _parse_docker_response


def test_well_formed_response_splits_correctly():
    raw = "FROM python:3.12-slim\nWORKDIR /app\n---DOCKER-COMPOSE---\nservices:\n  app:\n    build: ."
    dockerfile, compose = _parse_docker_response(raw)
    assert dockerfile == "FROM python:3.12-slim\nWORKDIR /app"
    assert compose == "services:\n  app:\n    build: ."


def test_missing_marker_degrades_gracefully():
    raw = "FROM python:3.12-slim\nWORKDIR /app"
    dockerfile, compose = _parse_docker_response(raw)
    assert dockerfile == raw
    assert compose == ""
