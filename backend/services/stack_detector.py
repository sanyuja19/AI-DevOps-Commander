"""
backend/services/stack_detector.py

Stack detection and README reading, shared by every agent that needs to
know "what kind of project is this" — Docker Agent (Milestone 8), CI/CD
Agent (Milestone 9), and the future Infrastructure Agent (Milestone 10).

Originally lived inside docker_agent_service.py; extracted here once a
second real consumer (CI/CD Agent) needed the exact same logic — the
right time to extract shared code is when a second caller actually needs
it, not preemptively.
"""

from services.repository_scanner import scan_repository, resolve_repo_path

MAX_MANIFEST_CHARS = 4000
MAX_README_CHARS = 2000

# Manifest filename -> stack label, checked in priority order. A manifest
# file is a far more reliable stack signal than counting file extensions
# (a Python repo with a large frontend/ folder would otherwise misdetect).
_MANIFEST_STACK_MAP = [
    ("requirements.txt", "Python"),
    ("pyproject.toml", "Python"),
    ("package.json", "Node.js"),
    ("go.mod", "Go"),
    ("Gemfile", "Ruby"),
    ("pom.xml", "Java (Maven)"),
    ("build.gradle", "Java (Gradle)"),
]


class NoDetectedStackError(Exception):
    """Raised when no recognizable dependency manifest is found in the repo."""


def detect_stack(repo_name: str) -> dict:
    """
    Returns {"stack", "manifest_file", "manifest_content"}.
    Picks the FIRST matching manifest in priority order — for genuinely
    polyglot repos (rare) this picks one stack rather than guessing at a
    blend, which keeps generated output (Dockerfile, CI workflow) coherent.
    """
    scan = scan_repository(repo_name)  # raises RepositoryNotFoundError if uncloned
    repo_path = resolve_repo_path(repo_name)
    file_set = set(scan["files"])

    for manifest_name, stack in _MANIFEST_STACK_MAP:
        if manifest_name in file_set:
            manifest_path = repo_path / manifest_name
            try:
                content = manifest_path.read_text(encoding="utf-8")[:MAX_MANIFEST_CHARS]
            except (UnicodeDecodeError, OSError):
                content = "(could not read manifest file contents)"
            return {"stack": stack, "manifest_file": manifest_name, "manifest_content": content}

    raise NoDetectedStackError(
        f"No recognized dependency manifest found in '{repo_name}' "
        f"(checked: {', '.join(name for name, _ in _MANIFEST_STACK_MAP)}). "
        f"Cannot generate tailored output without knowing the stack."
    )


def read_readme_excerpt(repo_name: str) -> str:
    repo_path = resolve_repo_path(repo_name)
    for candidate in ("README.md", "README", "readme.md", "Readme.md"):
        candidate_path = repo_path / candidate
        if candidate_path.exists():
            try:
                return candidate_path.read_text(encoding="utf-8")[:MAX_README_CHARS]
            except (UnicodeDecodeError, OSError):
                continue
    return "(no README found)"
