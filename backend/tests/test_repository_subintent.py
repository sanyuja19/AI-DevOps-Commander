"""backend/tests/test_repository_subintent.py"""

import pytest
from agents.repository_subintent import classify_repository_subintent


@pytest.mark.parametrize("question,expected", [
    ("summarize this repository for me", "summarize"),
    ("what does this repo do", "summarize"),
    ("explain the project architecture", "architecture"),
    ("how is the codebase structured", "architecture"),
    ("explain this function to me", "explain_function"),
    ("walk me through the login handler", "explain_function"),
    ("where are the REST APIs implemented", "general"),
    ("which files connect to the database", "general"),
])
def test_classify_repository_subintent(question, expected):
    assert classify_repository_subintent(question) == expected
