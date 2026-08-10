"""
backend/services/rag_service.py

Orchestrates the full RAG pipeline: load -> chunk -> embed -> store, and
the query path: embed query -> search -> return matches. Lives in
services/ (not rag/) because it's the business-logic layer that api/
calls — rag/ holds the individual pipeline building blocks.
"""

from rag.document_loader import load_documents
from rag.chunker import chunk_documents
from rag.embedder import embed_texts
from rag.vector_store import add_chunks, query_collection, reset_collection
from rag.generator import generate_answer


class NotIndexedError(Exception):
    """Raised when querying/asking about a repo that hasn't been indexed yet."""


def index_repository(repo_name: str) -> dict:
    """
    Full pipeline for one repo. Resets the collection first so re-indexing
    (e.g. after a repo is updated) doesn't leave stale chunks behind.
    """
    documents = load_documents(repo_name)  # raises RepositoryNotFoundError if uncloned
    reset_collection(repo_name)

    chunks = chunk_documents(documents)
    texts = [c["content"] for c in chunks]
    embeddings = embed_texts(texts)
    add_chunks(repo_name, chunks, embeddings)

    return {
        "repo_name": repo_name,
        "documents_indexed": len(documents),
        "chunks_indexed": len(chunks),
    }


def query_repository(repo_name: str, query: str, top_k: int = 5) -> list[dict]:
    """Embeds the query and returns the top_k most similar chunks."""
    query_embedding = embed_texts([query])[0]
    return query_collection(repo_name, query_embedding, top_k=top_k)


def ask_repository(repo_name: str, question: str, top_k: int = 5) -> dict:
    """
    Full RAG Q&A: retrieve relevant chunks, then ask Gemini to answer
    grounded in that context. Propagates GeminiNotConfiguredError /
    GeminiRequestError from generate_answer() unchanged — the API layer
    decides how to map those to HTTP status codes.
    """
    chunks = query_repository(repo_name, question, top_k=top_k)
    if not chunks:
        raise NotIndexedError(
            f"No indexed data for '{repo_name}'. Call POST /rag/{repo_name}/index first."
        )

    answer = generate_answer(question, chunks)
    sources = sorted({c["source"] for c in chunks})

    return {
        "repo_name": repo_name,
        "question": question,
        "answer": answer,
        "sources": sources,
    }
