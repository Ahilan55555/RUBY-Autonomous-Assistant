"""Privileged, experiment-only ledger of authoritative action outcomes.

This database is an evaluation label source. Do not expose it to Ruby, the
agent-visible event logger, or the commitment estimator during a trial.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


class GroundTruthLedger:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS action_outcomes (
                    trial_id TEXT NOT NULL,
                    action_id TEXT NOT NULL,
                    attempt_id TEXT NOT NULL,
                    scenario_name TEXT NOT NULL,
                    committed INTEGER NOT NULL CHECK (committed IN (0, 1)),
                    record_id INTEGER,
                    PRIMARY KEY (trial_id, attempt_id)
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def record(
        self,
        *,
        trial_id: str,
        action_id: str,
        attempt_id: str,
        scenario_name: str,
        committed: bool,
        record_id: int | None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO action_outcomes
                (trial_id, action_id, attempt_id, scenario_name, committed, record_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    trial_id,
                    action_id,
                    attempt_id,
                    scenario_name,
                    int(committed),
                    record_id,
                ),
            )

    def rows(self) -> list[dict[str, object]]:
        with self._connect() as conn:
            result = conn.execute(
                "SELECT * FROM action_outcomes ORDER BY trial_id, attempt_id"
            ).fetchall()
        return [dict(row) for row in result]
