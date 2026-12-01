import pytest

from experiments.gui_verification.metrics import (
    calibration_metrics,
    evaluate_records,
)


def test_calibration_metrics():
    result = calibration_metrics(
        [0.9, 0.8, 0.5],
        [1, 0, 1],
        bins=10,
    )

    assert result["brier_score"] == pytest.approx(0.30)
    assert result["ece"] == pytest.approx(0.4666667)


def test_empty_calibration_data():
    result = calibration_metrics([], [])

    assert result["brier_score"] is None
    assert result["ece"] is None


def test_metrics_separate_failure_from_abstention():
    records = [
        {
            "ground_truth_effect": True,
            "verification_status": "success",
            "effect_count": 1,
            "duplicate_effects": 0,
            "calibrated_probability": 0.9,
        },
        {
            "ground_truth_effect": False,
            "verification_status": "success",
            "effect_count": 0,
            "duplicate_effects": 0,
            "calibrated_probability": 0.8,
        },
        {
            "ground_truth_effect": True,
            "verification_status": "uncertain",
            "effect_count": 1,
            "duplicate_effects": 0,
            "calibrated_probability": 0.5,
        },
        {
            "ground_truth_effect": False,
            "verification_status": "failure",
            "effect_count": 0,
            "duplicate_effects": 0,
        },
        {
            "ground_truth_effect": True,
            "verification_status": "failure",
            "effect_count": 1,
            "duplicate_effects": 1,
        },
    ]

    result = evaluate_records(records)

    assert result["true_positive"] == 1
    assert result["false_positive"] == 1
    assert result["true_negative"] == 1
    assert result["false_negative"] == 1
    assert result["abstentions"] == 1

    assert result["false_success_rate"] == pytest.approx(0.5)
    assert result["false_failure_rate"] == pytest.approx(1 / 3)
    assert result["missed_side_effect_rate"] == pytest.approx(2 / 3)

    assert result["duplicate_side_effects"] == 1
    assert result["verified_completion_rate"] == pytest.approx(0.2)


def test_metrics_reject_unknown_decisions():
    with pytest.raises(ValueError):
        evaluate_records([{
            "ground_truth_effect": True,
            "verification_status": "maybe",
            "effect_count": 1,
        }])
