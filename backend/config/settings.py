"""
backend/config/settings.py

Single source of truth for configuration. No other file in this project
should call os.environ / os.getenv directly — everything imports the
`settings` object defined at the bottom of this file.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Reads variables from ../.env (relative to backend/), case-insensitive,
    # and ignores any .env keys that aren't declared as fields below.
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---- App metadata ----
    APP_NAME: str = "AI DevOps Commander"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # ---- Data directories (relative paths from .env) ----
    REPOSITORIES_DIR: str = "data/repositories"
    CHROMA_DB_DIR: str = "data/chroma_db"
    CONVERSATIONS_DB_PATH: str = "data/conversations.db"

    # ---- Gemini (Milestone 5) ----
    # None by default so the app still starts without a key — the error
    # only surfaces when an endpoint that actually needs Gemini is called.
    GEMINI_API_KEY: str | None = None
    # gemini-2.5-flash: proven, cost-effective, GA as of mid-2026.
    # Override in .env to use a newer model (e.g. gemini-3.6-flash)
    # without touching code.
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # ---- GitHub write access (Milestone 8 — auto-PR) ----
    # None by default: cloning/reading public repos never needed this.
    # Only required for push_branch()/open_pull_request() in
    # services/github_service.py. Needs 'repo' scope, and the token's
    # account needs write access to whatever repo you're targeting.
    GITHUB_TOKEN: str | None = None

    # Project root: config.py -> config/ -> backend/ -> project root
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent

    @property
    def REPO_DIR(self) -> Path:
        return self.BASE_DIR / self.REPOSITORIES_DIR

    @property
    def CHROMA_DIR(self) -> Path:
        return self.BASE_DIR / self.CHROMA_DB_DIR

    @property
    def CONVERSATIONS_DB(self) -> Path:
        return self.BASE_DIR / self.CONVERSATIONS_DB_PATH

    def ensure_directories(self) -> None:
        """Creates data directories if they don't exist yet. Safe to call
        repeatedly — exist_ok=True means no error if already present."""
        self.REPO_DIR.mkdir(parents=True, exist_ok=True)
        self.CHROMA_DIR.mkdir(parents=True, exist_ok=True)


# Singleton: constructed once, imported everywhere else.
settings = Settings()
settings.ensure_directories()
