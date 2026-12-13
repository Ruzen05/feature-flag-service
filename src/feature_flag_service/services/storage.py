"""SQLite storage backend for feature flag rules."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from feature_flag_service.models import FlagDefinition, FlagRuleCreate


class FlagStore:
    """Thread-safe SQLite repository for feature flags."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS flags (
                    key TEXT PRIMARY KEY,
                    description TEXT NOT NULL,
                    enabled INTEGER NOT NULL,
                    rollout_percent INTEGER NOT NULL,
                    allowed_users_json TEXT NOT NULL,
                    attribute_filters_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _row_to_flag(row: sqlite3.Row) -> FlagDefinition:
        return FlagDefinition(
            key=str(row["key"]),
            description=str(row["description"]),
            enabled=bool(row["enabled"]),
            rollout_percent=int(row["rollout_percent"]),
            allowed_users=list(json.loads(str(row["allowed_users_json"]))),
            attribute_filters=dict(json.loads(str(row["attribute_filters_json"]))),
            updated_at=str(row["updated_at"]),
        )

    def upsert_flag(self, payload: FlagRuleCreate) -> FlagDefinition:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO flags (
                    key, description, enabled, rollout_percent,
                    allowed_users_json, attribute_filters_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    description = excluded.description,
                    enabled = excluded.enabled,
                    rollout_percent = excluded.rollout_percent,
                    allowed_users_json = excluded.allowed_users_json,
                    attribute_filters_json = excluded.attribute_filters_json,
                    updated_at = excluded.updated_at
                """,
                (
                    payload.key,
                    payload.description,
                    1 if payload.enabled else 0,
                    payload.rollout_percent,
                    json.dumps(payload.allowed_users),
                    json.dumps(payload.attribute_filters),
                    now,
                ),
            )
        flag = self.get_flag(payload.key)
        assert flag is not None
        return flag

    def get_flag(self, key: str) -> FlagDefinition | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM flags WHERE key = ?", (key,)).fetchone()
        return self._row_to_flag(row) if row else None

    def list_flags(self) -> list[FlagDefinition]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM flags ORDER BY key ASC").fetchall()
        return [self._row_to_flag(r) for r in rows]
