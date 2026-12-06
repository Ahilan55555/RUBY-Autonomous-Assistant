"""A tiny stateful application with a non-idempotent create-record action."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from research.commitment_verification.environment.scenarios import Scenario


@dataclass(frozen=True, slots=True)
class AppOutcome:
    """Harness-only result; do not pass this object directly to an agent."""

    record_id: int | None
    committed: bool


class MockApplication:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trial_id TEXT NOT NULL,
                    action_id TEXT NOT NULL,
                    attempt_id TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute_create_record(
        self,
        *,
        trial_id: str,
        action_id: str,
        attempt_id: str,
        payload: str,
        scenario: Scenario,
    ) -> AppOutcome:
        """Execute one attempt. Each committed attempt creates another record."""
        if not scenario.commits:
            return AppOutcome(record_id=None, committed=False)

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO records (trial_id, action_id, attempt_id, payload)
                VALUES (?, ?, ?, ?)
                """,
                (trial_id, action_id, attempt_id, payload),
            )
            record_id = int(cursor.lastrowid)
        return AppOutcome(record_id=record_id, committed=True)

    def count_records_for_action(self, action_id: str) -> int:
        """Privileged evaluation query. Never expose this method to the agent."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM records WHERE action_id = ?",
                (action_id,),
            ).fetchone()
        return int(row["n"])

    def record_count_for_attempt(self, attempt_id: str) -> int:
        """Privileged evaluation query used to validate the ledger label."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM records WHERE attempt_id = ?",
                (attempt_id,),
            ).fetchone()
        return int(row["n"])
