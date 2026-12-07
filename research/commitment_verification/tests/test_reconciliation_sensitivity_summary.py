import json
from pathlib import Path

import pytest

from research.commitment_verification.analysis.summarize_reconciliation_sensitivity import summarize


def test_summary_rejects_missing_input(tmp_path):
    with pytest.raises(FileNotFoundError):
        summarize(tmp_path, tmp_path / "summary")


def test_summary_rejects_confirmatory_status_label(tmp_path):
    (tmp_path / "reconciliation_sensitivity_metrics.csv").write_text("q\n0.5\n")
    (tmp_path / "reconciliation_sensitivity_report.json").write_text(
        json.dumps({"status": "confirmatory"})
    )
    (tmp_path / "run_manifest.json").write_text(
        json.dumps({"status": "exploratory_development_evaluation"})
    )
    with pytest.raises(ValueError, match="exploratory"):
        summarize(tmp_path, tmp_path / "summary")
