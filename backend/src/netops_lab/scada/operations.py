"""Operational records for the isolated SCADA training environment.

The store is local SQLite only. It does not publish telemetry, connect to field
equipment, or create user accounts. A default in-memory database keeps tests and
new instances isolated; callers may provide a local path for persistence.
"""
from __future__ import annotations

import json
import math
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, ClassVar, Self

from .grid.protection import ProtectionEngine


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


class SCADAStore:
    """Thread-safe SQLite store shared by historian, alarms, and command audit."""

    def __init__(self, database: str | Path = ":memory:") -> None:
        database_name = str(database)
        if database_name != ":memory:":
            Path(database_name).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(database_name, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        with self._lock:
            self._connection.executescript(
                """
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS historian_samples (
                    sample_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at TEXT NOT NULL,
                    target_type TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    measurement TEXT NOT NULL,
                    value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    quality TEXT NOT NULL CHECK (quality IN ('GOOD', 'UNCERTAIN', 'BAD'))
                );
                CREATE INDEX IF NOT EXISTS idx_historian_lookup
                    ON historian_samples(target_id, measurement, sample_id);

                CREATE TABLE IF NOT EXISTS alarms (
                    alarm_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alarm_key TEXT NOT NULL UNIQUE,
                    relay TEXT NOT NULL,
                    condition TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    severity TEXT NOT NULL CHECK (severity IN ('warning', 'critical')),
                    state TEXT NOT NULL CHECK (state IN ('active', 'cleared')),
                    measured REAL NOT NULL,
                    threshold REAL NOT NULL,
                    unit TEXT NOT NULL,
                    first_raised TEXT NOT NULL,
                    last_seen TEXT NOT NULL,
                    acknowledged_by TEXT,
                    acknowledged_at TEXT,
                    cleared_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_alarms_state ON alarms(state, last_seen);

                CREATE TABLE IF NOT EXISTS alarm_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alarm_id INTEGER NOT NULL REFERENCES alarms(alarm_id),
                    event_type TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    details_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_alarm_events_alarm
                    ON alarm_events(alarm_id, event_id);

                CREATE TABLE IF NOT EXISTS command_audit (
                    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    occurred_at TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    command TEXT NOT NULL,
                    target_id TEXT,
                    parameters_json TEXT NOT NULL,
                    outcome TEXT NOT NULL CHECK (outcome IN ('accepted', 'rejected', 'failed')),
                    reason TEXT NOT NULL,
                    result_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_command_audit_time
                    ON command_audit(audit_id);
                """
            )
            self._connection.commit()

    @property
    def connection(self) -> sqlite3.Connection:
        """Internal connection exposed for the sibling services in this module."""
        return self._connection

    @property
    def lock(self) -> threading.RLock:
        return self._lock

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


class Historian:
    """Append-only time-series recorder for values produced by the grid solver."""

    _FIELDS: tuple[tuple[str, str, str, str], ...] = (
        ("buses", "voltage_pu", "p.u.", "bus"),
        ("buses", "angle_degree", "deg", "bus"),
        ("buses", "frequency_hz", "Hz", "bus"),
        ("lines", "current_ka", "kA", "line"),
        ("lines", "loading_percent", "%", "line"),
        ("lines", "p_from_mw", "MW", "line"),
        ("lines", "q_from_mvar", "Mvar", "line"),
        ("transformers", "current_hv_ka", "kA", "transformer"),
        ("transformers", "loading_percent", "%", "transformer"),
        ("transformers", "p_hv_mw", "MW", "transformer"),
        ("generators", "p_mw", "MW", "generator"),
        ("generators", "q_mvar", "Mvar", "generator"),
        ("loads", "p_mw", "MW", "load"),
        ("loads", "q_mvar", "Mvar", "load"),
    )

    def __init__(self, store: SCADAStore) -> None:
        self.store = store

    def record_snapshot(
        self,
        snapshot: dict[str, Any],
        *,
        quality_by_target: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Record measurements, retaining last-known values when a source is offline.

        GOOD and UNCERTAIN samples use the current solved value. BAD samples reuse
        the last recorded value for that tag and are omitted until a first value
        has been observed; this prevents disconnected RTUs from inventing updates.
        """
        if not snapshot.get("solver", {}).get("converged", False):
            raise ValueError("Historian accepts only converged grid snapshots.")

        quality_by_target = quality_by_target or {}
        timestamp = _utc_now()
        samples: list[tuple[str, str, str, float, str, str, str]] = []
        with self.store.lock:
            for collection, field, unit, target_type in self._FIELDS:
                for item in snapshot.get(collection, []):
                    if field not in item or item.get("id") is None:
                        continue
                    target_id = str(item["id"])
                    quality = quality_by_target.get(target_id, "GOOD")
                    if quality not in {"GOOD", "UNCERTAIN", "BAD"}:
                        quality = "BAD"
                    value = float(item[field])
                    if not math.isfinite(value):
                        raise ValueError(f"Non-finite measurement: {target_id} / {field}")
                    if quality == "BAD":
                        previous = self.store.connection.execute(
                            """SELECT value FROM historian_samples
                               WHERE target_id=? AND measurement=?
                               ORDER BY sample_id DESC LIMIT 1""",
                            (target_id, field),
                        ).fetchone()
                        if previous is None:
                            continue
                        value = float(previous["value"])
                    samples.append(
                        (timestamp, target_type, target_id, field, value, unit, quality)
                    )

            self.store.connection.executemany(
                """
                INSERT INTO historian_samples
                    (recorded_at, target_type, target_id, measurement, value, unit, quality)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                samples,
            )
            self.store.connection.commit()
        return {"recorded_at": timestamp, "sample_count": len(samples)}

    def get_series(
        self,
        target_id: str,
        measurement: str,
        *,
        limit: int = 500,
        since: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return a chronological series for one equipment measurement."""
        if not 1 <= limit <= 5000:
            raise ValueError("Historian limit must be between 1 and 5000.")
        query = (
            "SELECT sample_id, recorded_at, target_type, target_id, measurement, "
            "value, unit, quality FROM historian_samples "
            "WHERE target_id = ? AND measurement = ?"
        )
        params: list[Any] = [target_id, measurement]
        if since is not None:
            query += " AND recorded_at >= ?"
            params.append(since)
        query += " ORDER BY sample_id DESC LIMIT ?"
        params.append(limit)
        with self.store.lock:
            rows = self.store.connection.execute(query, params).fetchall()
        return [dict(row) for row in reversed(rows)]

    def latest(self, target_id: str, measurement: str) -> dict[str, Any] | None:
        """Return the newest sample for one measurement, if it exists."""
        with self.store.lock:
            row = self.store.connection.execute(
                """
                SELECT sample_id, recorded_at, target_type, target_id, measurement,
                       value, unit, quality
                FROM historian_samples
                WHERE target_id = ? AND measurement = ?
                ORDER BY sample_id DESC LIMIT 1
                """,
                (target_id, measurement),
            ).fetchone()
        return dict(row) if row is not None else None


class AlarmManager:
    """Maintain alarm raise, acknowledgement, reactivation, and clear states."""

    def __init__(
        self,
        store: SCADAStore,
        engine: ProtectionEngine | None = None,
    ) -> None:
        self.store = store
        self.engine = engine or ProtectionEngine()

    @staticmethod
    def _key(event: dict[str, Any]) -> str:
        return ":".join(
            str(event.get(field, "")) for field in ("relay", "condition", "target_id")
        )

    def evaluate(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        """Reconcile current protection conditions against persisted alarm states."""
        conditions = self.engine.evaluate(snapshot)
        timestamp = _utc_now()
        active_keys = {self._key(event) for event in conditions}
        raised: list[dict[str, Any]] = []
        cleared: list[dict[str, Any]] = []

        with self.store.lock:
            connection = self.store.connection
            connection.execute("BEGIN")
            try:
                for event in conditions:
                    key = self._key(event)
                    severity = "critical" if event.get("action") == "trip" else "warning"
                    existing = connection.execute(
                        "SELECT * FROM alarms WHERE alarm_key = ?", (key,)
                    ).fetchone()
                    details = {
                        "relay": event["relay"],
                        "condition": event["condition"],
                        "target_id": event["target_id"],
                        "measured": event["measured"],
                        "threshold": event["threshold"],
                        "unit": event["unit"],
                    }
                    if existing is None:
                        cursor = connection.execute(
                            """
                            INSERT INTO alarms (
                                alarm_key, relay, condition, target_id, severity, state,
                                measured, threshold, unit, first_raised, last_seen
                            ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?)
                            """,
                            (
                                key, event["relay"], event["condition"], event["target_id"],
                                severity, event["measured"], event["threshold"],
                                event["unit"], timestamp, timestamp,
                            ),
                        )
                        alarm_id = int(cursor.lastrowid)
                        connection.execute(
                            """
                            INSERT INTO alarm_events (alarm_id, event_type, occurred_at, details_json)
                            VALUES (?, 'raised', ?, ?)
                            """,
                            (alarm_id, timestamp, _json(details)),
                        )
                        raised.append({"alarm_id": alarm_id, **details, "severity": severity})
                    elif existing["state"] == "cleared":
                        alarm_id = int(existing["alarm_id"])
                        connection.execute(
                            """
                            UPDATE alarms SET severity = ?, state = 'active', measured = ?,
                                threshold = ?, unit = ?, last_seen = ?, acknowledged_by = NULL,
                                acknowledged_at = NULL, cleared_at = NULL
                            WHERE alarm_id = ?
                            """,
                            (severity, event["measured"], event["threshold"], event["unit"], timestamp, alarm_id),
                        )
                        connection.execute(
                            """
                            INSERT INTO alarm_events (alarm_id, event_type, occurred_at, details_json)
                            VALUES (?, 're-raised', ?, ?)
                            """,
                            (alarm_id, timestamp, _json(details)),
                        )
                        raised.append({"alarm_id": alarm_id, **details, "severity": severity})
                    else:
                        connection.execute(
                            """
                            UPDATE alarms SET measured = ?, threshold = ?, last_seen = ?, severity = ?
                            WHERE alarm_id = ?
                            """,
                            (event["measured"], event["threshold"], timestamp, severity, existing["alarm_id"]),
                        )

                active_rows = connection.execute(
                    "SELECT alarm_id, alarm_key, relay, condition, target_id FROM alarms WHERE state = 'active'"
                ).fetchall()
                for row in active_rows:
                    if row["alarm_key"] in active_keys:
                        continue
                    connection.execute(
                        "UPDATE alarms SET state = 'cleared', cleared_at = ? WHERE alarm_id = ?",
                        (timestamp, row["alarm_id"]),
                    )
                    details = {
                        "relay": row["relay"],
                        "condition": row["condition"],
                        "target_id": row["target_id"],
                    }
                    connection.execute(
                        """
                        INSERT INTO alarm_events (alarm_id, event_type, occurred_at, details_json)
                        VALUES (?, 'cleared', ?, ?)
                        """,
                        (row["alarm_id"], timestamp, _json(details)),
                    )
                    cleared.append({"alarm_id": int(row["alarm_id"]), **details})
                connection.commit()
            except Exception:
                connection.rollback()
                raise

        return {
            "evaluated_at": timestamp,
            "raised": raised,
            "cleared": cleared,
            "active": self.list_alarms(state="active"),
        }

    def acknowledge(self, alarm_id: int, actor: str = "local-operator") -> dict[str, Any]:
        """Acknowledge one active alarm; no account system is involved."""
        if not actor.strip():
            raise ValueError("Acknowledgement actor cannot be empty.")
        timestamp = _utc_now()
        with self.store.lock:
            connection = self.store.connection
            row = connection.execute(
                "SELECT * FROM alarms WHERE alarm_id = ?", (alarm_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"Unknown alarm: {alarm_id}")
            if row["state"] != "active":
                raise ValueError("Only active alarms can be acknowledged.")
            if row["acknowledged_at"] is None:
                connection.execute(
                    "UPDATE alarms SET acknowledged_by = ?, acknowledged_at = ? WHERE alarm_id = ?",
                    (actor, timestamp, alarm_id),
                )
                connection.execute(
                    """
                    INSERT INTO alarm_events (alarm_id, event_type, occurred_at, details_json)
                    VALUES (?, 'acknowledged', ?, ?)
                    """,
                    (alarm_id, timestamp, _json({"actor": actor})),
                )
                connection.commit()
            result = connection.execute(
                "SELECT * FROM alarms WHERE alarm_id = ?", (alarm_id,)
            ).fetchone()
        return dict(result)

    def list_alarms(
        self, *, state: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        if state not in (None, "active", "cleared"):
            raise ValueError("Alarm state must be active, cleared, or None.")
        if not 1 <= limit <= 1000:
            raise ValueError("Alarm limit must be between 1 and 1000.")
        query = "SELECT * FROM alarms"
        params: list[Any] = []
        if state is not None:
            query += " WHERE state = ?"
            params.append(state)
        query += " ORDER BY last_seen DESC, alarm_id DESC LIMIT ?"
        params.append(limit)
        with self.store.lock:
            rows = self.store.connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def events(self, alarm_id: int) -> list[dict[str, Any]]:
        with self.store.lock:
            rows = self.store.connection.execute(
                """
                SELECT event_id, alarm_id, event_type, occurred_at, details_json
                FROM alarm_events WHERE alarm_id = ? ORDER BY event_id
                """,
                (alarm_id,),
            ).fetchall()
        return [
            {**dict(row), "details": json.loads(row["details_json"])}
            for row in rows
        ]


class CommandAudit:
    """Append-only audit trail for operator commands and their outcomes."""

    VALID_OUTCOMES: ClassVar[frozenset[str]] = frozenset({"accepted", "rejected", "failed"})

    def __init__(self, store: SCADAStore) -> None:
        self.store = store

    def record(
        self,
        command: str,
        *,
        target_id: str | None = None,
        parameters: dict[str, Any] | None = None,
        outcome: str,
        reason: str = "",
        result: dict[str, Any] | None = None,
        actor: str = "local-operator",
    ) -> dict[str, Any]:
        """Record a command attempt, including rejected and failed attempts."""
        if not command.strip():
            raise ValueError("Command name cannot be empty.")
        if not actor.strip():
            raise ValueError("Audit actor cannot be empty.")
        if outcome not in self.VALID_OUTCOMES:
            raise ValueError(f"Outcome must be one of {sorted(self.VALID_OUTCOMES)}.")
        timestamp = _utc_now()
        with self.store.lock:
            cursor = self.store.connection.execute(
                """
                INSERT INTO command_audit (
                    occurred_at, actor, command, target_id, parameters_json,
                    outcome, reason, result_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    timestamp, actor, command, target_id, _json(parameters or {}),
                    outcome, reason, _json(result or {}),
                ),
            )
            self.store.connection.commit()
            audit_id = int(cursor.lastrowid)
        return {
            "audit_id": audit_id,
            "occurred_at": timestamp,
            "actor": actor,
            "command": command,
            "target_id": target_id,
            "parameters": parameters or {},
            "outcome": outcome,
            "reason": reason,
            "result": result or {},
        }

    def list_entries(self, *, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000:
            raise ValueError("Audit limit must be between 1 and 1000.")
        with self.store.lock:
            rows = self.store.connection.execute(
                "SELECT * FROM command_audit ORDER BY audit_id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "audit_id": row["audit_id"],
                "occurred_at": row["occurred_at"],
                "actor": row["actor"],
                "command": row["command"],
                "target_id": row["target_id"],
                "parameters": json.loads(row["parameters_json"]),
                "outcome": row["outcome"],
                "reason": row["reason"],
                "result": json.loads(row["result_json"]),
            }
            for row in rows
        ]
