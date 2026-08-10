"""
backend/main.py

FastAPI application entrypoint. Run from inside backend/:
    uvicorn main:app --reload
"""

from fastapi import FastAPI

from config.settings import settings
from api.repository import router as repository_router
from api.rag import router as rag_router
from api.agents import router as agents_router
from api.docker import router as docker_router
from api.cicd import router as cicd_router
from api.infra import router as infra_router
from api.logs import router as logs_router
from api.conversations import router as conversations_router

# `title` and `debug` are shown in the auto-generated docs at /docs.
app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

# Registers routes from backend/api/*.py. Each new feature area gets its
# own router file + one line here — main.py never grows route logic itself.
app.include_router(repository_router)
app.include_router(rag_router)
app.include_router(agents_router)
app.include_router(docker_router)
app.include_router(cicd_router)
app.include_router(infra_router)
app.include_router(logs_router)
app.include_router(conversations_router)


@app.get("/")
def root():
    """Basic liveness/info route."""
    return {"message": f"{settings.APP_NAME} is running", "environment": settings.APP_ENV}


@app.get("/health")
def health():
    """Convention endpoint for Docker/Kubernetes health checks and CI smoke tests."""
    return {"status": "ok"}


@app.get("/repository-path")
def repository_path():
    """Proves settings + directory auto-creation work end-to-end."""
    return {
        "repository_dir": str(settings.REPO_DIR),
        "chroma_dir": str(settings.CHROMA_DIR),
        "repository_dir_exists": settings.REPO_DIR.exists(),
        "chroma_dir_exists": settings.CHROMA_DIR.exists(),
    }
