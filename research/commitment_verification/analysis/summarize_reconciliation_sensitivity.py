"""Build baseline-relative summaries for reconciliation false-NOT_FOUND sweeps.

This utility reads aggregate metrics/report/manifest only. It never reads the
evaluator-only CSV, refits estimators, or upgrades exploratory results to
confirmatory evidence.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any

REQUIRED = {
    "false_negative_rate_configured", "q", "estimator", "probability_variant",
    "reconciliation_profile", "query_availability_rate", "found_rate",
    "not_found_rate", "indeterminate_rate", "retry_authorized_by_protocol_rate",
    "false_not_found_count", "false_not_found_rate_per_committed_action",
    "false_not_found_rate_among_available_committed", "false_not_found_share_of_not_found",
    "recover_after_false_not_found_count", "recover_after_false_not_found_rate_per_action",
    "recover_after_false_not_found_rate_given_false_not_found",
    "duplicate_from_false_not_found_count", "task_completion_rate", "duplicate_action_rate",
    "retry_rate", "abstention_rate", "mean_realized_cost",
}

METRICS = (
    "query_availability_rate", "found_rate", "not_found_rate", "indeterminate_rate",
    "retry_authorized_by_protocol_rate", "false_not_found_count",
    "false_not_found_rate_per_committed_action",
    "false_not_found_rate_among_available_committed",
    "false_not_found_share_of_not_found", "recover_after_false_not_found_count",
    "recover_after_false_not_found_rate_per_action",
    "recover_after_false_not_found_rate_given_false_not_found",
    "duplicate_from_false_not_found_count", "retry_rate", "abstention_rate",
    "task_completion_rate", "duplicate_action_rate", "mean_realized_cost",
)


def _num(row: dict[str, str], key: str) -> float | None:
    raw = row.get(key, "")
    if raw is None or raw.strip() == "":
        return None
    value = float(raw)
    return value if math.isfinite(value) else None


def _fmt(value: float | None, digits: int = 3) -> str:
    return "NA" if value is None else f"{value:.{digits}f}"


def _pct(value: float | None) -> str:
    return "NA" if value is None else f"{value * 100:.2f}%"


def summarize(input_dir: Path, output_dir: Path) -> dict[str, Any]:
    metrics_path = input_dir / "reconciliation_sensitivity_metrics.csv"
    report_path = input_dir / "reconciliation_sensitivity_report.json"
    manifest_path = input_dir / "run_manifest.json"
    for path in (metrics_path, report_path, manifest_path):
        if not path.is_file():
            raise FileNotFoundError(path)

    report = json.loads(report_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if report.get("status") != "exploratory_development_evaluation":
        raise ValueError("Expected an explicitly exploratory report")
    if manifest.get("status") != "exploratory_development_evaluation":
        raise ValueError("Expected an explicitly exploratory manifest")

    with metrics_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = sorted(REQUIRED - set(reader.fieldnames or []))
        if missing:
            raise ValueError(f"Metrics CSV missing columns: {missing}")
        source_rows = list(reader)
    if not source_rows:
        raise ValueError("Metrics CSV contains no rows")

    baselines: dict[tuple[str, str, str], dict[str, str]] = {}
    for row in source_rows:
        if row["reconciliation_profile"] == "no_reconciliation_baseline":
            key = (row["q"], row["estimator"], row["probability_variant"])
            if key in baselines:
                raise ValueError(f"Duplicate baseline row: {key}")
            baselines[key] = row

    summary_rows: list[dict[str, Any]] = []
    for row in source_rows:
        key = (row["q"], row["estimator"], row["probability_variant"])
        baseline = baselines.get(key)
        if baseline is None:
            raise ValueError(f"Missing baseline for {key}")
        record: dict[str, Any] = {
            "false_negative_rate_configured": _num(row, "false_negative_rate_configured"),
            "q": _num(row, "q"),
            "estimator": row["estimator"],
            "probability_variant": row["probability_variant"],
            "reconciliation_profile": row["reconciliation_profile"],
        }
        for metric in METRICS:
            record[metric] = _num(row, metric)
        for metric in ("task_completion_rate", "duplicate_action_rate", "mean_realized_cost"):
            current = _num(row, metric)
            base = _num(baseline, metric)
            record[f"delta_vs_no_reconciliation_{metric}"] = (
                None if current is None or base is None else current - base
            )
        summary_rows.append(record)

    summary_rows.sort(key=lambda row: (
        -1.0 if row["false_negative_rate_configured"] is None else row["false_negative_rate_configured"],
        row["q"], row["estimator"], row["probability_variant"],
    ))
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "reconciliation_sensitivity_summary.csv"
    fields = list(summary_rows[0])
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary_rows)

    # Raw probability estimates are the principal view; calibrated variants
    # remain available in the complete CSV for secondary inspection.
    display_rows = [
        row for row in summary_rows
        if row["false_negative_rate_configured"] is not None
        and row["probability_variant"] == "raw"
    ]
    md = [
        "# Reconciliation Reliability Sensitivity Summary",
        "",
        "> **Exploratory only.** This analysis reuses the previously inspected Dataset v2 test split and is not confirmatory evidence.",
        "",
        f"Dataset: `{manifest.get('dataset_directory_argument', 'unknown')}`  ",
        f"Seed: `{manifest.get('seed')}`  ",
        f"Aggregate rows including baselines: {len(source_rows)}  ",
        f"Sensitivity rows (raw estimators shown below): {len(display_rows)}",
        "",
        "The configured false-negative rate is conditional on an available query. Query availability and the false-positive rate are fixed across the sweep. A false NOT_FOUND is counted separately from a duplicate: duplication occurs only when the policy selects recovery and that recovery succeeds after the original action had committed.",
        "",
        "## Raw estimator results",
        "",
        "| FNR | q | Estimator | Query avail. | Recover | Abstain | Completion | Duplicate | False NOT_FOUND / available committed | Recover after false NOT_FOUND / false NOT_FOUND | Duplicate from false NOT_FOUND | Mean cost | Δ completion | Δ duplicates | Δ cost |",
        "|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in display_rows:
        md.append(
            "| {fnr} | {q} | {est} | {avail} | {rec} | {abs} | {comp} | {dup} | {fnr_obs} | {rec_fn} | {dup_fn} | {cost} | {dc} | {dd} | {dco} |".format(
                fnr=_pct(r["false_negative_rate_configured"]),
                q=_fmt(r["q"], 2), est=r["estimator"],
                avail=_pct(r["query_availability_rate"]),
                rec=_pct(r["retry_rate"]), abs=_pct(r["abstention_rate"]),
                comp=_pct(r["task_completion_rate"]), dup=_pct(r["duplicate_action_rate"]),
                fnr_obs=_pct(r["false_not_found_rate_among_available_committed"]),
                rec_fn=_pct(r["recover_after_false_not_found_rate_given_false_not_found"]),
                dup_fn=_fmt(r["duplicate_from_false_not_found_count"], 0),
                cost=_fmt(r["mean_realized_cost"], 4),
                dc=_pct(r["delta_vs_no_reconciliation_task_completion_rate"]),
                dd=_pct(r["delta_vs_no_reconciliation_duplicate_action_rate"]),
                dco=_fmt(r["delta_vs_no_reconciliation_mean_realized_cost"], 4),
            )
        )

    md.extend([
        "",
        "## Interpretation safeguards",
        "",
        "- `false_not_found_rate_among_available_committed` is the observed fraction of available queries for actually committed actions that returned NOT_FOUND; it should approach the configured false-negative rate, subject to finite-sample randomness.",
        "- `recover_after_false_not_found_rate_given_false_not_found` measures the fraction of false NOT_FOUND events that the decision policy actually converts into a recovery decision.",
        "- `duplicate_from_false_not_found_count` is the realized number of duplicate actions caused by those recovery decisions succeeding after an original commit.",
        "- The Bayesian update is supplied the configured sensor error rate. This is an informed-sensor analysis; unknown or misestimated error rates require a separate robustness experiment.",
        "- The protocol remains marked authoritative while non-zero false negatives are injected. Those cells intentionally violate the ideal zero-false-negative contract and are fault-injection stress tests, not valid exact-authority guarantees.",
        "- Query availability is fixed and the false-positive rate defaults to zero to isolate the false-NOT_FOUND pathway.",
        "- The complete CSV includes raw and Platt-calibrated variants. Evaluator-only outputs are not read by this summarizer and must not be used as estimator inputs.",
        "- No confidence intervals are calculated. Confirmatory evaluation requires fresh independent datasets, frozen policies, and paired uncertainty estimates.",
        "",
    ])
    markdown_path = output_dir / "reconciliation_sensitivity_summary.md"
    markdown_path.write_text("\n".join(md), encoding="utf-8")
    return {
        "input_dir": str(input_dir),
        "source_rows": len(source_rows),
        "summary_rows": len(summary_rows),
        "markdown_display_rows": len(display_rows),
        "csv": str(csv_path),
        "markdown": str(markdown_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    result = summarize(args.input, args.output or args.input / "summary")
    print(result)


if __name__ == "__main__":
    main()
