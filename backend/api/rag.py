"""
backend/api/rag.py

HTTP routes for the RAG pipeline. Thin by design, same pattern as
api/repository.py: validate -> call service -> shape response.
"""

from fastapi import APIRouter, HTTPException

from models.rag import IndexResponse, QueryRequest, QueryResponse
from models.chat import AskRequest, AskResponse
from services.rag_service import index_repository, query_repository, ask_repository, NotIndexedError
from services.repository_scanner import RepositoryNotFoundError
from rag.generator import GeminiNotConfiguredError, GeminiRequestError
from rag.embedder import EmbeddingError

router = APIRouter(prefix="/rag", tags=["rag"])


@router.post("/{repo_name}/index", response_model=IndexResponse)
def index(repo_name: str):
    """
    Loads, chunks, embeds, and stores every supported file in the repo.
    Safe to call again later (e.g. after the repo changes) — it resets
    the collection first, so it never duplicates stale chunks.
    """
    try:
        return index_repository(repo_name)
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/{repo_name}/query", response_model=QueryResponse)
def query(repo_name: str, request: QueryRequest):
    """Semantic search over a repo's indexed chunks. Index the repo first."""
    try:
        results = query_repository(repo_name, request.query, top_k=request.top_k)
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if not results:
        raise HTTPException(
            status_code=404,
            detail=f"No indexed data for '{repo_name}'. Call POST /rag/{repo_name}/index first.",
        )
    return QueryResponse(repo_name=repo_name, query=request.query, results=results)


@router.post("/{repo_name}/ask", response_model=AskResponse)
def ask(repo_name: str, request: AskRequest):
    """
    Full RAG Q&A: retrieves relevant chunks, then asks Gemini to answer
    grounded in that context. Requires the repo to be indexed first
    (POST /rag/{repo_name}/index) and GEMINI_API_KEY set in .env.
    """
    try:
        return ask_repository(repo_name, request.question, top_k=request.top_k)
    except NotIndexedError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
