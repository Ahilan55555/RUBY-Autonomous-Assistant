import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.commitment_verification.confirmatory.run_confirmatory_evaluation import (
    _calc_policy_tables,
    _calc_prediction_tables,
    _holm_adjust,
    expected_bootstrap_parameters,
    _normalise_subrun_metadata,
    _paired_inference,
    prediction_metrics,
)


def test_prediction_metrics_returns_fixed_ten_bin_ece():
    y = [0, 0, 1, 1]
    p = [0.1, 0.2, 0.8, 0.9]
    result = prediction_metrics(y, p, bins=10)
    assert result["brier_score"] == pytest.approx(0.025)
    assert result["roc_auc"] == pytest.approx(1.0)
    assert result["average_precision"] == pytest.approx(1.0)
    assert result["ece_10_bins"] == pytest.approx(0.15)


def test_prediction_metrics_rejects_invalid_probabilities():
    with pytest.raises(ValueError):
        prediction_metrics([0, 1], [0.2, float("nan")])


def test_holm_adjustment_is_monotone_in_sorted_p_values():
    raw = [0.01, 0.04, 0.03]
    adjusted = _holm_adjust(raw)
    assert adjusted == pytest.approx([0.03, 0.06, 0.06])
    assert all(0 <= value <= 1 for value in adjusted)


def test_paired_inference_uses_seed_cluster_bootstrap():
    values = np.arange(10, dtype=float)
    indices = np.tile(np.arange(10), (200, 1))
    result = _paired_inference(values, bootstrap_indices=indices)
    assert result["n_seed_replicates"] == 10
    assert result["mean_paired_difference"] == pytest.approx(4.5)
    assert result["bootstrap_95ci_low"] == pytest.approx(4.5)
    assert result["bootstrap_95ci_high"] == pytest.approx(4.5)


def test_subrun_metadata_normalization_does_not_change_metrics(tmp_path):
    out = tmp_path / "seed_1"
    out.mkdir()
    report = {
        "status": "exploratory_development_evaluation",
        "metrics": [{"mean_realized_cost": 1.25}],
        "limitations": ["Previously inspected Dataset v2 test split; exploratory only and not confirmatory."],
    }
    manifest = {
        "status": "exploratory_development_evaluation",
        "test_split_usage": "Previously inspected during development; exploratory only, not confirmatory.",
    }
    (out / "reconciliation_miscalibration_report.json").write_text(json.dumps(report))
    (out / "run_manifest.json").write_text(json.dumps(manifest))

    _normalise_subrun_metadata(out, base_seed=20261220, runner_seed=20281220)

    report_after = json.loads((out / "reconciliation_miscalibration_report.json").read_text())
    manifest_after = json.loads((out / "run_manifest.json").read_text())
    assert report_after["status"] == "confirmatory_evaluation"
    assert report_after["source_runner_declared_status"] == "exploratory_development_evaluation"
    assert report_after["metrics"] == report["metrics"]
    assert report_after["limitations"] and "Previously inspected" not in report_after["limitations"][0]
    assert manifest_after["test_split_usage"].startswith("Fresh preregistered")


def _write_policy_metrics(path: Path, seed: int, actual_rates=(0.0, 0.5), q_values=(0.5,)):
    rows = []
    for estimator in ("global_lr", "soft_mixture"):
        for variant in ("raw", "platt"):
            for q in q_values:
                baseline = {
                    "actual_false_negative_rate_configured": np.nan,
                    "assumed_false_negative_rate": np.nan,
                    "q": q,
                    "estimator": estimator,
                    "probability_variant": variant,
                    "reconciliation_profile": "no_reconciliation_baseline",
                    "mean_realized_cost": 3.0 + seed * 0.001,
                    "duplicate_action_rate": 0.0,
                    "task_completion_rate": 0.5,
                    "false_success_rate_among_accepts": 0.1,
                    "abstention_rate": 0.5,
                    "accept_rate": 0.5,
                    "retry_rate": 0.0,
                    "recovery_success_rate_given_initial_noncommit": 0.0,
                    "mean_model_expected_decision_cost": 3.0,
                    "false_success_accepts": 10,
                    "actions_with_duplicate_side_effects": 0,
                    "logical_actions": 100,
                    "recover_actions": 0,
                    "abstain_actions": 50,
                    "accept_actions": 50,
                }
                rows.append(baseline)
                for actual in actual_rates:
                    rows.append({
                        **baseline,
                        "actual_false_negative_rate_configured": actual,
                        "assumed_false_negative_rate": 0.05,
                        "reconciliation_profile": f"actual_fnr_{str(actual).rstrip('0').rstrip('.') if actual else '0'}_assumed_fnr_0.05",
                        "mean_realized_cost": 2.0 + seed * 0.001,
                        "duplicate_action_rate": 0.01 + seed * 0.0001,
                        "task_completion_rate": 0.7,
                        "false_success_rate_among_accepts": 0.05,
                        "abstention_rate": 0.1,
                        "accept_rate": 0.5,
                        "retry_rate": 0.2,
                        "recovery_success_rate_given_initial_noncommit": 0.4,
                        "mean_model_expected_decision_cost": 2.0,
                        "false_success_accepts": 5,
                        "actions_with_duplicate_side_effects": 1,
                        "logical_actions": 100,
                        "recover_actions": 20,
                        "abstain_actions": 10,
                        "accept_actions": 70,
                    })
    pd.DataFrame(rows).to_csv(path, index=False)


def test_policy_tables_create_ten_seed_paired_comparisons(tmp_path):
    seed_outputs = []
    for seed in range(10):
        seed_dir = tmp_path / f"seed_{seed}"
        seed_dir.mkdir()
        _write_policy_metrics(seed_dir / "reconciliation_miscalibration_metrics.csv", seed)
        seed_outputs.append((seed, seed_dir))

    per_seed, paired, inference = _calc_policy_tables(
        seed_outputs,
        actual_rates=[0.0, 0.5],
        q_values=[0.5],
        fixed_assumed_rate=0.05,
        bootstrap_replicates=200,
        bootstrap_seed=1234,
    )
    assert len(per_seed) == 10 * 2 * 2 * 2
    assert len(paired) > 0
    assert set(inference["n_seed_replicates"]) == {10}
    main = inference[
        (inference["comparison"] == "soft_mixture_policy_vs_same_estimator_no_reconciliation")
        & (inference["metric"] == "mean_realized_cost")
        & (inference["probability_variant"] == "raw")
    ]
    assert len(main) == 2
    assert (main["mean_paired_difference"] < 0).all()


def test_predictive_tables_create_paired_seed_inference(tmp_path):
    seed_outputs = []
    for seed in range(10):
        seed_dir = tmp_path / f"seed_{seed}"
        seed_dir.mkdir()
        y = np.array([0, 0, 1, 1] * 25)
        frame = pd.DataFrame({"committed_evaluator_only": y})
        frame["p_global_lr_raw"] = np.where(y == 1, 0.75, 0.25)
        frame["p_global_lr_platt"] = np.where(y == 1, 0.70, 0.30)
        frame["p_soft_mixture_raw"] = np.where(y == 1, 0.80, 0.20)
        frame["p_soft_mixture_platt"] = np.where(y == 1, 0.72, 0.28)
        frame.to_csv(seed_dir / "reconciliation_miscalibration_evaluator_only.csv", index=False)
        seed_outputs.append((seed, seed_dir))

    per_seed, inference = _calc_prediction_tables(
        seed_outputs, bins=10, bootstrap_replicates=200, bootstrap_seed=9876
    )
    assert len(per_seed) == 40
    assert len(inference) == 10
    assert set(inference["n_seed_replicates"]) == {10}
    brier = inference[(inference["metric"] == "brier_score") & (inference["probability_variant"] == "raw")].iloc[0]
    assert brier["mean_paired_difference"] < 0


def test_bootstrap_settings_are_read_from_top_level_registry_fields():
    registry = {
        "confirmatory_parameters": {"calibration_bins": 10},
        "bootstrap_replicates": 10000,
        "bootstrap_seed": 20269999,
    }
    assert expected_bootstrap_parameters(registry) == {
        "bootstrap_replicates": 10000,
        "bootstrap_seed": 20269999,
    }


def test_bootstrap_settings_reject_missing_or_invalid_registry_values():
    with pytest.raises(ValueError, match="top-level"):
        expected_bootstrap_parameters({"confirmatory_parameters": {}})
    with pytest.raises(ValueError, match="positive"):
        expected_bootstrap_parameters({"bootstrap_replicates": 0, "bootstrap_seed": 1})
