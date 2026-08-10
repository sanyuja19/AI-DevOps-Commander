"""
backend/models/infra.py

Schemas for the Infrastructure Agent endpoints (Milestone 10).
"""

from pydantic import BaseModel


class DeploymentRecommendation(BaseModel):
    """What GET /infra/{repo_name}/recommend returns — advisory only."""

    repo_name: str
    stack: str
    readiness_score: int
    recommendation: str


class InfraArtifacts(BaseModel):
    """What POST /infra/{repo_name}/generate returns — preview only."""

    repo_name: str
    stack: str
    target_platform: str
    terraform: str
    kubernetes_manifests: str
