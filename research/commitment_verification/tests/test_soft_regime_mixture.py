import numpy as np
import pandas as pd
import pytest

from research.commitment_verification.experiments.run_soft_regime_mixture import (
    CHANNELS,
    PlattMap,
    _fit_temperature,
    _temperature_scale,
    binary_metrics,
    select_model_features,
)


def test_temperature_scaled_probabilities_sum_to_one():
    p = np.array([[0.5, 0.3, 0.1, 0.1], [0.1, 0.2, 0.6, 0.1]])
    result = _temperature_scale(p, 1.2)
    assert result.shape == p.shape
    assert np.allclose(result.sum(axis=1), 1.0)
    assert np.all(result > 0)


def test_fit_temperature_returns_bounded_positive_value():
    p = np.array([[0.7, 0.1, 0.1, 0.1], [0.1, 0.7, 0.1, 0.1],
                  [0.1, 0.1, 0.7, 0.1], [0.1, 0.1, 0.1, 0.7]])
    y = np.asarray(CHANNELS)
    t = _fit_temperature(p, y)
    assert 0.25 <= t <= 4.0


def test_platt_map_outputs_valid_probabilities():
    p = np.linspace(0.05, 0.95, 100)
    y = (p > 0.5).astype(int)
    model = PlattMap(7).fit(p, y)
    out = model.predict(p)
    assert out.shape == p.shape
    assert np.all((out >= 0.0) & (out <= 1.0))


def test_binary_metrics_contains_calibration_and_discrimination_metrics():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.3, 0.7, 0.9])
    result = binary_metrics(y, p, bins=4)
    for key in ("roc_auc", "pr_auc_average_precision", "brier_score", "log_loss", "ece"):
        assert key in result
    assert result["roc_auc"] == pytest.approx(1.0)


def test_model_feature_validator_rejects_hidden_metadata():
    frame = pd.DataFrame({
        "execution_status": ["success"],
        "confirmation_status": ["success"],
        "postcondition_state": ["present"],
        "observation_age_ms": [100],
        "time_since_action_ms": [300],
        "evidence_source": ["dom"],
        "channel_regime": ["healthy"],
    })
    with pytest.raises(ValueError, match="Unexpected columns"):
        select_model_features(frame)
