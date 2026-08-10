"""
backend/rag/chunker.py

Splits loaded documents into overlapping chunks. Overlap matters: if a
function definition falls right at a chunk boundary, overlap means the
next chunk still contains enough context to be useful on its own.
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter

# Characters, not tokens — a simpler mental model for now. 1000 chars is
# roughly 200-250 tokens, small enough to keep retrieval precise, large
# enough to hold a full function/config block. 150-char overlap (~15%)
# keeps continuity between chunks without excessive duplication.
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    # Tries to split on paragraph, then line, then word boundaries before
    # falling back to a hard character cut — keeps chunks more coherent.
    separators=["\n\n", "\n", " ", ""],
)


def chunk_documents(documents: list[dict]) -> list[dict]:
    """
    Input: [{"path": ..., "content": ...}, ...]
    Output: [{"content": chunk_text, "source": path, "chunk_index": i}, ...]
    One document can produce many chunks; a short document may produce one.
    """
    chunks = []
    for doc in documents:
        pieces = _splitter.split_text(doc["content"])
        for i, piece in enumerate(pieces):
            chunks.append({
                "content": piece,
                "source": doc["path"],
                "chunk_index": i,
            })
    return chunks
