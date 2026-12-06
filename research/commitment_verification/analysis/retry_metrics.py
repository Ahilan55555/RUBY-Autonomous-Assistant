"""Evaluation metrics for the controlled retry-policy experiment."""

from __future__ import annotations

from typing import Iterable, Mapping


def summarize_trials(trials: Iterable[Mapping[str, object]]) -> dict[str, object]:
    rows = list(trials)
    if not rows:
        raise ValueError("Cannot summarize an empty trial set")

    logical_actions = len(rows)
    retries = sum(bool(row["retry_attempted"]) for row in rows)
    first_committed = sum(bool(row["first_attempt_committed"]) for row in rows)
    completed = sum(bool(row["task_completed"]) for row in rows)
    duplicate_actions = sum(int(row["duplicate_records"]) > 0 for row in rows)
    duplicate_records = sum(int(row["duplicate_records"]) for row in rows)
    unnecessary_retries = sum(bool(row["unnecessary_retry"]) for row in rows)
    first_noncommits = logical_actions - first_committed
    recovered = sum(bool(row["recovered_after_noncommit"]) for row in rows)
    total_attempts = sum(int(row["attempt_count"]) for row in rows)

    return {
        "logical_actions": logical_actions,
        "first_attempt_committed_actions": first_committed,
        "first_attempt_not_committed_actions": first_noncommits,
        "total_attempts": total_attempts,
        "retried_actions": retries,
        "retry_rate": retries / logical_actions,
        "completed_actions": completed,
        "task_completion_rate": completed / logical_actions,
        "actions_with_duplicate_side_effects": duplicate_actions,
        "duplicate_action_rate": duplicate_actions / logical_actions,
        "total_duplicate_records": duplicate_records,
        "unnecessary_retries": unnecessary_retries,
        "unnecessary_retry_rate_per_action": unnecessary_retries / logical_actions,
        "unnecessary_retry_fraction_of_retries": (
            unnecessary_retries / retries if retries else 0.0
        ),
        "recovered_actions_after_first_attempt_noncommit": recovered,
        "recovery_rate_after_first_attempt_noncommit": (
            recovered / first_noncommits if first_noncommits else None
        ),
        "mean_attempts_per_action": total_attempts / logical_actions,
    }
