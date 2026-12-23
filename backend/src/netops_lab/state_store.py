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
    configured_dir = os.getenv("NETOPS_DATA_DIR")
    if configured_dir:
        return Path(configured_dir) / "netops_lab.sqlite3"
    # Vercel Functions have a read-only deployment filesystem. /tmp is writable,
    # but instance-local and ephemeral; use it only as a runtime fallback.
    if os.getenv("VERCEL") == "1":
        return Path("/tmp") / "netops_lab.sqlite3"
    return Path("data") / "netops_lab.sqlite3"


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


_BACKUP_FORMAT = "netops-lab-profile"
_BACKUP_VERSION = 1
_MAX_BACKUP_BYTES = 5 * 1024 * 1024
_NAMESPACE_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def export_profile_data(session_hash: str) -> dict:
    """Export only application state for one browser profile; never export its cookie/token."""
    with _connect() as connection:
        rows = connection.execute(
            "SELECT namespace, payload FROM profile_state WHERE session_hash=? ORDER BY namespace",
            (session_hash,),
        ).fetchall()
    state = {row["namespace"]: json.loads(row["payload"]) for row in rows}
    return {
        "format": _BACKUP_FORMAT,
        "version": _BACKUP_VERSION,
        "state": state,
    }


def import_profile_data(session_hash: str, backup: dict) -> int:
    """Validate a versioned backup, then atomically replace this profile's saved namespaces."""
    if not isinstance(backup, dict) or set(backup) != {"format", "version", "state"}:
        raise ValueError("Invalid backup structure.")
    if backup["format"] != _BACKUP_FORMAT or backup["version"] != _BACKUP_VERSION:
        raise ValueError("Unsupported backup format or version.")
    state = backup["state"]
    if not isinstance(state, dict) or len(state) > 32:
        raise ValueError("Backup state must be an object with at most 32 namespaces.")
    try:
        encoded = json.dumps(backup, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Backup contains unsupported data.") from exc
    if len(encoded.encode("utf-8")) > _MAX_BACKUP_BYTES:
        raise ValueError("Backup exceeds the 5 MiB size limit.")
    for namespace, payload in state.items():
        if not isinstance(namespace, str) or not _NAMESPACE_PATTERN.fullmatch(namespace):
            raise ValueError("Backup contains an invalid namespace.")
        if not isinstance(payload, dict):
            raise TypeError("Each saved namespace must contain an object.")
    with _connect() as connection:
        exists = connection.execute(
            "SELECT 1 FROM browser_profiles WHERE session_hash=?", (session_hash,)
        ).fetchone()
        if not exists:
            raise ValueError("The current browser profile does not exist.")
        connection.execute("DELETE FROM profile_state WHERE session_hash=?", (session_hash,))
        connection.executemany(
            """INSERT INTO profile_state(session_hash, namespace, payload)
               VALUES (?, ?, ?)""",
            [
                (
                    session_hash,
                    namespace,
                    json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
                )
                for namespace, payload in state.items()
            ],
        )
    return len(state)


def clear_profile_state(session_hash: str) -> None:
    with _connect() as connection:
        connection.execute("DELETE FROM profile_state WHERE session_hash=?", (session_hash,))


initialize_store()
