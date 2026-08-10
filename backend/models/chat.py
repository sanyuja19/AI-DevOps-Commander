"""
backend/models/chat.py

Schemas for the Gemini-powered Q&A endpoint (Milestone 5).
"""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """What the client sends to POST /rag/{repo_name}/ask."""

    question: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class AskResponse(BaseModel):
    repo_name: str
    question: str
    answer: str
    sources: list[str]
