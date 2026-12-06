from __future__ import annotations

import json
from pathlib import Path

import pytest

from research.commitment_verification.environment.mock_app import MockApplication
from research.commitment_verification.environment.scenarios import get_scenario
from research.commitment_verification.instrumentation.event_logger import AgentEventLogger
from research.commitment_verification.instrumentation.ground_truth_ledger import GroundTruthLedger


def test_commit_creates_exactly_one_record(tmp_path: Path) -> None:
    app = MockApplication(tmp_path / "app.sqlite3")
    outcome = app.execute_create_record(
        trial_id="t1",
        action_id="a1",
        attempt_id="attempt1",
        payload="test",
        scenario=get_scenario("normal_commit"),
    )
    assert outcome.committed is True
    assert outcome.record_id is not None
    assert app.record_count_for_attempt("attempt1") == 1
    assert app.count_records_for_action("a1") == 1


def test_non_commit_creates_no_record(tmp_path: Path) -> None:
    app = MockApplication(tmp_path / "app.sqlite3")
    outcome = app.execute_create_record(
        trial_id="t1",
        action_id="a1",
        attempt_id="attempt1",
        payload="test",
        scenario=get_scenario("pre_commit_failure"),
    )
    assert outcome.committed is False
    assert outcome.record_id is None
    assert app.record_count_for_attempt("attempt1") == 0


def test_retries_are_non_idempotent_and_duplicate_side_effects_are_countable(
    tmp_path: Path,
) -> None:
    app = MockApplication(tmp_path / "app.sqlite3")
    scenario = get_scenario("normal_commit")
    for attempt in ("attempt1", "attempt2"):
        app.execute_create_record(
            trial_id="t1",
            action_id="same-logical-action",
            attempt_id=attempt,
            payload="same request",
            scenario=scenario,
        )
    assert app.count_records_for_action("same-logical-action") == 2


def test_agent_log_does_not_accept_ground_truth_fields(tmp_path: Path) -> None:
    logger = AgentEventLogger(tmp_path / "observations.jsonl")
    with pytest.raises(ValueError, match="Ground-truth"):
        logger.log_observation(
            {
                "trial_id": "t1",
                "action_id": "a1",
                "attempt_id": "x1",
                "execution_status": "unknown",
                "confirmation_status": "missing",
                "committed": True,
            }
        )


def test_agent_log_contains_only_observations(tmp_path: Path) -> None:
    path = tmp_path / "observations.jsonl"
    logger = AgentEventLogger(path)
    logger.log_observation(
        {
            "trial_id": "t1",
            "action_id": "a1",
            "attempt_id": "x1",
            "execution_status": "unknown",
            "confirmation_status": "missing",
            "observed_record_count": None,
        }
    )
    event = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert "committed" not in event
    assert "ground_truth" not in event
    assert "scenario_name" not in event


def test_ledger_keeps_labels_in_separate_database(tmp_path: Path) -> None:
    ledger = GroundTruthLedger(tmp_path / "ground_truth.sqlite3")
    ledger.record(
        trial_id="t1",
        action_id="a1",
        attempt_id="x1",
        scenario_name="commit_confirmation_lost",
        committed=True,
        record_id=42,
    )
    rows = ledger.rows()
    assert len(rows) == 1
    assert rows[0]["committed"] == 1
    assert rows[0]["scenario_name"] == "commit_confirmation_lost"
