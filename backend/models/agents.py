"""
backend/models/agents.py

Schemas for the LangGraph master router endpoint (Milestone 6).
"""

from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    """What the client sends to POST /agents/{repo_name}/route."""

    question: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)
    session_id: str | None = Field(
        default=None,
        description="Optional — if provided (from POST /conversations), the "
        "question and answer are persisted to this session, and prior "
        "messages inform follow-up questions.",
    )


class RouteResponse(BaseModel):
    repo_name: str
    question: str
    intent: str
    sub_intent: str | None = None
    answer: str
    sources: list[str]
    implemented: bool
