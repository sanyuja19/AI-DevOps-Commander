"""
backend/services/repository_agent_service.py

The real Repository Agent (Milestone 7, extended in Milestone 13). Where
services/rag_service.py's ask_repository() treats every question
identically, this dispatches by sub-intent to a purpose-built strategy:

  summarize        -> skip retrieval, use README + file tree + language
                       breakdown directly (retrieval misses "big picture"
                       questions — the relevant chunks aren't any single
                       file, they're the shape of the whole repo)
  architecture      -> retrieval with doubled top_k + architecture-focused prompt
  explain_function  -> retrieval + precision-focused prompt
  general           -> retrieval + GENERAL_PROMPT, OR (Milestone 13)
                        HISTORY_AWARE_PROMPT if a session_id with prior
                        messages is provided — enabling real follow-up
                        questions across requests, not just within one
                        graph execution.
"""

from agents.repository_subintent import classify_repository_subintent
from prompts.repository_prompts import (
    SUMMARY_PROMPT,
    ARCHITECTURE_PROMPT,
    FUNCTION_PROMPT,
    GENERAL_PROMPT,
    HISTORY_AWARE_PROMPT,
)
from rag.generator import invoke_llm, format_context
from services.rag_service import query_repository, NotIndexedError
from services.repository_scanner import scan_repository, resolve_repo_path
from services.conversation_service import format_history_for_prompt

MAX_README_CHARS = 3000
MAX_FILE_LIST_PREVIEW = 60

_RETRIEVAL_PROMPTS = {
    "architecture": ARCHITECTURE_PROMPT,
    "explain_function": FUNCTION_PROMPT,
    "general": GENERAL_PROMPT,
}


def _read_readme_excerpt(repo_name: str) -> str:
    repo_path = resolve_repo_path(repo_name)
    for candidate in ("README.md", "README", "readme.md", "Readme.md"):
        candidate_path = repo_path / candidate
        if candidate_path.exists():
            try:
                return candidate_path.read_text(encoding="utf-8")[:MAX_README_CHARS]
            except (UnicodeDecodeError, OSError):
                continue
    return "(no README found in this repository)"


def _answer_summarize(repo_name: str, question: str) -> dict:
    scan = scan_repository(repo_name)  # raises RepositoryNotFoundError if uncloned
    readme_excerpt = _read_readme_excerpt(repo_name)

    language_breakdown = ", ".join(
        f"{ext} ({count})"
        for ext, count in sorted(scan["language_breakdown"].items(), key=lambda kv: -kv[1])
    ) or "(no recognized source files)"

    file_list_preview = "\n".join(scan["files"][:MAX_FILE_LIST_PREVIEW])
    if len(scan["files"]) > MAX_FILE_LIST_PREVIEW:
        file_list_preview += f"\n... and {len(scan['files']) - MAX_FILE_LIST_PREVIEW} more files"

    messages = SUMMARY_PROMPT.format_messages(
        repo_name=repo_name,
        language_breakdown=language_breakdown,
        file_list=file_list_preview,
        readme_excerpt=readme_excerpt,
        question=question,
    )
    answer = invoke_llm(messages)

    sources = ["README"] if "no README found" not in readme_excerpt else []
    return {"answer": answer, "sources": sources}


def _answer_via_retrieval(
    repo_name: str, question: str, sub_intent: str, top_k: int, session_id: str | None
) -> dict:
    effective_top_k = min(top_k * 2, 20) if sub_intent == "architecture" else top_k
    chunks = query_repository(repo_name, question, top_k=effective_top_k)
    if not chunks:
        raise NotIndexedError(
            f"No indexed data for '{repo_name}'. Call POST /rag/{repo_name}/index first."
        )

    # History-aware prompting only applies to the 'general' sub-intent —
    # architecture/function questions are already grounded by a specific
    # retrieval strategy, and mixing in unrelated prior turns there would
    # dilute the precision those prompts are designed for.
    history = format_history_for_prompt(session_id) if (session_id and sub_intent == "general") else ""

    if history:
        messages = HISTORY_AWARE_PROMPT.format_messages(
            history=history, context=format_context(chunks), question=question
        )
    else:
        prompt = _RETRIEVAL_PROMPTS[sub_intent]
        messages = prompt.format_messages(context=format_context(chunks), question=question)

    answer = invoke_llm(messages)
    sources = sorted({c["source"] for c in chunks})
    return {"answer": answer, "sources": sources}


def answer_repository_question(
    repo_name: str, question: str, top_k: int = 5, session_id: str | None = None
) -> dict:
    """
    Entry point used by the LangGraph repository_agent node.
    Returns {"answer": str, "sources": list[str], "sub_intent": str}.
    """
    sub_intent = classify_repository_subintent(question)

    if sub_intent == "summarize":
        result = _answer_summarize(repo_name, question)
    else:
        result = _answer_via_retrieval(repo_name, question, sub_intent, top_k, session_id)

    result["sub_intent"] = sub_intent
    return result
