"""
backend/models/conversation.py

Schemas for the Conversation History feature (Milestone 13).
"""

from pydantic import BaseModel


class CreateSessionRequest(BaseModel):
    repo_name: str | None = None


class SessionSummary(BaseModel):
    session_id: str = ""  # populated from DB's 'id' column, see api/conversations.py
    repo_name: str | None
    created_at: str


class MessageOut(BaseModel):
    role: str
    content: str
    intent: str | None = None
    sub_intent: str | None = None
    sources: list[str] = []
    created_at: str
