"""
backend/api/logs.py

HTTP route for the Log Analysis Agent (Milestone 11). Not nested under
/repository/{repo_name} like the other agents — repo context here is
optional, so the endpoint takes repo_name in the request body instead of
the URL path.
"""

from fastapi import APIRouter, HTTPException

from models.logs import AnalyzeLogsRequest, AnalyzeLogsResponse
from services.log_agent_service import analyze_logs
from rag.generator import GeminiNotConfiguredError, GeminiRequestError

router = APIRouter(prefix="/logs", tags=["logs"])


@router.post("/analyze", response_model=AnalyzeLogsResponse)
def analyze(request: AnalyzeLogsRequest):
    """
    Analyzes pasted logs (Docker, CI/CD, Kubernetes, build failures) and
    returns a structured diagnosis: what happened, probable causes,
    suggested fixes, and a relevant best practice. repo_name is optional.
    """
    try:
        return analyze_logs(request.log_text, repo_name=request.repo_name)
    except GeminiNotConfiguredError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except GeminiRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
