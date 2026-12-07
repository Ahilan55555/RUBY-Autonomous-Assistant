import pandas as pd
import pytest

from research.commitment_verification.analysis.summarize_reconciliation_miscalibration import summarize


def _write_metrics(path):
    pd.DataFrame([
        {
            "actual_false_negative_rate_configured": 0.01,
            "assumed_false_negative_rate": 0.0,
            "miscalibration_direction": "underestimated",
            "q": 1.0,
            "estimator": estimator,
            "probability_variant": "raw",
            "task_completion_rate": 0.9,
            "duplicate_action_rate": 0.01,
            "false_success_rate_among_accepts": 0.02,
            "abstention_rate": 0.05,
            "mean_realized_cost": 1.2,
            "post_reconciliation_brier_score": 0.08,
            "false_not_found_rate_among_available_committed": 0.01,
            "recover_after_false_not_found_rate_given_false_not_found": 0.5,
        }
        for estimator in ("global_lr", "soft_mixture")
    ]).to_csv(path, index=False)


def test_summary_creates_csv_and_markdown(tmp_path):
    _write_metrics(tmp_path / "reconciliation_miscalibration_metrics.csv")
    result = summarize(tmp_path)
    assert result["sensitivity_rows"] == 2
    assert (tmp_path / "summary/reconciliation_miscalibration_summary.csv").is_file()
    assert (tmp_path / "summary/reconciliation_miscalibration_direction_summary.csv").is_file()
    assert (tmp_path / "summary/reconciliation_miscalibration_summary.md").is_file()


def test_summary_rejects_missing_metrics_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        summarize(tmp_path)


def test_summary_rejects_missing_columns(tmp_path):
    pd.DataFrame([{"q": 1.0}]).to_csv(
        tmp_path / "reconciliation_miscalibration_metrics.csv", index=False
    )
    with pytest.raises(ValueError, match="missing columns"):
        summarize(tmp_path)
