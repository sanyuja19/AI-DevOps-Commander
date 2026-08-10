"""
backend/services/conversation_service.py

Milestone 13: Conversation History. Persists sessions and messages using
Python's built-in sqlite3 — deliberately not a new dependency. At this
project's scale (single embedded database, no concurrent-writer
contention), SQLite is the right-sized choice; reaching for Postgres
here would be solving a scaling problem this project doesn't have.

Schema:
  sessions(id, repo_name, created_at)
  messages(id, session_id, role, content, intent, sub_intent, sources, created_at)
    - sources stored as a JSON-encoded string (SQLite has no array type)
"""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from config.settings import settings


class SessionNotFoundError(Exception):
    """Raised when a session_id doesn't exist."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _connection():
    """
    Opens a connection, ensures the schema exists (cheap no-op if already
    created — CREATE TABLE IF NOT EXISTS), and closes it when done. A
    connection-per-call approach rather than a long-lived global
    connection: simpler, and avoids any cross-request connection-sharing
    issues in a multi-worker deployment.
    """
    conn = sqlite3.connect(str(settings.CONVERSATIONS_DB))
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                repo_name TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                intent TEXT,
                sub_intent TEXT,
                sources TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)
        conn.commit()
        yield conn
    finally:
        conn.close()


def create_session(repo_name: str | None = None) -> dict:
    session_id = str(uuid.uuid4())
    created_at = _now()
    with _connection() as conn:
        conn.execute(
            "INSERT INTO sessions (id, repo_name, created_at) VALUES (?, ?, ?)",
            (session_id, repo_name, created_at),
        )
        conn.commit()
    return {"session_id": session_id, "repo_name": repo_name, "created_at": created_at}


def _session_exists(conn: sqlite3.Connection, session_id: str) -> bool:
    row = conn.execute("SELECT 1 FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return row is not None


def list_sessions(repo_name: str | None = None) -> list[dict]:
    with _connection() as conn:
        if repo_name:
            rows = conn.execute(
                "SELECT * FROM sessions WHERE repo_name = ? ORDER BY created_at DESC", (repo_name,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM sessions ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]


def add_message(
    session_id: str, role: str, content: str,
    intent: str | None = None, sub_intent: str | None = None, sources: list[str] | None = None,
) -> None:
    with _connection() as conn:
        if not _session_exists(conn, session_id):
            raise SessionNotFoundError(f"Session '{session_id}' does not exist.")
        conn.execute(
            "INSERT INTO messages (session_id, role, content, intent, sub_intent, sources, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session_id, role, content, intent, sub_intent, json.dumps(sources or []), _now()),
        )
        conn.commit()


def get_messages(session_id: str) -> list[dict]:
    with _connection() as conn:
        if not _session_exists(conn, session_id):
            raise SessionNotFoundError(f"Session '{session_id}' does not exist.")
        rows = conn.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,)
        ).fetchall()
        messages = []
        for row in rows:
            d = dict(row)
            d["sources"] = json.loads(d["sources"]) if d["sources"] else []
            messages.append(d)
        return messages


def delete_session(session_id: str) -> None:
    with _connection() as conn:
        if not _session_exists(conn, session_id):
            raise SessionNotFoundError(f"Session '{session_id}' does not exist.")
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        conn.commit()


def format_history_for_prompt(session_id: str, max_messages: int = 10) -> str:
    """
    Turns the most recent messages into a plain-text block suitable for
    injecting into a prompt as conversational context. Returns "" (not
    an error) for an unknown/empty session — callers use this to decide
    whether to use a history-aware prompt at all (empty = skip it).
    """
    try:
        messages = get_messages(session_id)
    except SessionNotFoundError:
        return ""
    if not messages:
        return ""

    recent = messages[-max_messages:]
    lines = [f"{m['role'].upper()}: {m['content']}" for m in recent]
    return "\n\n".join(lines)
