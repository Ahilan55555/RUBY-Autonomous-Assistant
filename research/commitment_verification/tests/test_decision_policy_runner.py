from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.commitment_verification.experiments.run_decision_policy import (
    ACTION_TYPE,
    _safe_three_way_decisions,
    _two_way_cost_decisions,
    evaluate_decision_vector,
    run_experiment,
)
from research.commitment_verification.policy.cost_model import DEFAULT_COST_PROFILE
from research.commitment_verification.policy.decision_policy import Decision


def test_evaluator_counts_recovery_and_duplicate_side_effects():
    decisions = ["recover", "recover", "accept", "abstain"]
    first_committed = [0, 1, 0, 1]
    uniforms = [0.10, 0.10, 0.10, 0.10]

    result = evaluate_decision_vector(
        decisions, first_committed, uniforms, 0.5
    )

    assert result["logical_actions"] == 4
    assert result["recover_actions"] == 2
    assert result["task_completed_actions"] == 3
    assert result["actions_with_duplicate_side_effects"] == 1
    assert result["total_duplicate_records"] == 1
    assert result["successful_recoveries_after_noncommit"] == 1
    assert result["false_success_accepts"] == 1
    assert result["abstain_actions"] == 1


def test_failed_recovery_does_not_complete_an_initial_noncommit():
    result = evaluate_decision_vector(
        ["recover"], [0], [0.9], 0.5
    )
    assert result["task_completion_rate"] == 0.0
    assert result["failed_recoveries_after_noncommit"] == 1
    assert result["mean_realized_cost"] == pytest.approx(
        DEFAULT_COST_PROFILE.recovery_attempt + DEFAULT_COST_PROFILE.failed_recovery
    )


def test_abstention_does_not_count_as_false_success():
    result = evaluate_decision_vector(
        ["abstain", "accept"], [0, 0], [0.1, 0.1], 0.75
    )
    assert result["false_success_accepts"] == 1
    assert result["false_success_rate_among_accepts"] == 1.0
    assert result["abstain_actions"] == 1


def test_safe_policy_never_selects_recover_for_unprotected_action():
    probabilities = np.asarray([0.0, 0.1, 0.3, 0.9, 1.0])
    for q in (0.25, 0.5, 0.75, 1.0):
        decisions = _safe_three_way_decisions(probabilities, q, DEFAULT_COST_PROFILE)
        assert Decision.RECOVER.value not in set(decisions)
        assert set(decisions).issubset({Decision.ACCEPT.value, Decision.ABSTAIN.value})


def test_ungated_two_way_comparator_can_select_recovery():
    decisions = _two_way_cost_decisions(
        np.asarray([0.0, 0.1, 0.2, 0.9]), 0.75, DEFAULT_COST_PROFILE
    )
    assert decisions[0] == Decision.RECOVER.value
    assert Decision.RECOVER.value in set(decisions)


def test_invalid_decision_vector_rejected():
    with pytest.raises(ValueError, match="unknown"):
        evaluate_decision_vector(["retry"], [0], [0.1], 0.5)


def _write_tiny_dataset(root: Path) -> None:
    channels = {
        "degraded": ("pending", "missing", "unavailable", "screenshot"),
        "healthy": ("success", "success", "present", "dom"),
        "outage": ("unknown", "missing", "unavailable", "accessibility"),
        "stale": ("pending", "pending", "stale_present", "notification"),
    }
    rng = np.random.default_rng(12345)
    for split, count_per_channel in (("train", 80), ("calibration", 60), ("test", 60)):
        features = []
        labels = []
        metadata = []
        serial = 0
        for channel, (execution, confirmation, postcondition, source) in channels.items():
            # Equal binary representation per channel ensures every expert and
            # calibration map sees both classes in this smoke-test dataset.
            y_values = np.asarray(([0, 1] * (count_per_channel // 2)), dtype=int)
            rng.shuffle(y_values)
            for y in y_values:
                serial += 1
                sample_id = f"{split}-{serial:05d}"
                age = int(rng.integers(100, 30000))
                features.append({
                    "sample_id": sample_id,
                    "execution_status": execution,
                    "confirmation_status": confirmation,
                    "postcondition_state": postcondition,
                    "observation_age_ms": age,
                    "time_since_action_ms": age + int(rng.integers(100, 1500)),
                    "evidence_source": source,
                })
                labels.append({"sample_id": sample_id, "committed": int(y)})
                metadata.append({
                    "sample_id": sample_id,
                    "split": split,
                    "simulation_seed": 12345,
                    "channel_regime": channel,
                    "commit_prior_setting": 0.5,
                    "action_type": ACTION_TYPE,
                })
        pd.DataFrame(features).to_csv(root / f"{split}_features.csv", index=False)
        pd.DataFrame(labels).to_csv(root / f"{split}_labels.csv", index=False)
        pd.DataFrame(metadata).to_csv(root / f"{split}_metadata.csv", index=False)
    (root / "dataset_manifest.json").write_text(json.dumps({"dataset": "runner_smoke_test"}))


def test_end_to_end_runner_smoke_test(tmp_path: Path):
    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    _write_tiny_dataset(dataset_dir)
    output_dir = tmp_path / "output"

    result = run_experiment(
        dataset_dir,
        output_dir,
        seed=101,
        trees=30,
        q_values=(0.5, 0.75),
    )

    assert result["test_actions"] == 4 * 60
    assert (output_dir / "policy_metrics.csv").exists()
    assert (output_dir / "decision_policy_report.json").exists()
    assert (output_dir / "run_manifest.json").exists()
    assert (output_dir / "decision_policy_models.joblib").exists()
    metrics = pd.read_csv(output_dir / "policy_metrics.csv")
    safe_rows = metrics[
        metrics["policy"] == "proposed_cost_sensitive_three_way_safety_gated"
    ]
    assert not safe_rows.empty
    assert (safe_rows["recover_actions"] == 0).all()


def test_runner_refuses_nonempty_output_directory(tmp_path: Path):
    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    _write_tiny_dataset(dataset_dir)
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    (output_dir / "existing.txt").write_text("preserve")

    with pytest.raises(FileExistsError):
        run_experiment(dataset_dir, output_dir, q_values=(0.5,))
