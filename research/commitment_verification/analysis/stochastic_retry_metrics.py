"""Metrics for the randomized retry-success probability sweep."""
from __future__ import annotations

from math import sqrt
from typing import Iterable, Mapping


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    """Approximate 95% Wilson interval for a binomial proportion."""
    if total <= 0:
        return None
    p = successes / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2.0 * total)) / denom
    half = (z * sqrt((p * (1.0 - p) / total) + (z * z / (4.0 * total * total)))) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def summarize_stochastic_trials(
    trials: Iterable[Mapping[str, object]], *, retry_success_probability: float
) -> dict[str, object]:
    rows = list(trials)
    if not rows:
        raise ValueError("Cannot summarize an empty trial set")

    n = len(rows)
    retries = [row for row in rows if bool(row["retry_attempted"])]
    retry_successes = sum(bool(row["retry_committed"]) for row in retries)
    completed = sum(bool(row["task_completed"]) for row in rows)
    duplicates = sum(int(row["duplicate_records"]) > 0 for row in rows)
    first_noncommits = sum(not bool(row["first_attempt_committed"]) for row in rows)
    recovered = sum(bool(row["recovered_after_noncommit"]) for row in rows)
    unnecessary = sum(bool(row["unnecessary_retry"]) for row in rows)

    completion_ci = wilson_interval(completed, n)
    duplicate_ci = wilson_interval(duplicates, n)

    return {
        "logical_actions": n,
        "retry_success_probability_setting": retry_success_probability,
        "first_attempt_committed_actions": n - first_noncommits,
        "first_attempt_not_committed_actions": first_noncommits,
        "retried_actions": len(retries),
        "retry_rate": len(retries) / n,
        "successful_retries": retry_successes,
        "failed_retries": len(retries) - retry_successes,
        "retry_success_rate_observed": retry_successes / len(retries) if retries else None,
        "completed_actions": completed,
        "task_completion_rate": completed / n,
        "task_completion_rate_wilson_95ci_low": completion_ci[0] if completion_ci else None,
        "task_completion_rate_wilson_95ci_high": completion_ci[1] if completion_ci else None,
        "actions_with_duplicate_side_effects": duplicates,
        "duplicate_action_rate": duplicates / n,
        "duplicate_action_rate_wilson_95ci_low": duplicate_ci[0] if duplicate_ci else None,
        "duplicate_action_rate_wilson_95ci_high": duplicate_ci[1] if duplicate_ci else None,
        "total_duplicate_records": sum(int(row["duplicate_records"]) for row in rows),
        "retries_after_first_attempt_already_committed": unnecessary,
        "recovery_rate_after_first_attempt_noncommit": recovered / first_noncommits if first_noncommits else None,
        "mean_attempts_per_action": sum(int(row["attempt_count"]) for row in rows) / n,
    }
