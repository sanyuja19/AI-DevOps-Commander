"""
backend/services/repository_scanner.py

Walks a previously-cloned repository on disk and produces:
- a filtered list of relevant files (noise removed)
- basic statistics (counts, size, language breakdown)

This output feeds directly into Milestone 4 (RAG document loading) and
Milestone 3.5 (Readiness Score), so it's kept deliberately structured
rather than returning raw strings.
"""

import os
from pathlib import Path

from config.settings import settings
from utils.file_filters import is_ignored_dir, is_supported_file


class RepositoryNotFoundError(Exception):
    """Raised when the requested repo hasn't been cloned yet."""


def resolve_repo_path(repo_name: str) -> Path:
    """Public: other modules (e.g. rag/document_loader.py) reuse this
    instead of re-implementing 'does this repo exist locally' checks."""
    repo_path = settings.REPO_DIR / repo_name
    if not repo_path.exists() or not repo_path.is_dir():
        raise RepositoryNotFoundError(
            f"Repository '{repo_name}' not found locally. "
            f"Clone it first via POST /repository/clone."
        )
    return repo_path


def scan_repository(repo_name: str) -> dict:
    """
    Walks the repo directory, filters out noise, and returns a dict
    matching the RepositoryStats schema in models/repository.py.
    """
    repo_path = resolve_repo_path(repo_name)

    supported_files: list[str] = []
    language_breakdown: dict[str, int] = {}
    total_files = 0
    total_size_bytes = 0

    for current_dir, subdirs, filenames in os.walk(repo_path):
        # Mutating `subdirs` in place is how os.walk lets you prune —
        # it won't descend into any directory removed from this list.
        subdirs[:] = [d for d in subdirs if not is_ignored_dir(d)]

        for filename in filenames:
            file_path = Path(current_dir) / filename
            try:
                size_bytes = file_path.stat().st_size
            except OSError:
                continue  # broken symlink or permission issue — skip it

            total_files += 1
            total_size_bytes += size_bytes

            if is_supported_file(filename, size_bytes):
                rel_path = str(file_path.relative_to(repo_path))
                supported_files.append(rel_path)

                ext = (
                    filename if "." not in filename
                    else "." + filename.rsplit(".", 1)[-1].lower()
                )
                language_breakdown[ext] = language_breakdown.get(ext, 0) + 1

    return {
        "repo_name": repo_name,
        "total_files": total_files,
        "supported_files": len(supported_files),
        "total_size_bytes": total_size_bytes,
        "language_breakdown": language_breakdown,
        "files": sorted(supported_files),
    }
