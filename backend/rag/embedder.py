"""
backend/rag/embedder.py

Wraps a local Sentence Transformers model for generating embeddings.

Why lazy-load: loading the model reads ~80MB from disk into memory and
takes a couple seconds. If we did this at import time, every single
FastAPI request (even /health) would pay that cost on startup, and tests
that don't need embeddings would too. Instead we load it once, on first
actual use, and cache it in a module-level variable.
"""

from sentence_transformers import SentenceTransformer

# Small, fast, well-regarded general-purpose embedding model. 384-dim
# vectors — a good balance of quality vs. speed/size for a portfolio project.
MODEL_NAME = "all-MiniLM-L6-v2"

class EmbeddingError(Exception):
    """Raised when the embedding model can't be loaded or fails to encode.
    Covers network failures (model not cached yet), disk issues, etc. —
    anything that would otherwise crash as a raw, unhandled traceback."""


_model: SentenceTransformer | None = None


def _get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        try:
            _model = SentenceTransformer(MODEL_NAME)
        except Exception as exc:
            raise EmbeddingError(
                f"Failed to load embedding model '{MODEL_NAME}'. If this is the "
                f"first run, it needs internet access to download from Hugging "
                f"Face — check your connection. (error: {exc})"
            ) from exc
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embeds a batch of strings. Batching is faster than one-at-a-time
    calls because the model processes them together on the same forward pass."""
    if not texts:
        return []
    model = _get_model()
    try:
        embeddings = model.encode(texts, show_progress_bar=False)
    except Exception as exc:
        raise EmbeddingError(f"Embedding generation failed: {exc}") from exc
    return embeddings.tolist()
