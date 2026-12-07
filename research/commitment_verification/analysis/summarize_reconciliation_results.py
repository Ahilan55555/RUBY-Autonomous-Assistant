"""Create a compact, baseline-relative summary of reconciliation results.

This utility only summarizes aggregate metrics. It does not refit models,
change decisions, inspect evaluator-only rows, or upgrade exploratory results
to confirmatory evidence.
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS = {
    "q", "estimator", "probability_variant", "reconciliation_profile", "policy",
    "query_availability_rate", "found_rate", "not_found_rate", "indeterminate_rate",
    "retry_authorized_by_protocol_rate", "evidence_conflict_rate", "accept_rate",
    "retry_rate", "abstention_rate", "task_completion_rate", "duplicate_action_rate",
    "unnecessary_retry_rate_per_action", "false_success_rate_among_accepts",
    "mean_realized_cost", "mean_model_expected_decision_cost",
}

METRIC_COLUMNS = (
    "query_availability_rate", "found_rate", "not_found_rate", "indeterminate_rate",
    "retry_authorized_by_protocol_rate", "evidence_conflict_rate", "accept_rate",
    "retry_rate", "abstention_rate", "task_completion_rate", "duplicate_action_rate",
    "unnecessary_retry_rate_per_action", "false_success_rate_among_accepts",
    "mean_realized_cost", "mean_model_expected_decision_cost",
)


def _number(row: dict[str, str], key: str) -> float | None:
    raw = row.get(key, "")
    if raw is None or raw.strip() == "":
        return None
    value = float(raw)
    if not math.isfinite(value):
        return None
    return value


def _fmt(value: float | None) -> str:
    return "NA" if value is None else f"{value:.4f}"


def _pct(value: float | None) -> str:
    return "NA" if value is None else f"{value * 100:.2f}%"


def summarize(input_dir: Path, output_dir: Path) -> dict[str, Any]:
    metrics_path = input_dir / "reconciliation_metrics.csv"
    report_path = input_dir / "reconciliation_report.json"
    manifest_path = input_dir / "run_manifest.json"
    for path in (metrics_path, report_path, manifest_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required result file not found: {path}")

    with metrics_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or [])
        missing = sorted(REQUIRED_COLUMNS - columns)
        if missing:
            raise ValueError(f"Metrics CSV is missing required columns: {missing}")
        rows = list(reader)

    if not rows:
        raise ValueError("Metrics CSV contains no result rows")

    baseline_index: dict[tuple[str, str, str], dict[str, str]] = {}
    for row in rows:
        if row["reconciliation_profile"] == "no_reconciliation_baseline":
            key = (row["q"], row["estimator"], row["probability_variant"])
            if key in baseline_index:
                raise ValueError(f"Duplicate baseline row for {key}")
            baseline_index[key] = row

    output_rows: list[dict[str, Any]] = []
    for row in rows:
        key = (row["q"], row["estimator"], row["probability_variant"])
        baseline = baseline_index.get(key)
        if baseline is None:
            raise ValueError(f"No matching no-reconciliation baseline for {key}")

        record: dict[str, Any] = {
            "q": _number(row, "q"),
            "estimator": row["estimator"],
            "probability_variant": row["probability_variant"],
            "reconciliation_profile": row["reconciliation_profile"],
            "policy": row["policy"],
        }
        for column in METRIC_COLUMNS:
            record[column] = _number(row, column)

        for metric in ("task_completion_rate", "duplicate_action_rate", "mean_realized_cost"):
            current = _number(row, metric)
            base = _number(baseline, metric)
            record[f"delta_vs_no_reconciliation_{metric}"] = (
                None if current is None or base is None else current - base
            )
        output_rows.append(record)

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "reconciliation_summary.csv"
    fields = list(output_rows[0].keys())
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output_rows)

    profile_rows = [r for r in output_rows if r["reconciliation_profile"] != "no_reconciliation_baseline"]
    md = [
        "# Reconciliation Experiment Summary",
        "",
        "> **Status: exploratory only.** These aggregates originate from the previously inspected Dataset v2 test split. They are not confirmatory evidence.",
        "",
        f"Source: `{input_dir}`  ",
        f"Aggregate metric rows: {len(rows)}  ",
        f"Reconciliation-profile rows: {len(profile_rows)}",
        "",
        "## Results",
        "",
        "Rates are shown as percentages. Cost values are normalized units.",
        "",
        "| q | Estimator | Variant | Profile | Query available | Retry permission | Accept | Recover | Abstain | Completion | Duplicates | Mean cost | Δ completion | Δ duplicates | Δ cost |",
        "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in output_rows:
        md.append(
            "| {q} | {est} | {var} | {profile} | {avail} | {permit} | {accept} | {recover} | {abstain} | {completion} | {dups} | {cost} | {dc} | {dd} | {dco} |".format(
                q=_fmt(r["q"]), est=r["estimator"], var=r["probability_variant"],
                profile=r["reconciliation_profile"],
                avail=_pct(r["query_availability_rate"]),
                permit=_pct(r["retry_authorized_by_protocol_rate"]),
                accept=_pct(r["accept_rate"]), recover=_pct(r["retry_rate"]),
                abstain=_pct(r["abstention_rate"]), completion=_pct(r["task_completion_rate"]),
                dups=_pct(r["duplicate_action_rate"]), cost=_fmt(r["mean_realized_cost"]),
                dc=_pct(r["delta_vs_no_reconciliation_task_completion_rate"]),
                dd=_pct(r["delta_vs_no_reconciliation_duplicate_action_rate"]),
                dco=_fmt(r["delta_vs_no_reconciliation_mean_realized_cost"]),
            )
        )

    md.extend([
        "",
        "## Interpretation safeguards",
        "",
        "- A positive completion delta is not sufficient by itself; inspect duplicate rate and realized cost alongside it.",
        "- `retry_authorized_by_protocol_rate` is the observed fraction of actions with a NOT_FOUND status under a protocol that permits retry; it is not the fraction of protocols configured as safe.",
        "- The injected-fault profile deliberately violates the zero-false-negative assumption of an otherwise authoritative contract.",
        "- These are aggregate simulator outputs under assumed query availability, sensor error rates, and recovery success probabilities. They are not measured real-service characteristics.",
        "- Do not use `reconciliation_evaluator_only.csv` as an estimator input. It contains evaluator-side truth and simulated reconciliation outcomes.",
        "- No confidence intervals are computed by this script. Confirmatory work needs fresh seeds and paired uncertainty estimates.",
        "",
    ])
    md_path = output_dir / "reconciliation_summary.md"
    md_path.write_text("\n".join(md), encoding="utf-8")

    return {
        "input_dir": str(input_dir),
        "aggregate_rows": len(rows),
        "summary_rows": len(output_rows),
        "csv": str(csv_path),
        "markdown": str(md_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Reconciliation experiment output directory")
    parser.add_argument("--output", type=Path, default=None, help="Summary output directory; defaults to INPUT/summary")
    args = parser.parse_args()
    output_dir = args.output or (args.input / "summary")
    print(summarize(args.input, output_dir))


if __name__ == "__main__":
    main()
