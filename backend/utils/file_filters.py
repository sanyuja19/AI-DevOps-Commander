"""
backend/utils/file_filters.py

Shared rules for what counts as a "relevant" file when scanning a repo.
Lives in utils/ because it's stateless, has no dependencies on config or
services, and multiple future modules will need it (RAG chunking in
Milestone 4 will reuse SUPPORTED_EXTENSIONS, for example).
"""

# Directories that are never useful for code understanding — version
# control internals, dependency caches, build output, virtual envs.
IGNORED_DIRS = {
    ".git", "node_modules", "__pycache__", "venv", ".venv", "env",
    "dist", "build", ".next", ".nuxt", "target", "vendor",
    ".idea", ".vscode", ".pytest_cache", ".mypy_cache", "coverage",
    "egg-info",
}

# File extensions we consider "code/config" — worth reading and, later,
# embedding. Deliberately a set (O(1) lookup) not a list.
SUPPORTED_EXTENSIONS = {
    # Code
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php",
    ".cs", ".cpp", ".c", ".h", ".hpp", ".rs", ".swift", ".kt", ".scala",
    # Web
    ".html", ".css", ".scss",
    # Config / infra
    ".json", ".yaml", ".yml", ".toml", ".ini", ".env",
    ".sql", ".sh", ".dockerfile",
    # Docs
    ".md", ".rst", ".txt",
}

# Filenames with no extension that are still important (matched by exact
# name, not extension, since e.g. "Dockerfile" has no dot-extension).
# NOTE: LICENSE and .env.example were missing here until Milestone 15 —
# both are checked for by the DevOps Readiness Score (Milestone 3.5), but
# since the scanner filtered them out before the readiness checks ever
# saw them, those two checks could never pass, for any repo, since the
# feature was built. Caught by a pytest fixture that definitively had
# both files and still scored a failing "not present" — see
# tests/test_readiness_scorer.py.
SUPPORTED_FILENAMES = {
    "Dockerfile", "Makefile", "docker-compose.yml", "docker-compose.yaml",
    "requirements.txt", "package.json", ".gitignore",
    "LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE",
    ".env.example", "env.example", ".env.sample",
}

# Hard cap on individual file size we'll read (bytes). Prevents a stray
# huge log/data file from blowing up the scan or a future embedding step.
MAX_FILE_SIZE_BYTES = 1_000_000  # 1 MB


def is_ignored_dir(dirname: str) -> bool:
    # .github is deliberately NOT auto-ignored by the leading-dot rule below —
    # Milestone 3.5 (Readiness Score) needs to detect CI workflows that live
    # in .github/workflows/.
    if dirname == ".github":
        return False
    return dirname in IGNORED_DIRS or dirname.startswith(".")


def is_supported_file(filename: str, size_bytes: int) -> bool:
    if size_bytes > MAX_FILE_SIZE_BYTES:
        return False
    if filename in SUPPORTED_FILENAMES:
        return True
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in SUPPORTED_EXTENSIONS
