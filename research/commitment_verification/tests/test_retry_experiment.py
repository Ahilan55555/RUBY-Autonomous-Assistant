from __future__ import annotations

import json
from pathlib import Path

from research.commitment_verification.experiments.run_retry import run
from research.commitment_verification.policies.retry_policies import (
    POLICIES,
    never_retry,
    retry_on_ambiguous_confirmation,
    retry_on_any_non_success,
    retry_on_explicit_failure,
)


def test_policy_rules_use_observation_fields_only() -> None:
    ambiguous = {
        "execution_status": "unknown",
        "confirmation_status": "missing",
        "observed_record_count": None,
    }
    explicit_failure = {
        "execution_status": "failed",
        "confirmation_status": "failure",
        "observed_record_count": 0,
    }
    success = {
        "execution_status": "success",
        "confirmation_status": "success",
        "observed_record_count": 1,
    }

    assert never_retry(ambiguous) is False
    assert retry_on_ambiguous_confirmation(ambiguous) is True
    assert retry_on_explicit_failure(ambiguous) is False
    assert retry_on_explicit_failure(explicit_failure) is True
    assert retry_on_any_non_success(ambiguous) is True
    assert retry_on_any_non_success(success) is False


def test_paired_retry_experiment_has_expected_tradeoffs(tmp_path: Path) -> None:
    summaries = run(tmp_path / "retry_run", repetitions=1)
    by_name = {str(summary["policy"]): summary for summary in summaries}

    no_retry = by_name["no_retry"]
    assert no_retry["completed_actions"] == 3
    assert no_retry["retried_actions"] == 0
    assert no_retry["total_duplicate_records"] == 0

    ambiguous = by_name["retry_on_ambiguous_confirmation"]
    assert ambiguous["completed_actions"] == 5
    assert ambiguous["retried_actions"] == 4
    assert ambiguous["total_duplicate_records"] == 2
    assert ambiguous["recovered_actions_after_first_attempt_noncommit"] == 2

    explicit = by_name["retry_on_explicit_failure"]
    assert explicit["completed_actions"] == 4
    assert explicit["retried_actions"] == 1
    assert explicit["total_duplicate_records"] == 0

    any_non_success = by_name["retry_on_any_non_success"]
    assert any_non_success["completed_actions"] == 6
    assert any_non_success["retried_actions"] == 5
    assert any_non_success["total_duplicate_records"] == 2


def test_ambiguous_observations_can_have_different_ground_truth(tmp_path: Path) -> None:
    run_dir = tmp_path / "retry_run"
    run(run_dir, repetitions=1)

    policy_dir = run_dir / "no_retry"
    observations = [
        json.loads(line)
        for line in (policy_dir / "agent_observations.jsonl").read_text().splitlines()
    ]
    ledger_rows = __import__(
        "research.commitment_verification.instrumentation.ground_truth_ledger",
        fromlist=["GroundTruthLedger"],
    ).GroundTruthLedger(policy_dir / "ground_truth.sqlite3").rows()

    # These two observations are indistinguishable on the relevant evidence fields.
    selected = {}
    for observation, label in zip(observations, ledger_rows):
        if label["scenario_name"] in {
            "commit_confirmation_lost",
            "no_commit_confirmation_lost",
        }:
            selected[label["scenario_name"]] = (observation, label)

    committed_obs, committed_label = selected["commit_confirmation_lost"]
    failed_obs, failed_label = selected["no_commit_confirmation_lost"]
    evidence_fields = ("execution_status", "confirmation_status", "observed_record_count")
    assert tuple(committed_obs[field] for field in evidence_fields) == tuple(
        failed_obs[field] for field in evidence_fields
    )
    assert committed_label["committed"] == 1
    assert failed_label["committed"] == 0


def test_agent_observation_logs_do_not_contain_evaluation_labels(tmp_path: Path) -> None:
    run_dir = tmp_path / "retry_run"
    run(run_dir, repetitions=1)
    path = run_dir / "retry_on_ambiguous_confirmation" / "agent_observations.jsonl"
    forbidden = {"committed", "ground_truth", "record_id", "scenario_name", "scenario"}

    for line in path.read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        assert forbidden.isdisjoint(event)


def test_all_expected_policies_are_included() -> None:
    assert [policy.name for policy in POLICIES] == [
        "no_retry",
        "retry_on_ambiguous_confirmation",
        "retry_on_explicit_failure",
        "retry_on_any_non_success",
    ]
