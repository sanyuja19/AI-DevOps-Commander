"""
backend/services/log_agent_service.py

Milestone 11: Log Analysis Agent. Analyzes pasted log text (Docker,
CI/CD, Kubernetes, build failures) with optional repository context for
grounding. Repo context is best-effort: if the repo isn't cloned or has
no recognizable manifest, analysis proceeds without it rather than
failing — log troubleshooting shouldn't require a perfectly-set-up repo.
"""

from prompts.log_prompt import LOG_PROMPT
from rag.generator import invoke_llm
from services.stack_detector import detect_stack, NoDetectedStackError
from services.repository_scanner import RepositoryNotFoundError

MAX_LOG_CHARS = 8000


def _build_stack_context(repo_name: str | None) -> str:
    if not repo_name:
        return "No repository specified; analyze based on the logs alone."
    try:
        stack_info = detect_stack(repo_name)
        return f"Repository context: detected stack is {stack_info['stack']} (from {stack_info['manifest_file']})."
    except (RepositoryNotFoundError, NoDetectedStackError):
        # Graceful degradation, not a failure: log analysis is still
        # useful without repo context, so we don't propagate these errors.
        return "No repository context available (repo not cloned or stack undetermined); analyze based on the logs alone."


def analyze_logs(log_text: str, repo_name: str | None = None) -> dict:
    """
    Returns {"repo_name", "analysis", "truncated"}.
    log_text is truncated to MAX_LOG_CHARS to keep prompt size/cost bounded
    — a full CI run's log can be enormous, and the most recent lines
    (which we keep, via the tail) are almost always the ones that matter
    for diagnosing a failure.
    """
    truncated = len(log_text) > MAX_LOG_CHARS
    effective_log_text = log_text[-MAX_LOG_CHARS:] if truncated else log_text

    stack_context = _build_stack_context(repo_name)
    if truncated:
        stack_context += (
            f" NOTE: the provided log was truncated to the last {MAX_LOG_CHARS} "
            f"characters; earlier output may be missing."
        )

    messages = LOG_PROMPT.format_messages(stack_context=stack_context, log_text=effective_log_text)
    analysis = invoke_llm(messages)

    return {"repo_name": repo_name, "analysis": analysis, "truncated": truncated}
