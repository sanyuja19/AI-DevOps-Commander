"""
backend/models/rag.py

Schemas for the RAG pipeline endpoints (Milestone 4).
"""

from pydantic import BaseModel, Field


class IndexResponse(BaseModel):
    """What POST /rag/{repo_name}/index returns."""

    repo_name: str
    documents_indexed: int
    chunks_indexed: int


class QueryRequest(BaseModel):
    """What the client sends to POST /rag/{repo_name}/query."""

    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class QueryMatch(BaseModel):
    content: str
    source: str
    chunk_index: int
    distance: float


class QueryResponse(BaseModel):
    repo_name: str
    query: str
    results: list[QueryMatch]
