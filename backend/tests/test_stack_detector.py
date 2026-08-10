"""backend/tests/test_stack_detector.py"""

import pytest
from services.stack_detector import detect_stack, read_readme_excerpt, NoDetectedStackError


def test_detects_python_from_requirements_txt(sample_repo):
    result = detect_stack(sample_repo)
    assert result["stack"] == "Python"
    assert result["manifest_file"] == "requirements.txt"
    assert "fastapi" in result["manifest_content"]


def test_no_manifest_raises(bare_repo):
    with pytest.raises(NoDetectedStackError):
        detect_stack(bare_repo)


def test_readme_excerpt_found(sample_repo):
    excerpt = read_readme_excerpt(sample_repo)
    assert "Sample Repo" in excerpt
