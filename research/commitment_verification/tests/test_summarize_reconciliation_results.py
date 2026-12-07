import csv
import json
from pathlib import Path

import pytest

from research.commitment_verification.analysis.summarize_reconciliation_results import summarize


FIELDS = [
    "q", "estimator", "probability_variant", "reconciliation_profile", "policy",
    "query_availability_rate", "found_rate", "not_found_rate", "indeterminate_rate",
    "retry_authorized_by_protocol_rate", "evidence_conflict_rate", "accept_rate",
    "retry_rate", "abstention_rate", "task_completion_rate", "duplicate_action_rate",
    "unnecessary_retry_rate_per_action", "false_success_rate_among_accepts",
    "mean_realized_cost", "mean_model_expected_decision_cost",
]


def _make_results(root: Path):
    root.mkdir()
    (root / "reconciliation_report.json").write_text(json.dumps({"status": "exploratory"}))
    (root / "run_manifest.json").write_text(json.dumps({"status": "exploratory"}))
    records = []
    common = {
        "q": "0.75", "estimator": "soft_mixture", "probability_variant": "raw",
        "policy": "reconcile_then_cost_sensitive_decision", "query_availability_rate": "0.98",
        "found_rate": "0.49", "not_found_rate": "0.49", "indeterminate_rate": "0.02",
        "retry_authorized_by_protocol_rate": "0.49", "evidence_conflict_rate": "0.0",
        "accept_rate": "0.5", "retry_rate": "0.3", "abstention_rate": "0.2",
        "task_completion_rate": "0.7", "duplicate_action_rate": "0.01",
        "unnecessary_retry_rate_per_action": "0.01", "false_success_rate_among_accepts": "0.02",
        "mean_realized_cost": "4.1", "mean_model_expected_decision_cost": "4.0",
    }
    baseline = dict(common)
    baseline.update({"reconciliation_profile": "no_reconciliation_baseline", "policy": "safety_gated_without_reconciliation",
                     "query_availability_rate": "0.0", "found_rate": "0.0", "not_found_rate": "0.0",
                     "indeterminate_rate": "1.0", "retry_authorized_by_protocol_rate": "0.0",
                     "accept_rate": "0.4", "retry_rate": "0.0", "abstention_rate": "0.6",
                     "task_completion_rate": "0.5", "duplicate_action_rate": "0.0", "mean_realized_cost": "5.0"})
    records.append(baseline)
    records.append(dict(common, reconciliation_profile="authoritative_exact"))
    with (root / "reconciliation_metrics.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def test_summary_writes_csv_and_markdown_with_deltas(tmp_path):
    source = tmp_path / "source"
    output = tmp_path / "summary"
    _make_results(source)
    result = summarize(source, output)
    assert result["aggregate_rows"] == 2
    assert (output / "reconciliation_summary.csv").is_file()
    md = (output / "reconciliation_summary.md").read_text()
    assert "exploratory only" in md
    assert "20.00%" in md  # +0.20 completion vs baseline
    assert "1.00%" in md  # +0.01 duplicates vs baseline


def test_missing_input_file_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        summarize(tmp_path / "missing", tmp_path / "out")


def test_missing_required_column_fails(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "reconciliation_report.json").write_text("{}")
    (source / "run_manifest.json").write_text("{}")
    (source / "reconciliation_metrics.csv").write_text("q,estimator\n0.75,lr\n")
    with pytest.raises(ValueError, match="missing required columns"):
        summarize(source, tmp_path / "out")


def test_missing_matching_baseline_fails(tmp_path):
    source = tmp_path / "source"
    _make_results(source)
    path = source / "reconciliation_metrics.csv"
    rows = list(csv.DictReader(path.open()))
    rows = [r for r in rows if r["reconciliation_profile"] != "no_reconciliation_baseline"]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError, match="No matching no-reconciliation baseline"):
        summarize(source, tmp_path / "out")
