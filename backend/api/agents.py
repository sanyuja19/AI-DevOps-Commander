"""
backend/api/agents.py

HTTP route for the LangGraph master router. Thin, same pattern as the
other API files — the exceptions caught here are the union of everything
every wired agent node can raise (repository_agent, docker_agent,
cicd_agent, infra_agent), since whichever node the graph dispatches to,
its exceptions propagate straight up through graph.invoke().
"""

from fastapi import APIRouter, HTTPException

from models.agents import RouteRequest, RouteResponse
from agents.graph import run_router
from services.rag_service import NotIndexedError
from services.repository_scanner import RepositoryNotFoundError
from services.stack_detector import NoDetectedStackError
from services.conversation_service import add_message, SessionNotFoundError
from rag.generator import GeminiNotConfiguredError, GeminiRequestError
from rag.embedder import EmbeddingError

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/{repo_name}/route", response_model=RouteResponse)
def route(repo_name: str, request: RouteRequest):
    """
    Classifies the question's intent and dispatches to the matching agent.
    If session_id is provided (see POST /conversations), the question is
    persisted immediately, and the answer is persisted after a successful
    response — so a failed generation still leaves an honest record that
    the question was asked, without a fabricated answer alongside it.
    """
    if request.session_id:
        try:
            add_message(request.session_id, "user", request.question)
        except SessionNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    try:
        result = run_router(
            repo_name, request.question, top_k=request.top_k, session_id=request.session_id
        )
    except RepositoryNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NotIndexedError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except NoDetectedStackError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except EmbeddingError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if request.session_id:
        add_message(
            request.session_id, "assistant", result["answer"],
            intent=result["intent"], sub_intent=result.get("sub_intent"),
            sources=result.get("sources"),
        )

    return RouteResponse(
        repo_name=repo_name,
        question=request.question,
        intent=result["intent"],
        sub_intent=result.get("sub_intent"),
        answer=result["answer"],
        sources=result.get("sources") or [],
        implemented=result["implemented"],
    )
