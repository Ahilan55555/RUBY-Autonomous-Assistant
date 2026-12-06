from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.commitment_verification.dataset.generator import generate_dataset
from research.commitment_verification.estimation.metrics import (
    expected_calibration_error,
    probability_metrics,
)
from research.commitment_verification.estimation.model import (
    CalibratedCommitmentEstimator,
    load_split,
    select_model_features,
)
from research.commitment_verification.estimation.run_estimator import run_experiment


def _small_dataset(root: Path) -> Path:
    dataset = root / "dataset"
    generate_dataset(dataset, samples_per_split=300, seed=127)
    return dataset


def test_feature_selector_drops_sample_id_and_rejects_hidden_columns():
    frame = pd.DataFrame(
        {
            "sample_id": ["a"],
            "execution_status": ["unknown"],
            "confirmation_status": ["missing"],
            "postcondition_state": ["unavailable"],
            "observation_age_ms": [100],
            "time_since_action_ms": [500],
            "evidence_source": ["dom"],
        }
    )
    selected = select_model_features(frame)
    assert "sample_id" not in selected.columns
    assert len(selected.columns) == 6

    leaked = frame.assign(committed=1)
    with pytest.raises(ValueError, match="possible label/metadata leakage"):
        select_model_features(leaked)


def test_feature_selector_rejects_missing_required_feature():
    frame = pd.DataFrame(
        {
            "execution_status": ["unknown"],
            "confirmation_status": ["missing"],
            "postcondition_state": ["unavailable"],
            "observation_age_ms": [100],
            "time_since_action_ms": [500],
        }
    )
    with pytest.raises(ValueError, match="Missing required feature"):
        select_model_features(frame)


def test_metrics_include_probability_and_discrimination_measures():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.3, 0.7, 0.9])
    metrics = probability_metrics(y, p, n_bins=4)
    assert metrics["roc_auc"] == pytest.approx(1.0)
    assert metrics["brier_score"] < 0.1
    assert metrics["log_loss"] > 0
    assert metrics["ece"] == pytest.approx(0.2)
    assert len(metrics["reliability_bins"]) > 0


def test_ece_is_zero_for_perfectly_reliable_single_bin():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.0, 0.0, 1.0, 1.0])
    assert expected_calibration_error(y, p, n_bins=2) == pytest.approx(0.0)


def test_load_split_aligns_sample_ids_and_separates_metadata(tmp_path):
    dataset = _small_dataset(tmp_path)
    features, labels, metadata = load_split(str(dataset), "train")
    assert len(features) == len(labels) == len(metadata) == 300
    assert "committed" not in features.columns
    assert "channel_regime" not in features.columns
    assert "channel_regime" in metadata.columns


def test_estimator_predicts_finite_raw_and_calibrated_probabilities(tmp_path):
    dataset = _small_dataset(tmp_path)
    x_train, y_train, _ = load_split(str(dataset), "train")
    x_cal, y_cal, _ = load_split(str(dataset), "calibration")
    x_test, _, _ = load_split(str(dataset), "test")
    estimator = CalibratedCommitmentEstimator.fit(x_train, y_train, x_cal, y_cal, seed=19)
    raw = estimator.predict_raw_proba(x_test)
    calibrated = estimator.predict_calibrated_proba(x_test)
    assert raw.shape == calibrated.shape == (300,)
    assert np.isfinite(raw).all() and np.isfinite(calibrated).all()
    assert ((raw >= 0) & (raw <= 1)).all()
    assert ((calibrated >= 0) & (calibrated <= 1)).all()


def test_experiment_writes_report_predictions_and_fitted_artifact(tmp_path):
    dataset = _small_dataset(tmp_path)
    output = tmp_path / "result"
    report = run_experiment(dataset, output, seed=23, n_bins=10)
    assert (output / "estimator_report.json").exists()
    assert (output / "test_predictions.csv").exists()
    assert (output / "commitment_estimator.joblib").exists()
    assert report["model"]["test_set_used_for_fitting_or_calibration"] is False
    loaded = json.loads((output / "estimator_report.json").read_text())
    assert "logistic_regression_raw" in loaded["test_metrics"]
    assert "logistic_regression_platt_calibrated" in loaded["test_metrics"]
    predictions = pd.read_csv(output / "test_predictions.csv")
    assert len(predictions) == 300
    assert "channel_regime" not in predictions.columns
    assert "commit_prior_setting" not in predictions.columns


def test_experiment_refuses_to_overwrite_nonempty_output(tmp_path):
    dataset = _small_dataset(tmp_path)
    output = tmp_path / "result"
    output.mkdir()
    (output / "keep.txt").write_text("preserve")
    with pytest.raises(FileExistsError):
        run_experiment(dataset, output)
