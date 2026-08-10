"""backend/tests/test_conversation_service.py

Fully real — sqlite3 is stdlib, so nothing here is mocked. Each test gets
a fresh session via the session_id fixture below, avoiding cross-test
pollution without needing a full database reset per test.
"""

import pytest
from services.conversation_service import (
    create_session, list_sessions, add_message, get_messages,
    delete_session, format_history_for_prompt, SessionNotFoundError,
)


@pytest.fixture
def session_id():
    result = create_session(repo_name="pytest-repo")
    yield result["session_id"]
    try:
        delete_session(result["session_id"])
    except SessionNotFoundError:
        pass  # already deleted by the test itself


def test_create_and_list_session(session_id):
    sessions = list_sessions(repo_name="pytest-repo")
    assert any(s["id"] == session_id for s in sessions)


def test_add_and_get_messages(session_id):
    add_message(session_id, "user", "hello")
    add_message(session_id, "assistant", "hi there", intent="repository_qa", sources=["a.py"])
    messages = get_messages(session_id)
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["sources"] == ["a.py"]


def test_format_history_for_prompt(session_id):
    add_message(session_id, "user", "what auth library?")
    add_message(session_id, "assistant", "OAuth2 with JWT")
    history = format_history_for_prompt(session_id)
    assert "USER: what auth library?" in history
    assert "ASSISTANT: OAuth2 with JWT" in history


def test_format_history_unknown_session_returns_empty():
    assert format_history_for_prompt("does-not-exist") == ""


def test_unknown_session_raises_on_get_messages():
    with pytest.raises(SessionNotFoundError):
        get_messages("does-not-exist")


def test_unknown_session_raises_on_add_message():
    with pytest.raises(SessionNotFoundError):
        add_message("does-not-exist", "user", "x")


def test_delete_session_removes_messages(session_id):
    add_message(session_id, "user", "hello")
    delete_session(session_id)
    with pytest.raises(SessionNotFoundError):
        get_messages(session_id)
