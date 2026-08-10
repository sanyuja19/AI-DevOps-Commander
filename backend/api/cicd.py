"""
backend/api/cicd.py

HTTP routes for the CI/CD Agent (Milestone 9). Same pattern as
api/docker.py: a preview endpoint and a full auto-PR endpoint.
"""

from fastapi import APIRouter, HTTPException

from models.cicd import CICDWorkflow
from models.pr import PullRequestResult
from services.cicd_agent_service import (
    generate_cicd_workflow,
    open_cicd_pr,
    NoDetectedStackError,
)
from services.repository_scanner import RepositoryNotFoundError
from services.github_service import GitHubWriteError
from rag.generator import GeminiNotConfiguredError, GeminiRequestError

router = APIRouter(prefix="/cicd", tags=["cicd"])


@router.post("/{repo_name}/generate", response_model=CICDWorkflow)
def generate(repo_name: str):
    """
    Generates a GitHub Actions CI workflow tailored to the repo's detected
    stack. Preview only — doesn't write files or touch git.
    """
    try:
        return generate_cicd_workflow(repo_name)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoDetectedStackError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/{repo_name}/pr", response_model=PullRequestResult)
def create_pr(repo_name: str, base_branch: str | None = None):
    """
    Full auto-PR flow: generates the CI workflow, commits it to a new
    branch at .github/workflows/ci.yml, pushes, and opens a pull request.
    Requires GITHUB_TOKEN with write access to the target repo.
    """
    try:
        return open_cicd_pr(repo_name, base_branch=base_branch)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoDetectedStackError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except GitHubWriteError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
