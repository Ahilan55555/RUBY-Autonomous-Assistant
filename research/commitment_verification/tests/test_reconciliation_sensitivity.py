from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.commitment_verification.experiments import run_reconciliation_sensitivity as runner
from research.commitment_verification.policy.reconciliation import (
    ReconciliationProtocol,
    ReconciliationSensor,
    ReconciliationStatus,
    select_reconciliation_decision,
    simulate_reconciliation,
)
from research.commitment_verification.policy.decision_policy import Decision
from research.commitment_verification.analysis.summarize_reconciliation_sensitivity import (
    summarize,
)


def test_false_negative_rate_grid_validation():
    assert runner._validate_probability_list("fnr", [0, 0.01, 0.1]) == (0.0, 0.01, 0.1)
    with pytest.raises(ValueError):
        runner._validate_probability_list("fnr", [])
    with pytest.raises(ValueError):
        runner._validate_probability_list("fnr", [0.01, 0.01])
    with pytest.raises(ValueError):
        runner._validate_probability_list("fnr", [0.1, 0.01])
    with pytest.raises(ValueError):
        runner._validate_probability_list("fnr", [float("nan")])
    with pytest.raises(ValueError):
        runner._validate_probability_list("fnr", [1.01])


def test_rate_labels_are_stable_and_path_safe():
    assert runner._rate_label(0.0) == "0"
    assert runner._rate_label(0.001) == "0.001"
    assert runner._rate_label(0.1) == "0.1"


def test_simulated_false_not_found_increases_monotonically_with_fnr():
    committed = np.ones(100, dtype=int)
    availability = np.full(100, 0.5)
    fn_u = np.linspace(0.0, 0.999, 100)
    fp_u = np.full(100, 0.5)
    counts = []
    for rate in (0.0, 0.01, 0.1, 0.5, 1.0):
        statuses = simulate_reconciliation(
            committed, availability, fn_u, fp_u,
            ReconciliationSensor(availability=1.0, false_negative_rate=rate),
        )
        counts.append(int(np.sum(statuses == ReconciliationStatus.NOT_FOUND.value)))
    assert counts == sorted(counts)
    assert counts[0] == 0
    assert counts[-1] == 100


def test_protocol_invariant_still_blocks_recovery_for_non_authoritative_query():
    result = select_reconciliation_decision(
        0.01,
        ReconciliationStatus.NOT_FOUND,
        1.0,
        ReconciliationProtocol(authoritative=False),
        ReconciliationSensor(false_negative_rate=0.01),
    )
    assert result.decision is not Decision.RECOVER
    assert not result.retry_authorized_by_protocol


def test_runner_emits_expected_rows_and_diagnostics(monkeypatch, tmp_path):
    n = 50
    labels = np.asarray([1] * 25 + [0] * 25, dtype=int)
    features = pd.DataFrame({"unused": np.zeros(n)})
    metadata = pd.DataFrame({
        "sample_id": [f"sample-{i}" for i in range(n)],
        "channel_regime": ["healthy"] * n,
        "commit_prior_setting": ["0.5"] * n,
        "action_type": [runner.ACTION_TYPE] * n,
    })
    probabilities = {
        "global_lr_raw": np.full(n, 0.1),
        "global_lr_platt": np.full(n, 0.1),
        "soft_mixture_raw": np.full(n, 0.1),
        "soft_mixture_platt": np.full(n, 0.1),
    }
    monkeypatch.setattr(runner, "load_split", lambda *_args: (features, labels, metadata))
    monkeypatch.setattr(
        runner,
        "fit_estimators_and_calibrators",
        lambda *_args, **_kwargs: ({}, probabilities, {"mock": True}),
    )
    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    output_dir = tmp_path / "out"

    result = runner.run_experiment(
        dataset_dir,
        output_dir,
        seed=123,
        trees=5,
        q_values=(1.0,),
        false_negative_rates=(0.0, 1.0),
        query_availability=1.0,
        false_positive_rate=0.0,
    )

    assert result["metric_rows"] == 12
    frame = pd.read_csv(output_dir / "reconciliation_sensitivity_metrics.csv")
    assert len(frame) == 12
    exact = frame[
        (frame["reconciliation_profile"] == "authoritative_fnr_0")
        & (frame["estimator"] == "global_lr")
        & (frame["probability_variant"] == "raw")
    ].iloc[0]
    faulty = frame[
        (frame["reconciliation_profile"] == "authoritative_fnr_1")
        & (frame["estimator"] == "global_lr")
        & (frame["probability_variant"] == "raw")
    ].iloc[0]
    assert exact["false_not_found_count"] == 0
    assert exact["duplicate_action_rate"] == pytest.approx(0.0)
    assert faulty["false_not_found_count"] == 25
    assert faulty["false_not_found_rate_among_available_committed"] == pytest.approx(1.0)
    assert faulty["recover_after_false_not_found_count"] > 0
    assert faulty["duplicate_from_false_not_found_count"] > 0
    assert (output_dir / "reconciliation_sensitivity_report.json").is_file()
    assert (output_dir / "run_manifest.json").is_file()
    assert (output_dir / "reconciliation_sensitivity_evaluator_only.csv").is_file()


def test_runner_refuses_nonempty_output_directory(tmp_path):
    dataset = tmp_path / "dataset"
    dataset.mkdir()
    output = tmp_path / "out"
    output.mkdir()
    (output / "existing.txt").write_text("keep")
    with pytest.raises(FileExistsError):
        runner.run_experiment(dataset, output)


def test_summary_uses_aggregate_files_and_keeps_exploratory_status(tmp_path, monkeypatch):
    n = 40
    labels = np.asarray([1] * 20 + [0] * 20, dtype=int)
    features = pd.DataFrame({"unused": np.zeros(n)})
    metadata = pd.DataFrame({
        "sample_id": [f"sample-{i}" for i in range(n)],
        "channel_regime": ["healthy"] * n,
        "commit_prior_setting": ["0.5"] * n,
        "action_type": [runner.ACTION_TYPE] * n,
    })
    probabilities = {
        name: np.full(n, 0.1)
        for name in ("global_lr_raw", "global_lr_platt", "soft_mixture_raw", "soft_mixture_platt")
    }
    monkeypatch.setattr(runner, "load_split", lambda *_args: (features, labels, metadata))
    monkeypatch.setattr(
        runner,
        "fit_estimators_and_calibrators",
        lambda *_args, **_kwargs: ({}, probabilities, {"mock": True}),
    )
    dataset_dir = tmp_path / "dataset"
    dataset_dir.mkdir()
    output_dir = tmp_path / "out"
    runner.run_experiment(
        dataset_dir, output_dir, seed=7, trees=2, q_values=(0.5,),
        false_negative_rates=(0.0, 0.1), query_availability=1.0,
    )
    summary_result = summarize(output_dir, output_dir / "summary")
    assert summary_result["summary_rows"] == 12
    assert summary_result["markdown_display_rows"] == 4
    markdown = (output_dir / "summary/reconciliation_sensitivity_summary.md").read_text()
    assert "Exploratory only" in markdown
    assert "False NOT_FOUND" in markdown
