"""
backend/rag/vector_store.py

ChromaDB persistence layer. One collection per repository, so indexing
repo A never mixes results with repo B when querying.

Why a persistent client (not in-memory): the whole point of Milestone 4
is that indexing survives a server restart — you shouldn't have to
re-embed a repo every time you restart the backend.
"""

import re

import chromadb

from config.settings import settings

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(settings.CHROMA_DIR),
            settings=chromadb.config.Settings(anonymized_telemetry=False),
        )
    return _client


def _collection_name(repo_name: str) -> str:
    # Chroma collection names are restricted (alphanumeric, -, _, 3-63 chars).
    # Sanitize so any valid repo folder name maps to a valid collection name.
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", repo_name)
    return f"repo_{safe}"[:63]


def get_or_create_collection(repo_name: str):
    client = _get_client()
    return client.get_or_create_collection(name=_collection_name(repo_name))


def reset_collection(repo_name: str) -> None:
    """Deletes and recreates a repo's collection — used before re-indexing
    so stale chunks from a previous version of the repo don't linger."""
    client = _get_client()
    name = _collection_name(repo_name)
    try:
        client.delete_collection(name=name)
    except Exception:
        pass  # collection didn't exist yet — nothing to delete


def add_chunks(repo_name: str, chunks: list[dict], embeddings: list[list[float]]) -> None:
    """
    Stores chunks with their embeddings. IDs are deterministic
    ("source::chunk_index") so re-indexing the same file overwrites the
    old chunk instead of duplicating it.
    """
    if not chunks:
        return
    collection = get_or_create_collection(repo_name)
    ids = [f"{c['source']}::{c['chunk_index']}" for c in chunks]
    documents = [c["content"] for c in chunks]
    metadatas = [{"source": c["source"], "chunk_index": c["chunk_index"]} for c in chunks]

    collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)


def query_collection(repo_name: str, query_embedding: list[float], top_k: int = 5) -> list[dict]:
    collection = get_or_create_collection(repo_name)
    if collection.count() == 0:
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
    )

    matches = []
    for doc, metadata, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        matches.append({
            "content": doc,
            "source": metadata["source"],
            "chunk_index": metadata["chunk_index"],
            "distance": distance,
        })
    return matches
