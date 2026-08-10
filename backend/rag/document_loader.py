"""
backend/rag/document_loader.py

Reads the actual text content of a repo's supported files, ready for
chunking + embedding. Builds on top of repository_scanner.py (Milestone 3)
for the file list, so the filtering rules (ignored dirs, size cap,
supported extensions) stay defined in exactly one place.

SECURITY: real .env files are explicitly excluded here even though the
scanner includes them (the Readiness Score in Milestone 3.5 needs to know
they exist). We never want secret values embedded into ChromaDB, where
a repo-chat query could surface them back to a user.
"""

import os

from services.repository_scanner import scan_repository, resolve_repo_path

# Filenames that must never be embedded, even if the scanner picked them
# up for readiness-check purposes.
NEVER_INDEX_FILENAMES = {".env"}


def load_documents(repo_name: str) -> list[dict]:
    """
    Returns a list of {"path": relative_path, "content": text} for every
    supported file in the repo, excluding files that shouldn't be embedded.
    Files that fail to decode as UTF-8 text (binaries) are skipped.
    """
    repo_path = resolve_repo_path(repo_name)
    scan = scan_repository(repo_name)

    documents = []
    for rel_path in scan["files"]:
        if os.path.basename(rel_path) in NEVER_INDEX_FILENAMES:
            continue

        full_path = repo_path / rel_path
        try:
            content = full_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue  # binary or unreadable file — skip silently

        if not content.strip():
            continue  # empty file, nothing useful to embed

        documents.append({"path": rel_path, "content": content})

    return documents
