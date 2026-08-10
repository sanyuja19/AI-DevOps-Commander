"""
backend/models/logs.py

Schemas for the Log Analysis Agent (Milestone 11).
"""

from pydantic import BaseModel, Field


class AnalyzeLogsRequest(BaseModel):
    """What the client sends to POST /logs/analyze."""

    log_text: str = Field(..., min_length=1)
    repo_name: str | None = Field(
        default=None,
        description="Optional — if provided and the repo is cloned, its detected "
        "stack grounds the analysis. Analysis works fine without it.",
    )


class AnalyzeLogsResponse(BaseModel):
    repo_name: str | None
    analysis: str
    truncated: bool
