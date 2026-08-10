"""backend/tests/test_intent_classifier.py"""

import pytest
from agents.intent_classifier import classify_intent


@pytest.mark.parametrize("question,expected", [
    ("how does the authentication flow work?", "repository_qa"),
    ("explain the project architecture", "repository_qa"),
    ("where are the REST APIs implemented", "repository_qa"),
    ("generate a dockerfile for this repo", "docker"),
    ("set up a github actions workflow", "cicd"),
    ("recommend terraform config for AWS deployment", "infrastructure"),
    ("my docker logs show a crash on startup", "logs"),  # overlapping keywords — logs wins
])
def test_classify_intent(question, expected):
    assert classify_intent(question) == expected
