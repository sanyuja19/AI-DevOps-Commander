"""
backend/api/conversations.py

HTTP routes for conversation session management (Milestone 13).
"""

from fastapi import APIRouter, HTTPException

from models.conversation import CreateSessionRequest, SessionSummary, MessageOut
from services.conversation_service import (
    create_session,
    list_sessions,
    get_messages,
    delete_session,
    SessionNotFoundError,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _to_summary(row: dict) -> SessionSummary:
    # DB column is "id"; the API's public field is "session_id" for clarity.
    return SessionSummary(session_id=row["id"], repo_name=row["repo_name"], created_at=row["created_at"])


@router.post("", response_model=SessionSummary)
def create(request: CreateSessionRequest):
    """Creates a new conversation session, optionally tied to a repo."""
    result = create_session(request.repo_name)
    return SessionSummary(
        session_id=result["session_id"], repo_name=result["repo_name"], created_at=result["created_at"]
    )


@router.get("", response_model=list[SessionSummary])
def list_all(repo_name: str | None = None):
    """Lists sessions, optionally filtered to one repo."""
    return [_to_summary(row) for row in list_sessions(repo_name)]


@router.get("/{session_id}/messages", response_model=list[MessageOut])
def get_session_messages(session_id: str):
    """Full message history for a session, oldest first."""
    try:
        return get_messages(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/{session_id}")
def delete(session_id: str):
    """Deletes a session and all its messages."""
    try:
        delete_session(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"deleted": True, "session_id": session_id}
