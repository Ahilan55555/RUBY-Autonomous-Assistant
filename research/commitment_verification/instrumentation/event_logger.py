"""Writes only agent-visible observations to JSON Lines."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ALLOWED_FEATURE_FIELDS = {
    "trial_id",
    "action_id",
    "attempt_id",
    "execution_status",
    "confirmation_status",
    "observed_record_count",
}

FORBIDDEN_LABEL_FIELDS = {
    "committed",
    "ground_truth",
    "record_id",
    "scenario_name",
    "scenario",
}


class AgentEventLogger:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log_observation(self, observation: dict[str, Any]) -> None:
        forbidden = FORBIDDEN_LABEL_FIELDS.intersection(observation)
        if forbidden:
            raise ValueError(
                "Ground-truth/harness fields cannot enter agent-visible log: "
                + ", ".join(sorted(forbidden))
            )

        unknown = set(observation) - ALLOWED_FEATURE_FIELDS
        if unknown:
            raise ValueError(
                "Unexpected fields in agent-visible log: " + ", ".join(sorted(unknown))
            )

        event = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            **observation,
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
