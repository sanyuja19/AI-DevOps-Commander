"""
backend/api/repository.py

HTTP routes for repository cloning. Thin by design: validate (Pydantic,
automatic) -> call a service function -> shape the response. No business
logic here.
"""

from fastapi import APIRouter, HTTPException

from models.repository import (
    CloneRequest,
    CloneResponse,
    RepositorySummary,
    RepositoryStats,
)
from models.readiness import ReadinessReport
from services.github_service import (
    clone_repository,
    list_cloned_repositories,
    RepositoryCloneError,
)
from services.repository_scanner import scan_repository, RepositoryNotFoundError
from services.readiness_scorer import compute_readiness_score

router = APIRouter(prefix="/repository", tags=["repository"])


@router.post("/clone", response_model=CloneResponse)
def clone(request: CloneRequest):
    """Clones a public GitHub repo into data/repositories/. Idempotent."""
    try:
        local_path, already_existed = clone_repository(request.repo_url)
    except RepositoryCloneError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return CloneResponse(
        repo_name=local_path.name,
        local_path=str(local_path),
        already_existed=already_existed,
        message=(
            "Repository already existed locally — skipped re-cloning."
            if already_existed
            else "Repository cloned successfully."
        ),
    )


@router.get("/list", response_model=list[RepositorySummary])
def list_repositories():
    """Lists every repository currently cloned to disk."""
    return list_cloned_repositories()


@router.get("/{repo_name}/scan", response_model=RepositoryStats)
def scan(repo_name: str):
    """
    Walks a previously-cloned repo and returns file statistics.
    Must clone the repo first via POST /repository/clone.
    """
    try:
        return scan_repository(repo_name)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{repo_name}/readiness", response_model=ReadinessReport)
def readiness(repo_name: str):
    """
    Scores the repo's DevOps maturity (0-100) across 10 weighted checks:
    Dockerfile, CI/CD, tests, docs, secrets hygiene, etc.
    Must clone the repo first via POST /repository/clone.
    """
    try:
        return compute_readiness_score(repo_name)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
