"""Summarize the reconciliation reliability-miscalibration grid."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

REQUIRED = {
    "actual_false_negative_rate_configured",
    "assumed_false_negative_rate",
    "miscalibration_direction",
    "q",
    "estimator",
    "probability_variant",
    "task_completion_rate",
    "duplicate_action_rate",
    "false_success_rate_among_accepts",
    "abstention_rate",
    "mean_realized_cost",
    "post_reconciliation_brier_score",
    "false_not_found_rate_among_available_committed",
    "recover_after_false_not_found_rate_given_false_not_found",
}


def _pct(value: object) -> str:
    if pd.isna(value):
        return "NA"
    return f"{float(value) * 100:.2f}%"


def _num(value: object) -> str:
    if pd.isna(value):
        return "NA"
    return f"{float(value):.4f}"


def _markdown_table(frame: pd.DataFrame, columns: list[str]) -> str:
    if frame.empty:
        return "_No rows._"
    rows = [[str(value) for value in columns]]
    for _, row in frame.iterrows():
        rows.append([str(row[column]) for column in columns])
    widths = [max(len(row[index]) for row in rows) for index in range(len(columns))]
    lines = []
    for row_index, row in enumerate(rows):
        lines.append("| " + " | ".join(value.ljust(widths[i]) for i, value in enumerate(row)) + " |")
        if row_index == 0:
            lines.append("| " + " | ".join("-" * width for width in widths) + " |")
    return "\n".join(lines)


def summarize(input_dir: Path) -> dict[str, object]:
    metric_path = input_dir / "reconciliation_miscalibration_metrics.csv"
    if not metric_path.is_file():
        raise FileNotFoundError(metric_path)
    metrics = pd.read_csv(metric_path)
    missing = REQUIRED.difference(metrics.columns)
    if missing:
        raise ValueError(f"Metrics file is missing columns: {sorted(missing)}")

    sensitivity = metrics.loc[
        metrics["miscalibration_direction"].isin(
            ["underestimated", "matched", "overestimated"]
        )
    ].copy()
    if sensitivity.empty:
        raise ValueError("No miscalibration grid rows found")

    direction = (
        sensitivity.groupby(
            ["q", "estimator", "probability_variant", "miscalibration_direction"],
            dropna=False,
        )
        .agg(
            cells=("actual_false_negative_rate_configured", "size"),
            mean_actual_fnr=("actual_false_negative_rate_configured", "mean"),
            mean_assumed_fnr=("assumed_false_negative_rate", "mean"),
            mean_completion=("task_completion_rate", "mean"),
            mean_duplicates=("duplicate_action_rate", "mean"),
            mean_false_success_accept_rate=("false_success_rate_among_accepts", "mean"),
            mean_abstention=("abstention_rate", "mean"),
            mean_realized_cost=("mean_realized_cost", "mean"),
            mean_posterior_brier=("post_reconciliation_brier_score", "mean"),
            mean_recovery_after_false_not_found=(
                "recover_after_false_not_found_rate_given_false_not_found", "mean"
            ),
        )
        .reset_index()
    )

    output_dir = input_dir / "summary"
    output_dir.mkdir(parents=True, exist_ok=True)
    full_csv = output_dir / "reconciliation_miscalibration_summary.csv"
    direction_csv = output_dir / "reconciliation_miscalibration_direction_summary.csv"
    sensitivity.to_csv(full_csv, index=False)
    direction.to_csv(direction_csv, index=False)

    q_values = sorted(float(value) for value in sensitivity["q"].dropna().unique())
    display_q = 1.0 if any(abs(value - 1.0) < 1e-12 for value in q_values) else q_values[-1]
    matrix = sensitivity.loc[
        (sensitivity["q"].astype(float) == display_q)
        & (sensitivity["probability_variant"] == "raw")
        & (sensitivity["estimator"].isin(["global_lr", "soft_mixture"]))
    ].copy()
    if matrix.empty:
        matrix_display = pd.DataFrame()
    else:
        g = matrix.loc[matrix["estimator"] == "global_lr", [
            "actual_false_negative_rate_configured", "assumed_false_negative_rate",
            "miscalibration_direction", "duplicate_action_rate", "task_completion_rate",
            "mean_realized_cost", "abstention_rate",
        ]].rename(columns={
            "duplicate_action_rate": "global_dup",
            "task_completion_rate": "global_completion",
            "mean_realized_cost": "global_cost",
            "abstention_rate": "global_abstention",
        })
        s = matrix.loc[matrix["estimator"] == "soft_mixture", [
            "actual_false_negative_rate_configured", "assumed_false_negative_rate",
            "duplicate_action_rate", "task_completion_rate", "mean_realized_cost", "abstention_rate",
        ]].rename(columns={
            "duplicate_action_rate": "soft_dup",
            "task_completion_rate": "soft_completion",
            "mean_realized_cost": "soft_cost",
            "abstention_rate": "soft_abstention",
        })
        matrix_display = g.merge(
            s, on=["actual_false_negative_rate_configured", "assumed_false_negative_rate"],
            how="inner",
        ).sort_values(["actual_false_negative_rate_configured", "assumed_false_negative_rate"])

    markdown_lines = [
        "# Reconciliation Reliability Miscalibration Summary",
        "",
        "> **Status: exploratory only.** This run uses the previously inspected Dataset v2 test split. It is not confirmatory evidence.",
        "",
        f"Input: `{input_dir}`  ",
        f"Sensitivity grid rows: {len(sensitivity)}  ",
        f"Displayed decision-matrix recovery probability: q = {display_q:.2f}",
        "",
        "## Interpretation",
        "",
        "- `underestimated`: the policy was told a lower false-NOT_FOUND rate than the simulator actually used.",
        "- `matched`: the policy's assumed rate equals the simulator's actual rate (oracle-informed diagonal).",
        "- `overestimated`: the policy was told a higher rate than the simulator actually used.",
        "- The actual rate is evaluator-only. The policy receives only the assumed rate.",
        "- Query availability and false-positive rate remain fixed and known in this experiment.",
        "",
        "## Mean outcomes by miscalibration direction",
        "",
    ]
    direction_view = direction.copy()
    for column in ("mean_actual_fnr", "mean_assumed_fnr", "mean_completion", "mean_duplicates", "mean_false_success_accept_rate", "mean_abstention", "mean_recovery_after_false_not_found"):
        direction_view[column] = direction_view[column].map(_pct)
    for column in ("mean_realized_cost", "mean_posterior_brier"):
        direction_view[column] = direction_view[column].map(_num)
    direction_columns = [
        "q", "estimator", "probability_variant", "miscalibration_direction", "cells",
        "mean_actual_fnr", "mean_assumed_fnr", "mean_completion", "mean_duplicates",
        "mean_false_success_accept_rate", "mean_abstention", "mean_realized_cost", "mean_posterior_brier",
        "mean_recovery_after_false_not_found",
    ]
    markdown_lines.append(_markdown_table(direction_view[direction_columns], direction_columns))
    markdown_lines.extend([
        "",
        f"## Raw-estimator grid at q = {display_q:.2f}",
        "",
        "Rates are displayed as percentages. Duplicate and completion metrics are paired across the two estimators.",
        "",
    ])
    if matrix_display.empty:
        markdown_lines.append("_No raw estimator matrix available._")
    else:
        view = matrix_display.copy()
        view["actual"] = view["actual_false_negative_rate_configured"].map(_pct)
        view["assumed"] = view["assumed_false_negative_rate"].map(_pct)
        for name in ("global_dup", "soft_dup", "global_completion", "soft_completion", "global_abstention", "soft_abstention"):
            view[name] = view[name].map(_pct)
        for name in ("global_cost", "soft_cost"):
            view[name] = view[name].map(_num)
        view["direction"] = view["miscalibration_direction"]
        columns = [
            "actual", "assumed", "direction", "global_dup", "soft_dup",
            "global_completion", "soft_completion", "global_abstention", "soft_abstention",
            "global_cost", "soft_cost",
        ]
        markdown_lines.append(_markdown_table(view[columns], columns))
    markdown_lines.extend([
        "",
        "## Research safeguards",
        "",
        "1. The diagonal is an oracle-informed reference, not evidence that a deployed agent knows the service's true error rate.",
        "2. Lower duplicate rates can be achieved by abstaining or falsely accepting; always interpret duplicates alongside completion, false-success accepts, abstention, and realized cost.",
        "3. Overestimating the FNR can suppress duplicate recovery but may also weaken a correct NOT_FOUND signal and cause a false-success ACCEPT when the action actually did not commit.",
        "3. A false NOT_FOUND is not itself a duplicate. A duplicate occurs only when the policy selects recovery and the simulated recovery succeeds after the original action committed.",
        "4. The same synthetic test split has been reused during development. Confirmatory analysis requires fresh datasets, frozen models/policies, and paired bootstrap confidence intervals.",
        "5. This experiment miscalibrates only false-negative-rate knowledge. Query availability and false-positive rates remain known, so the experiment does not model every source of service uncertainty.",
        "",
        f"Full grid CSV: `{full_csv.name}`  ",
        f"Direction aggregate CSV: `{direction_csv.name}`",
        "",
    ])
    markdown_path = output_dir / "reconciliation_miscalibration_summary.md"
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "input_dir": str(input_dir),
        "sensitivity_rows": len(sensitivity),
        "direction_rows": len(direction),
        "display_q": display_q,
        "csv": str(full_csv),
        "direction_csv": str(direction_csv),
        "markdown": str(markdown_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    print(summarize(args.input))


if __name__ == "__main__":
    main()
