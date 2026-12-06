import numpy as np
import pandas as pd
import pytest

from research.commitment_verification.experiments.run_age_ablation import (
    AgeEvidenceInteractionTransformer,
    calculate_metrics,
    permute_age_pair,
)


def frame():
    return pd.DataFrame({
        "execution_status": ["success", "unknown", "failed", "pending"],
        "confirmation_status": ["success", "missing", "failure", "pending"],
        "postcondition_state": ["present", "unavailable", "absent", "present"],
        "evidence_source": ["dom", "screenshot", "notification", "accessibility_tree"],
        "observation_age_ms": [100, 1000, 5000, 300],
        "time_since_action_ms": [500, 1500, 6000, 800],
    })


def test_interaction_transformer_creates_finite_matrix():
    x = frame()
    transformer = AgeEvidenceInteractionTransformer().fit(x)
    out = transformer.transform(x)
    assert out.shape[0] == len(x)
    assert out.shape[1] > 4
    assert np.isfinite(out).all()


def test_interaction_transformer_rejects_hidden_metadata():
    x = frame()
    x["channel_regime"] = "outage"
    transformer = AgeEvidenceInteractionTransformer().fit(frame())
    with pytest.raises(ValueError, match="schema"):
        transformer.transform(x)


def test_age_pair_permutation_preserves_values_but_reorders_rows():
    x = frame()
    shuffled = permute_age_pair(x, seed=17)
    assert sorted(map(tuple, x[["observation_age_ms", "time_since_action_ms"]].to_numpy())) == sorted(
        map(tuple, shuffled[["observation_age_ms", "time_since_action_ms"]].to_numpy())
    )
    assert shuffled.equals(permute_age_pair(x, seed=17))


def test_metrics_returns_expected_keys_and_finite_values():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.3, 0.7, 0.9])
    metrics = calculate_metrics(y, p)
    assert metrics["roc_auc"] == 1.0
    assert 0 <= metrics["ece"] <= 1
    assert metrics["samples"] == 4
