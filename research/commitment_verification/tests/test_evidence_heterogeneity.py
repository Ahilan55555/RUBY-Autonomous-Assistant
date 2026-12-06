import numpy as np
import pandas as pd

from research.commitment_verification.experiments.diagnose_evidence_heterogeneity import (
    _add_age_band_and_interactions,
    _ece,
    _metrics,
    _with_age_interactions,
)


def _frame(ages):
    categories = {
        "execution_status": ["unknown", "success", "failed", "pending"],
        "confirmation_status": ["missing", "success", "failure", "pending"],
        "postcondition_state": ["present", "absent", "unavailable", "present"],
        "evidence_source": ["dom", "screenshot", "notification", "accessibility_tree"],
    }
    return pd.DataFrame({
        **{name: [values[i % len(values)] for i in range(len(ages))]
           for name, values in categories.items()},
        "observation_age_ms": ages,
        "time_since_action_ms": [a + 100 for a in ages],
    })


def test_age_interactions_use_only_observable_columns():
    frame = _frame([100, 700, 3000, 12000])
    result = _add_age_band_and_interactions(frame, [500, 2000, 9000])
    assert "observable_age_band" in result.columns
    assert "postcondition_state_by_age" in result.columns
    assert "execution_status_by_age" in result.columns
    assert "confirmation_status_by_age" in result.columns
    assert "channel_regime" not in result.columns
    assert "committed" not in result.columns


def test_age_interaction_edges_are_derived_from_train_only():
    train = _frame([100, 200, 300, 400, 500])
    test = _frame([10000, 20000, 30000, 40000])
    train_aug, test_aug, edges = _with_age_interactions(train, test)
    assert len(edges) == 4
    assert test_aug["observable_age_band"].str.startswith("age_q").all()
    assert len(train_aug) == len(train)


def test_metrics_report_discrimination_and_probability_quality():
    y = np.array([0, 0, 1, 1])
    p = np.array([0.1, 0.2, 0.8, 0.9])
    result = _metrics(y, p, bins=5)
    assert result["roc_auc"] == 1.0
    assert result["brier_score"] < 0.03
    assert result["log_loss"] > 0
    assert result["samples"] == 4


def test_ece_is_zero_for_constant_well_matched_probability():
    y = np.array([0, 1, 0, 1])
    p = np.array([0.5, 0.5, 0.5, 0.5])
    assert _ece(y, p, bins=10) == 0.0
