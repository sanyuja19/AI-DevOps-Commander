"""
backend/models/docker.py

Schemas for the Docker Agent endpoints (Milestone 8).
"""

from pydantic import BaseModel


class DockerArtifacts(BaseModel):
    """What POST /docker/{repo_name}/generate returns — preview only."""

    repo_name: str
    stack: str
    dockerfile: str
    docker_compose: str
