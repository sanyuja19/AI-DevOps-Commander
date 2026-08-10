"""backend/tests/test_repository_scanner.py"""

import pytest
from services.repository_scanner import scan_repository, resolve_repo_path, RepositoryNotFoundError


def test_scan_finds_expected_files(sample_repo):
    result = scan_repository(sample_repo)
    assert "Dockerfile" in result["files"]
    assert "requirements.txt" in result["files"]
    assert ".github/workflows/ci.yml" in result["files"]
    assert "tests/test_sample.py" in result["files"]
    assert result["supported_files"] > 0


def test_scan_nonexistent_repo_raises():
    with pytest.raises(RepositoryNotFoundError):
        scan_repository("this-repo-does-not-exist-anywhere")


def test_resolve_repo_path_nonexistent_raises():
    with pytest.raises(RepositoryNotFoundError):
        resolve_repo_path("this-repo-does-not-exist-anywhere")
