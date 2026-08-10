"""
backend/agents/repository_subintent.py

Classifies a repository_qa question into a finer-grained sub-intent, so
the Repository Agent can pick a purpose-built prompt/retrieval strategy
instead of one generic prompt handling summarize/architecture/function/
general questions identically. Same keyword-based tradeoff as the master
router's classify_intent (agents/intent_classifier.py): free, instant,
fully testable without an API key.
"""

from typing import Literal

RepositorySubIntent = Literal["summarize", "architecture", "explain_function", "general"]

_SUMMARIZE_KEYWORDS = ("summarize", "summary", "overview", "what does this repo do",
                       "what does this project do", "what is this project", "what is this repo")
_ARCHITECTURE_KEYWORDS = ("architecture", "structure", "how is this organized",
                          "how is this structured", "design", "layered", "module")
_FUNCTION_KEYWORDS = ("explain this function", "explain the function", "what does this function",
                      "explain this code", "explain the code", "walk me through")


def classify_repository_subintent(question: str) -> RepositorySubIntent:
    lowered = question.lower()

    if any(kw in lowered for kw in _SUMMARIZE_KEYWORDS):
        return "summarize"
    if any(kw in lowered for kw in _ARCHITECTURE_KEYWORDS):
        return "architecture"
    if any(kw in lowered for kw in _FUNCTION_KEYWORDS):
        return "explain_function"
    return "general"
