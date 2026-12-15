from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

COOKIE_NAME = "netops_session"
COOKIE_MAX_AGE = 60 * 60 * 24 * 365
_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{40,64}$")


def _database_path() -> Path:
    configured = os.getenv("NETOPS_DB_PATH")
    if configured:
        return Path(configured)
    data_dir = Path(os.getenv("NETOPS_DATA_DIR", "data"))
    return data_dir / "netops_lab.sqlite3"


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    path = _database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_store() -> None:
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS browser_profiles (
                session_hash TEXT PRIMARY KEY,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS profile_state (
                session_hash TEXT NOT NULL,
                namespace TEXT NOT NULL,
                payload TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (session_hash, namespace),
                FOREIGN KEY (session_hash) REFERENCES browser_profiles(session_hash)
                    ON DELETE CASCADE
            );
            """
        )


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def get_or_create_session(token: str | None) -> tuple[str, str, bool]:
    valid = bool(token and _TOKEN_PATTERN.fullmatch(token))
    raw_token = token if valid else secrets.token_urlsafe(32)
    session_hash = _hash_token(raw_token)
    with _connect() as connection:
        connection.execute(
            """INSERT INTO browser_profiles(session_hash) VALUES (?)
               ON CONFLICT(session_hash) DO UPDATE SET last_seen_at=CURRENT_TIMESTAMP""",
            (session_hash,),
        )
    return session_hash, raw_token, not valid


def get_profile_state(session_hash: str, namespace: str) -> dict | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT payload FROM profile_state WHERE session_hash=? AND namespace=?",
            (session_hash, namespace),
        ).fetchone()
    return json.loads(row["payload"]) if row else None


def set_profile_state(session_hash: str, namespace: str, payload: dict) -> None:
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    with _connect() as connection:
        connection.execute(
            """INSERT INTO profile_state(session_hash, namespace, payload, updated_at)
               VALUES (?, ?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(session_hash, namespace) DO UPDATE SET
               payload=excluded.payload, updated_at=CURRENT_TIMESTAMP""",
            (session_hash, namespace, encoded),
        )


def clear_profile_state(session_hash: str) -> None:
    with _connect() as connection:
        connection.execute("DELETE FROM profile_state WHERE session_hash=?", (session_hash,))


initialize_store()
