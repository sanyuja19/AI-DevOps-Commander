"""
backend/tests/conftest.py

Shared pytest fixtures. sample_repo builds a real local git repository
directly under data/repositories/ — NOT cloned from GitHub. This is a
deliberate choice: a test suite that depends on live network access to
GitHub is slower and can fail for reasons that have nothing to do with
this codebase (GitHub being briefly unreachable, rate limits, etc).
Building the fixture locally makes every test deterministic and fully
offline-safe.
"""

import shutil
import sys
from pathlib import Path

import pytest

# Allow `pytest` to be run from backend/ and resolve `import config`,
# `import services`, etc. the same way main.py does.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from git import Repo
from config.settings import settings

SAMPLE_REPO_NAME = "sample-test-repo"


@pytest.fixture
def sample_repo():
    """
    A fully-formed, well-equipped repo: Dockerfile, docker-compose.yml,
    a CI workflow, tests, README, LICENSE, .gitignore, .env.example, and
    a requirements.txt (Python stack) — everything the DevOps Readiness
    Score checks for, so a well-formed fixture should score 100/100.
    """
    repo_path = settings.REPO_DIR / SAMPLE_REPO_NAME
    if repo_path.exists():
        shutil.rmtree(repo_path)
    repo_path.mkdir(parents=True)

    (repo_path / "README.md").write_text("# Sample Repo\nA fixture repo for automated tests.\n")
    (repo_path / "requirements.txt").write_text("fastapi==0.100.0\npytest==7.4.0\n")
    (repo_path / "Dockerfile").write_text("FROM python:3.12-slim\nWORKDIR /app\n")
    (repo_path / "docker-compose.yml").write_text("services:\n  app:\n    build: .\n")
    (repo_path / ".gitignore").write_text("__pycache__/\n.env\n")
    (repo_path / "LICENSE").write_text("MIT License\n")
    (repo_path / ".env.example").write_text("API_KEY=your-key-here\n")

    workflows_dir = repo_path / ".github" / "workflows"
    workflows_dir.mkdir(parents=True)
    (workflows_dir / "ci.yml").write_text("name: CI\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n")

    tests_dir = repo_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_sample.py").write_text("def test_x():\n    assert True\n")

    repo = Repo.init(repo_path, initial_branch="main")
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test Fixture")
        cw.set_value("user", "email", "fixture@example.com")

    all_files = [str(p) for p in repo_path.rglob("*") if p.is_file() and ".git" not in p.parts]
    repo.index.add(all_files)
    repo.index.commit("Initial commit")

    yield SAMPLE_REPO_NAME

    shutil.rmtree(repo_path, ignore_errors=True)


@pytest.fixture
def bare_repo():
    """A minimal repo with only a README — no Dockerfile, no manifest,
    no tests. Used to test detection failures and low readiness scores."""
    repo_path = settings.REPO_DIR / "bare-test-repo"
    if repo_path.exists():
        shutil.rmtree(repo_path)
    repo_path.mkdir(parents=True)
    (repo_path / "README.md").write_text("# Bare Repo\n")

    repo = Repo.init(repo_path, initial_branch="main")
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test Fixture")
        cw.set_value("user", "email", "fixture@example.com")
    repo.index.add([str(repo_path / "README.md")])
    repo.index.commit("Initial commit")

    yield "bare-test-repo"

    shutil.rmtree(repo_path, ignore_errors=True)
