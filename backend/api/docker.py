"""
backend/api/docker.py

HTTP routes for the Docker Agent (Milestone 8). Two endpoints:
- POST /docker/{repo_name}/generate  — preview only, no writes
- POST /docker/{repo_name}/pr        — full auto-PR flow (commit, push, open PR)
"""

from fastapi import APIRouter, HTTPException

from models.docker import DockerArtifacts
from models.pr import PullRequestResult
from services.docker_agent_service import (
    generate_docker_artifacts,
    open_docker_pr,
    NoDetectedStackError,
)
from services.repository_scanner import RepositoryNotFoundError
from services.github_service import GitHubWriteError
from rag.generator import GeminiNotConfiguredError, GeminiRequestError

router = APIRouter(prefix="/docker", tags=["docker"])


@router.post("/{repo_name}/generate", response_model=DockerArtifacts)
def generate(repo_name: str):
    """
    Generates a Dockerfile + docker-compose.yml tailored to the repo's
    detected stack. Preview only — doesn't write files or touch git.
    """
    try:
        return generate_docker_artifacts(repo_name)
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
    Full auto-PR flow: generates Docker artifacts, commits them to a new
    branch, pushes, and opens a pull request. Requires GITHUB_TOKEN with
    write access to the target repo — this only works on repos you own
    or have forked, not arbitrary public repos.
    """
    try:
        return open_docker_pr(repo_name, base_branch=base_branch)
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
