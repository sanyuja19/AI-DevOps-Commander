"""
backend/rag/generator.py

Wraps Gemini (via LangChain's ChatGoogleGenerativeAI) as a low-level "talk
to the LLM" utility. Deliberately does NOT hardcode which prompt template
to use — that decision belongs to the caller (services/rag_service.py for
generic Q&A, services/repository_agent_service.py for sub-intent-specific
prompts added in Milestone 7). This keeps one Gemini client/error-handling
implementation shared across every prompt variant, instead of duplicating
it per sub-intent.
"""

from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import settings
from prompts.rag_prompt import RAG_PROMPT


class GeminiNotConfiguredError(Exception):
    """Raised when GEMINI_API_KEY isn't set but a Gemini call was attempted."""


class GeminiRequestError(Exception):
    """Raised when the Gemini API call itself fails (bad key, network, quota)."""


_llm: ChatGoogleGenerativeAI | None = None


def _get_llm() -> ChatGoogleGenerativeAI:
    global _llm
    if _llm is None:
        if not settings.GEMINI_API_KEY:
            raise GeminiNotConfiguredError(
                "GEMINI_API_KEY is not set. Add it to your .env file to enable "
                "Gemini-powered answers. Get a key at https://aistudio.google.com/apikey"
            )
        _llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.2,  # low temperature: we want grounded, factual answers, not creative ones
        )
    return _llm


def format_context(chunks: list[dict]) -> str:
    """Public: shared by any caller that needs to turn retrieved chunks
    into the labeled context block a prompt expects."""
    parts = [f"[{i}] (source: {c['source']})\n{c['content']}" for i, c in enumerate(chunks, start=1)]
    return "\n\n".join(parts)


def invoke_llm(messages) -> str:
    """
    Low-level call: takes already-formatted LangChain messages (from any
    prompt template's .format_messages()), returns the text response.

    Raises GeminiNotConfiguredError if no API key is set, or
    GeminiRequestError if the API call itself fails.
    """
    llm = _get_llm()
    try:
        response = llm.invoke(messages)
    except Exception as exc:
        # Wrap SDK-level failures (auth, network, quota, model-not-found)
        # in our own exception so the API layer can return a clean error
        # instead of an unhandled traceback.
        raise GeminiRequestError(f"Gemini API request failed: {exc}") from exc

    return response.content


def generate_answer(question: str, chunks: list[dict]) -> str:
    """
    Convenience wrapper for the generic RAG prompt (used by the plain
    /rag/{repo}/ask endpoint). Sub-intent-specific flows in
    repository_agent_service.py call invoke_llm() directly with their own
    prompt template instead of this function.
    """
    messages = RAG_PROMPT.format_messages(
        context=format_context(chunks),
        question=question,
    )
    return invoke_llm(messages)
