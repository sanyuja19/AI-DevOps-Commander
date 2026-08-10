"""
backend/api/infra.py

HTTP routes for the Infrastructure Agent (Milestone 10): a recommendation
endpoint (advisory only), a generation endpoint (preview), and the
familiar auto-PR endpoint.
"""

from fastapi import APIRouter, HTTPException

from models.infra import DeploymentRecommendation, InfraArtifacts
from models.pr import PullRequestResult
from services.infra_agent_service import (
    recommend_deployment_platform,
    generate_infra_artifacts,
    open_infra_pr,
    InvalidPlatformError,
)
from services.stack_detector import NoDetectedStackError
from services.repository_scanner import RepositoryNotFoundError
from services.github_service import GitHubWriteError
from rag.generator import GeminiNotConfiguredError, GeminiRequestError

router = APIRouter(prefix="/infra", tags=["infra"])


@router.get("/{repo_name}/recommend", response_model=DeploymentRecommendation)
def recommend(repo_name: str):
    """
    Recommends a deployment platform (AWS/Azure/Render/Railway/
    DigitalOcean) based on the repo's stack and DevOps Readiness Score.
    Advisory only — generates no files.
    """
    try:
        return recommend_deployment_platform(repo_name)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoDetectedStackError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/{repo_name}/generate", response_model=InfraArtifacts)
def generate(repo_name: str, target_platform: str = "aws"):
    """
    Generates Terraform + Kubernetes manifests for the given platform
    (aws/azure/render/railway/digitalocean). Preview only — doesn't write
    files or touch git.
    """
    try:
        return generate_infra_artifacts(repo_name, target_platform)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoDetectedStackError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidPlatformError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/{repo_name}/pr", response_model=PullRequestResult)
def create_pr(repo_name: str, target_platform: str = "aws", base_branch: str | None = None):
    """
    Full auto-PR flow: generates Terraform + K8s manifests, commits them
    to a new branch, pushes, and opens a pull request. Requires
    GITHUB_TOKEN with write access to the target repo.
    """
    try:
        return open_infra_pr(repo_name, target_platform=target_platform, base_branch=base_branch)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoDetectedStackError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidPlatformError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except GitHubWriteError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
