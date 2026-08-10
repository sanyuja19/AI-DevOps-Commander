"""
backend/services/github_service.py

Business logic for working with GitHub repositories. Kept separate from
api/ so it's testable and reusable outside HTTP (LangGraph agents will
call these same functions directly later, no HTTP involved).

Design note (see docs/architecture-decisions.md, ADR-001):
    Read functions (clone, list) were added in Milestone 2. Write
    functions (create_branch_with_files, push_branch, open_pull_request)
    were added in Milestone 8 for the auto-PR feature. Split deliberately
    into a local-only tier (branch + commit — no credentials, no network,
    fully testable anywhere) and a network tier (push + open PR — needs
    GITHUB_TOKEN with write access to the target repo). Auto-PR only
    works on repos you have write access to: your own repos or forks,
    not arbitrary public repos — that's a GitHub permission boundary,
    not a limitation of this code.
"""

import re
import shutil
import time
from pathlib import Path

from git import Repo, GitCommandError
import requests

from config.settings import settings
from services.repository_scanner import resolve_repo_path


class RepositoryCloneError(Exception):
    """Raised when a repository cannot be cloned (bad URL, network, etc.)."""


class GitHubWriteError(Exception):
    """Raised when a write operation (branch/commit/push/PR) fails."""


def _extract_repo_name(repo_url: str) -> str:
    """'https://github.com/octocat/Hello-World(.git)' -> 'Hello-World'."""
    name = repo_url.rstrip("/").split("/")[-1]
    name = re.sub(r"\.git$", "", name)
    if not name:
        raise RepositoryCloneError(f"Could not determine repo name from URL: {repo_url}")
    return name


def get_local_path(repo_url: str) -> Path:
    """Where a given repo URL would live on disk, without cloning it."""
    return settings.REPO_DIR / _extract_repo_name(repo_url)


def clone_repository(repo_url: str) -> tuple[Path, bool]:
    """
    Clones repo_url into data/repositories/<repo-name>.
    Returns (local_path, already_existed). Idempotent: calling twice with
    the same URL is safe — the second call skips re-cloning.
    """
    local_path = get_local_path(repo_url)

    if local_path.exists() and any(local_path.iterdir()):
        return local_path, True

    if local_path.exists():
        shutil.rmtree(local_path)  # clean up a broken/partial previous clone

    try:
        Repo.clone_from(repo_url, local_path, depth=1)
    except GitCommandError as exc:
        if local_path.exists():
            shutil.rmtree(local_path, ignore_errors=True)
        raise RepositoryCloneError(
            f"Failed to clone '{repo_url}'. Check the URL is correct and "
            f"the repository is public. (git error: {exc})"
        ) from exc

    return local_path, False


def list_cloned_repositories() -> list[dict]:
    """Lists every repo currently sitting in data/repositories/."""
    if not settings.REPO_DIR.exists():
        return []
    return [
        {"repo_name": p.name, "local_path": str(p)}
        for p in sorted(settings.REPO_DIR.iterdir())
        if p.is_dir()
    ]


# ============================================================
# Write-capable functions (Milestone 8 — auto-PR)
# ============================================================

def get_default_branch(repo_name: str) -> str:
    """
    The branch currently checked out. For a fresh shallow clone (see
    clone_repository above), this IS the repo's actual default branch —
    more reliable than assuming "main" (plenty of repos still use
    "master" or something else entirely).
    """
    repo_path = resolve_repo_path(repo_name)
    return Repo(repo_path).active_branch.name


def create_branch_with_files(
    repo_name: str, branch_name: str, files: dict[str, str], commit_message: str
) -> None:
    """
    Fully local: creates a new branch off the current HEAD, writes the
    given files (relative_path -> content), and commits. No network, no
    credentials — testable in any environment, including this sandbox.
    """
    repo_path = resolve_repo_path(repo_name)
    repo = Repo(repo_path)

    if branch_name in [h.name for h in repo.heads]:
        raise GitHubWriteError(f"Branch '{branch_name}' already exists locally.")

    new_branch = repo.create_head(branch_name)
    new_branch.checkout()

    for rel_path, content in files.items():
        file_path = repo_path / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        repo.index.add([str(file_path)])

    # A commit needs an identity. Set one locally for this repo only (not
    # globally) if none is configured, so this works even on a machine
    # with no git identity set up yet.
    with repo.config_writer() as cw:
        if not cw.has_section("user"):
            cw.set_value("user", "name", "AI DevOps Commander")
            cw.set_value("user", "email", "ai-devops-commander@example.com")

    repo.index.commit(commit_message)


def push_branch(repo_name: str, branch_name: str) -> None:
    """
    Pushes a locally-created branch to origin. Requires GITHUB_TOKEN with
    write access to the target repo — pushing to a repo you don't own
    (or haven't forked) will correctly fail here with a clear error, not
    a crash.
    """
    if not settings.GITHUB_TOKEN:
        raise GitHubWriteError(
            "GITHUB_TOKEN is not set. Add it to your .env file to push branches "
            "and open pull requests. Generate one (with 'repo' scope) at "
            "https://github.com/settings/tokens"
        )
    repo_path = resolve_repo_path(repo_name)
    repo = Repo(repo_path)

    origin_url = next(repo.remote("origin").urls)
    # Inject the token into the HTTPS remote URL for this push only —
    # never written to disk or the repo's permanent git config.
    authed_url = origin_url.replace("https://", f"https://{settings.GITHUB_TOKEN}@")

    try:
        repo.git.push(authed_url, branch_name)
    except GitCommandError as exc:
        raise GitHubWriteError(
            f"Failed to push branch '{branch_name}'. Check that GITHUB_TOKEN has "
            f"write access to this repository — auto-PR only works on repos you "
            f"own or have forked, not arbitrary public repos. (git error: {exc})"
        ) from exc


def _get_owner_repo(repo: Repo) -> str:
    """Extracts 'owner/repo' from the origin remote URL — needed for the
    GitHub API, which addresses repos by owner/repo, not local folder name."""
    url = next(repo.remote("origin").urls)
    if url.startswith("git@github.com:"):
        path = url.split("git@github.com:", 1)[1]
    else:
        path = url.split("github.com/", 1)[1]
    return path.rstrip("/").removesuffix(".git")


def open_pull_request(
    repo_name: str, branch_name: str, title: str, body: str, base_branch: str
) -> dict:
    """
    Opens a PR via the GitHub REST API. Requires GITHUB_TOKEN with write
    access to the target repo. Returns {"pr_url": str, "pr_number": int}.
    """
    if not settings.GITHUB_TOKEN:
        raise GitHubWriteError(
            "GITHUB_TOKEN is not set. Add it to your .env file to open pull requests."
        )
    repo_path = resolve_repo_path(repo_name)
    repo = Repo(repo_path)
    owner_repo = _get_owner_repo(repo)

    try:
        response = requests.post(
            f"https://api.github.com/repos/{owner_repo}/pulls",
            headers={
                "Authorization": f"Bearer {settings.GITHUB_TOKEN}",
                "Accept": "application/vnd.github+json",
            },
            json={"title": title, "head": branch_name, "base": base_branch, "body": body},
            timeout=30,
        )
    except requests.RequestException as exc:
        raise GitHubWriteError(f"GitHub API request failed: {exc}") from exc

    if response.status_code >= 400:
        raise GitHubWriteError(
            f"GitHub API rejected the pull request (status {response.status_code}): "
            f"{response.text[:300]}"
        )

    data = response.json()
    return {"pr_url": data["html_url"], "pr_number": data["number"]}
