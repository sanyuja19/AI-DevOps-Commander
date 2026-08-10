"""
backend/models/repository.py

Pydantic schemas for the repository-cloning feature. These define the
*shape* of data crossing the HTTP boundary — FastAPI uses them to
auto-validate requests and auto-generate /docs.
"""

from pydantic import BaseModel, Field, field_validator


class CloneRequest(BaseModel):
    """What the client sends to POST /repository/clone."""

    repo_url: str = Field(..., description="Public GitHub repository URL")

    @field_validator("repo_url")
    @classmethod
    def validate_github_url(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith(("https://github.com/", "git@github.com:")):
            raise ValueError(
                "repo_url must be a GitHub URL, e.g. https://github.com/owner/repo"
            )
        return value


class CloneResponse(BaseModel):
    """What the API returns after a clone attempt."""

    repo_name: str
    local_path: str
    already_existed: bool
    message: str


class RepositorySummary(BaseModel):
    """One entry in the list of repos already cloned locally."""

    repo_name: str
    local_path: str


class RepositoryStats(BaseModel):
    """What GET /repository/{repo_name}/scan returns (Milestone 3)."""

    repo_name: str
    total_files: int = Field(..., description="Every file found, including ignored ones")
    supported_files: int = Field(..., description="Files kept after filtering noise")
    total_size_bytes: int
    language_breakdown: dict[str, int] = Field(
        ..., description="Extension -> count, e.g. {'.py': 12, '.md': 3}"
    )
    files: list[str] = Field(..., description="Relative paths of all supported files")
