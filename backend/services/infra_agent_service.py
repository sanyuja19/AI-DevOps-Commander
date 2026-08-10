"""
backend/services/infra_agent_service.py

Milestone 10: Infrastructure Agent. Two distinct capabilities:
- recommend_deployment_platform(): reasons about the repo's actual
  characteristics (stack, containerization, Readiness Score signals)
  before recommending a platform — advisory only, generates no files.
- generate_infra_artifacts(): generates Terraform + Kubernetes manifests
  for an already-chosen platform.

Reuses stack detection (Milestone 8/9) and the Readiness Score
(Milestone 3.5) as grounding signals for the recommendation — this is
exactly the kind of cross-milestone reuse the layered architecture was
built for.
"""

import time

from prompts.infra_prompt import RECOMMENDATION_PROMPT, IAC_PROMPT
from rag.generator import invoke_llm
from services.stack_detector import detect_stack, read_readme_excerpt, NoDetectedStackError
from services.readiness_scorer import compute_readiness_score
from services.github_service import (
    get_default_branch,
    create_branch_with_files,
    push_branch,
    open_pull_request,
)

SPLIT_MARKER = "---KUBERNETES---"
VALID_PLATFORMS = {
    "aws": "AWS", "azure": "Azure", "render": "Render",
    "railway": "Railway", "digitalocean": "DigitalOcean",
}


class InvalidPlatformError(Exception):
    """Raised when target_platform isn't one of the five supported platforms."""


def _normalize_platform(target_platform: str) -> str:
    key = target_platform.strip().lower()
    if key not in VALID_PLATFORMS:
        raise InvalidPlatformError(
            f"'{target_platform}' isn't a supported platform. "
            f"Choose one of: {', '.join(VALID_PLATFORMS.values())}."
        )
    return VALID_PLATFORMS[key]


def _readiness_summary(checks: list[dict]) -> str:
    """Turns the Readiness Score's check list into a short prompt-ready summary."""
    parts = [f"{c['label']}: {'yes' if c['passed'] else 'no'}" for c in checks]
    return "; ".join(parts)


def recommend_deployment_platform(repo_name: str) -> dict:
    """
    Advisory only — generates no files. Returns
    {"repo_name", "stack", "readiness_score", "recommendation"}.
    """
    stack_info = detect_stack(repo_name)  # raises RepositoryNotFoundError / NoDetectedStackError
    readiness = compute_readiness_score(repo_name)
    readme_excerpt = read_readme_excerpt(repo_name)

    has_dockerfile = next(
        (c["passed"] for c in readiness["checks"] if c["key"] == "dockerfile"), False
    )

    messages = RECOMMENDATION_PROMPT.format_messages(
        repo_name=repo_name,
        stack=stack_info["stack"],
        has_dockerfile=has_dockerfile,
        readiness_score=readiness["score"],
        readiness_summary=_readiness_summary(readiness["checks"]),
        readme_excerpt=readme_excerpt,
    )
    recommendation = invoke_llm(messages)

    return {
        "repo_name": repo_name,
        "stack": stack_info["stack"],
        "readiness_score": readiness["score"],
        "recommendation": recommendation,
    }


def _parse_iac_response(raw: str) -> tuple[str, str]:
    """Same defensive marker-split pattern as the Docker Agent — LLMs
    don't always follow the exact format even when instructed to."""
    if SPLIT_MARKER in raw:
        terraform_part, k8s_part = raw.split(SPLIT_MARKER, 1)
        return terraform_part.strip(), k8s_part.strip()
    return raw.strip(), ""


def generate_infra_artifacts(repo_name: str, target_platform: str = "aws") -> dict:
    """
    Pure generation — does not write anything to disk or touch git.
    Returns {"repo_name", "stack", "target_platform", "terraform", "kubernetes_manifests"}.
    """
    platform = _normalize_platform(target_platform)  # raises InvalidPlatformError
    stack_info = detect_stack(repo_name)
    readme_excerpt = read_readme_excerpt(repo_name)

    messages = IAC_PROMPT.format_messages(
        repo_name=repo_name,
        stack=stack_info["stack"],
        target_platform=platform,
        manifest_file=stack_info["manifest_file"],
        manifest_content=stack_info["manifest_content"],
        readme_excerpt=readme_excerpt,
    )
    raw = invoke_llm(messages)
    terraform, kubernetes_manifests = _parse_iac_response(raw)

    return {
        "repo_name": repo_name,
        "stack": stack_info["stack"],
        "target_platform": platform,
        "terraform": terraform,
        "kubernetes_manifests": kubernetes_manifests,
    }


def open_infra_pr(repo_name: str, target_platform: str = "aws", base_branch: str | None = None) -> dict:
    """
    Full auto-PR flow: generate Terraform + K8s manifests -> commit to a
    new branch (infra/main.tf, k8s/deployment.yaml) -> push -> open a PR.
    Requires GITHUB_TOKEN with write access to the target repo.
    """
    artifacts = generate_infra_artifacts(repo_name, target_platform)

    if base_branch is None:
        base_branch = get_default_branch(repo_name)

    branch_name = f"ai-devops-commander/add-infra-{int(time.time())}"
    files = {"infra/main.tf": artifacts["terraform"]}
    if artifacts["kubernetes_manifests"]:
        files["k8s/deployment.yaml"] = artifacts["kubernetes_manifests"]

    create_branch_with_files(
        repo_name, branch_name, files,
        commit_message=f"Add {artifacts['target_platform']} infrastructure config (AI DevOps Commander)",
    )
    push_branch(repo_name, branch_name)
    pr = open_pull_request(
        repo_name, branch_name,
        title=f"Add {artifacts['target_platform']} infrastructure config",
        body=(
            "Auto-generated by AI DevOps Commander's Infrastructure Agent, "
            f"targeting {artifacts['target_platform']} based on the repo's "
            f"detected stack ({artifacts['stack']}). Please review before "
            "merging — generated infrastructure config should always be "
            "checked, not applied blindly."
        ),
        base_branch=base_branch,
    )

    return {**pr, "branch_name": branch_name, "stack": artifacts["stack"]}
