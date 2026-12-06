from __future__ import annotations

import json
from pathlib import Path

from research.commitment_verification.experiments.run_stochastic_retry import run


def _by_policy(rows, probability):
    return {
        row["policy"]: row
        for row in rows
        if row["retry_success_probability_setting"] == probability
    }


def test_probability_zero_means_no_retry_can_recover(tmp_path: Path) -> None:
    summaries = run(
        tmp_path / "q0", repetitions=2, seed=44,
        retry_success_probabilities=(0.0,),
    )
    for row in summaries:
        assert row["logical_actions"] == 12
        assert row["completed_actions"] == row["first_attempt_committed_actions"]
        assert row["total_duplicate_records"] == 0
        assert row["successful_retries"] == 0


def test_probability_one_reproduces_deterministic_tradeoffs(tmp_path: Path) -> None:
    summaries = run(
        tmp_path / "q1", repetitions=1, seed=44,
        retry_success_probabilities=(1.0,),
    )
    rows = _by_policy(summaries, 1.0)
    assert rows["no_retry"]["completed_actions"] == 3
    assert rows["no_retry"]["total_duplicate_records"] == 0
    assert rows["retry_on_ambiguous_confirmation"]["completed_actions"] == 5
    assert rows["retry_on_ambiguous_confirmation"]["total_duplicate_records"] == 2
    assert rows["retry_on_explicit_failure"]["completed_actions"] == 4
    assert rows["retry_on_explicit_failure"]["total_duplicate_records"] == 0
    assert rows["retry_on_any_non_success"]["completed_actions"] == 6
    assert rows["retry_on_any_non_success"]["total_duplicate_records"] == 2


def test_same_seed_produces_same_policy_summaries(tmp_path: Path) -> None:
    first = run(tmp_path / "first", repetitions=3, seed=123, retry_success_probabilities=(0.4, 0.8))
    second = run(tmp_path / "second", repetitions=3, seed=123, retry_success_probabilities=(0.4, 0.8))
    assert first == second


def test_observation_logs_exclude_scenario_and_ground_truth(tmp_path: Path) -> None:
    run(tmp_path / "run", repetitions=2, seed=7, retry_success_probabilities=(0.5,))
    log = tmp_path / "run" / "q_0.50" / "retry_on_ambiguous_confirmation" / "agent_observations.jsonl"
    forbidden = {"committed", "ground_truth", "record_id", "scenario_name", "scenario"}
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert rows
    assert all(forbidden.isdisjoint(row) for row in rows)
    # Some actions are retried, so there must be more observations than logical actions.
    assert len(rows) > 12


def test_common_random_schedule_keeps_first_attempt_counts_paired(tmp_path: Path) -> None:
    summaries = run(
        tmp_path / "paired", repetitions=5, seed=81,
        retry_success_probabilities=(0.25, 0.75),
    )
    expected = 30
    for row in summaries:
        assert row["logical_actions"] == expected
        assert row["first_attempt_committed_actions"] == 15
        assert row["first_attempt_not_committed_actions"] == 15
