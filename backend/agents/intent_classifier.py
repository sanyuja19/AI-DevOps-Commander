"""
backend/agents/intent_classifier.py

Classifies a question into an intent using keyword matching, not an LLM
call. This is a deliberate tradeoff: it's free, instant, and fully
testable without GEMINI_API_KEY, at the cost of being less flexible than
LLM-based classification for oddly-phrased questions. If that rigidity
becomes a real problem once more agents exist (Milestone 8+), this is the
one function to swap for an LLM-based classifier — nothing else in the
graph needs to change, since every node only depends on state["intent"].
"""

from agents.state import Intent

# Ordered so more specific/overlapping keywords are checked first. "logs"
# is checked before "docker" deliberately: a question like "my docker logs
# show a crash" mentions both, but the actual intent is log analysis, not
# Dockerfile generation. Order here encodes that priority.
_KEYWORD_MAP: list[tuple[Intent, tuple[str, ...]]] = [
    ("logs", ("log", "logs", "error trace", "stack trace", "crash", "failing build")),
    ("docker", ("docker", "dockerfile", "container", "containerize")),
    ("cicd", ("ci/cd", "ci ", " cd ", "github actions", "pipeline", "workflow")),
    ("infrastructure", ("terraform", "kubernetes", "k8s", "aws", "azure", "deploy", "infrastructure", "cloud")),
]


def classify_intent(question: str) -> Intent:
    lowered = f" {question.lower()} "
    for intent, keywords in _KEYWORD_MAP:
        if any(keyword in lowered for keyword in keywords):
            return intent
    # Default: general questions about the repo's code/architecture
    return "repository_qa"
