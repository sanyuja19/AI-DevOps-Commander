"""
backend/models/pr.py

Shared schema for auto-PR results. Every agent that can open a pull
request (Docker - Milestone 8, CI/CD - Milestone 9, Infrastructure -
Milestone 10) returns this same shape, so it's defined once here instead
of duplicated per agent.
"""

from pydantic import BaseModel


class PullRequestResult(BaseModel):
    """What a successful auto-PR flow returns."""

    pr_url: str
    pr_number: int
    branch_name: str
    stack: str
