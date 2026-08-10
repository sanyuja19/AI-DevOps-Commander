"""
backend/services/readiness_scorer.py

Turns the file list from repository_scanner.py into a scored DevOps
Readiness Report. Pure heuristics — no LLM call needed, which keeps this
milestone testable without any API key (see ADR-001: this was scheduled
right after the Repository Reader for exactly this reason).
"""

import os

from services.repository_scanner import scan_repository

DEPENDENCY_MANIFESTS = {
    "requirements.txt", "package.json", "pyproject.toml",
    "Pipfile", "go.mod", "Gemfile", "pom.xml", "build.gradle",
}


def _basenames(files: list[str]) -> list[str]:
    return [os.path.basename(f) for f in files]


def _has_dockerfile(files: list[str]) -> bool:
    return any(os.path.basename(f).lower() == "dockerfile" for f in files)


def _has_docker_compose(files: list[str]) -> bool:
    return any("docker-compose" in f.lower() for f in files)


def _has_ci_workflow(files: list[str]) -> bool:
    return any(f.startswith(".github/workflows/") for f in files)


def _has_tests(files: list[str]) -> bool:
    for f in files:
        lower = f.lower()
        parts = lower.split("/")
        if "test" in parts or "tests" in parts:
            return True
        base = os.path.basename(lower)
        if base.startswith("test_") or base.endswith("_test.py") or ".test." in base or ".spec." in base:
            return True
    return False


def _has_readme(files: list[str]) -> bool:
    return any(os.path.basename(f).lower().startswith("readme") for f in files)


def _has_license(files: list[str]) -> bool:
    return any(os.path.basename(f).lower().startswith(("license", "licence")) for f in files)


def _has_gitignore(files: list[str]) -> bool:
    return ".gitignore" in _basenames(files)


def _has_dependency_manifest(files: list[str]) -> bool:
    return any(b in DEPENDENCY_MANIFESTS for b in _basenames(files))


def _has_env_example(files: list[str]) -> bool:
    return any(os.path.basename(f).lower() in (".env.example", "env.example", ".env.sample") for f in files)


def _no_committed_env(files: list[str]) -> bool:
    # Passes (True = good) when NO real .env file is present.
    return ".env" not in _basenames(files)


def _grade_for(score: int) -> str:
    if score >= 90:
        return "A - Excellent"
    if score >= 75:
        return "B - Good"
    if score >= 50:
        return "C - Needs Improvement"
    return "D - Poor"


# Each entry: (key, label, weight, check_fn, recommendation_if_failed)
CHECK_DEFINITIONS = [
    ("dockerfile", "Dockerfile present", 10, _has_dockerfile,
     "Add a Dockerfile to containerize the application for consistent deployments."),
    ("docker_compose", "docker-compose present", 5, _has_docker_compose,
     "Add a docker-compose.yml to simplify local multi-service development."),
    ("ci_workflow", "CI/CD workflow present", 15, _has_ci_workflow,
     "Add a GitHub Actions workflow under .github/workflows/ to automate tests and deployments."),
    ("tests", "Test files present", 15, _has_tests,
     "Add automated tests — no test files were detected in the repository."),
    ("readme", "README present", 10, _has_readme,
     "Add a README.md so new contributors understand the project."),
    ("license", "LICENSE present", 5, _has_license,
     "Add a LICENSE file to clarify how the code can be used."),
    ("gitignore", ".gitignore present", 5, _has_gitignore,
     "Add a .gitignore to prevent build artifacts and secrets from being committed."),
    ("dependency_manifest", "Dependency manifest present", 10, _has_dependency_manifest,
     "Add a dependency manifest (requirements.txt, package.json, etc.) for reproducible installs."),
    ("env_example", ".env.example present", 10, _has_env_example,
     "Add a .env.example documenting required environment variables without real secrets."),
    ("no_committed_secrets", "No .env committed to source control", 15, _no_committed_env,
     "A real .env file was found in the repository — remove it and rotate any secrets it contained immediately."),
]


def compute_readiness_score(repo_name: str) -> dict:
    """
    Reuses the Milestone 3 scanner (no re-cloning, no re-walking the tree)
    and runs every check against its file list.
    """
    scan = scan_repository(repo_name)  # raises RepositoryNotFoundError if not cloned
    files = scan["files"]

    checks = []
    total_earned = 0
    for key, label, weight, check_fn, recommendation in CHECK_DEFINITIONS:
        passed = check_fn(files)
        earned = weight if passed else 0
        total_earned += earned
        checks.append({
            "key": key,
            "label": label,
            "passed": passed,
            "points_earned": earned,
            "points_possible": weight,
            "recommendation": None if passed else recommendation,
        })

    return {
        "repo_name": repo_name,
        "score": total_earned,
        "grade": _grade_for(total_earned),
        "checks": checks,
    }
