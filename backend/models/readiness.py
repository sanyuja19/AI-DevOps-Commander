"""
backend/models/readiness.py

Schemas for the DevOps Readiness Score feature (Milestone 3.5).
Separate from models/repository.py because this is a distinct domain
(scoring) built on top of, not part of, the repository-scanning domain.
"""

from pydantic import BaseModel


class ReadinessCheck(BaseModel):
    """Result of a single scored check, e.g. 'Dockerfile present'."""

    key: str
    label: str
    passed: bool
    points_earned: int
    points_possible: int
    recommendation: str | None = None  # only set when passed=False


class ReadinessReport(BaseModel):
    """What GET /repository/{repo_name}/readiness returns."""

    repo_name: str
    score: int
    grade: str
    checks: list[ReadinessCheck]
