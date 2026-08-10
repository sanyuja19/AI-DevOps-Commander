"""
backend/models/cicd.py

Schema for the CI/CD Agent endpoint (Milestone 9).
"""

from pydantic import BaseModel


class CICDWorkflow(BaseModel):
    """What POST /cicd/{repo_name}/generate returns — preview only."""

    repo_name: str
    stack: str
    workflow_yaml: str
