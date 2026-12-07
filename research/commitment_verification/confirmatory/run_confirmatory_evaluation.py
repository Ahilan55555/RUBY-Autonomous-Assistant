"""Run the preregistered ten-seed confirmatory evaluation.

This is an orchestration/analysis layer over the frozen reconciliation
miscalibration runner. It does not modify the dataset generator, estimator,
calibrator, policy, cost profile, or per-action simulation logic.

The evaluator-only prediction files remain inside the private output tree.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from dataclasses import asdict
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import average_precision_score, roc_auc_score

from research.commitment_verification.confirmatory.audit_confirmatory_datasets import (
    audit_bundle,
)
from research.commitment_verification.confirmatory.prepare_confirmatory_datasets import (
    CODE_PATHS,
    PROTOCOL_PATH,
    REGISTRY_PATH,
    load_registry,
    sha256_file,
)
from research.commitment_verification.experiments.run_reconciliation_miscalibration import (
    run_experiment as run_frozen_miscalibration_experiment,
)
from research.commitment_verification.policy.cost_model import DEFAULT_COST_PROFILE

PROTOCOL_ID = "calibrated_post_action_verification_confirmatory_v1"
EXPERIMENT_ID = "confirmatory_commitment_and_reconciliation_evaluation_v1"
PREDICTION_COLUMNS = {
    "global_lr_raw": "p_global_lr_raw",
    "global_lr_platt": "p_global_lr_platt",
    "soft_mixture_raw": "p_soft_mixture_raw",
    "soft_mixture_platt": "p_soft_mixture_platt",
}
PREDICTION_METRICS = (
    "brier_score",
    "log_loss",
    "roc_auc",
    "average_precision",
    "ece_10_bins",
)
POLICY_PRIMARY_METRICS = (
    "mean_realized_cost",
    "duplicate_action_rate",
    "task_completion_rate",
)
POLICY_SECONDARY_METRICS = (
    "false_success_rate_among_accepts",
    "abstention_rate",
    "accept_rate",
    "retry_rate",
    "recovery_success_rate_given_initial_noncommit",
    "mean_model_expected_decision_cost",
)


def _git_state(repo_root: Path) -> tuple[str, str]:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo_root, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo_root, check=True,
        capture_output=True, text=True,
    ).stdout
    return commit, status


def _sha256_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_write(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def expected_cost_parameters(registry: dict[str, Any]) -> dict[str, Any]:
    return registry["confirmatory_parameters"]


def expected_bootstrap_parameters(registry: dict[str, Any]) -> dict[str, int]:
    """Read bootstrap settings from their registered top-level locations."""
    try:
        replicates = int(registry["bootstrap_replicates"])
        seed = int(registry["bootstrap_seed"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            "Confirmatory registry must define top-level bootstrap_replicates "
            "and bootstrap_seed values"
        ) from exc
    if replicates <= 0 or seed < 0:
        raise ValueError("Bootstrap replicates must be positive and bootstrap seed non-negative")
    return {"bootstrap_replicates": replicates, "bootstrap_seed": seed}


def _ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0.0, 1.0, bins + 1)
    # Include p=1 in the final bin.
    bin_ids = np.minimum(np.digitize(p, edges[1:-1], right=False), bins - 1)
    total = len(y)
    result = 0.0
    for bin_id in range(bins):
        mask = bin_ids == bin_id
        if np.any(mask):
            result += (mask.sum() / total) * abs(float(y[mask].mean()) - float(p[mask].mean()))
    return float(result)


def prediction_metrics(y: Iterable[int], p: Iterable[float], *, bins: int = 10) -> dict[str, float]:
    labels = np.asarray(list(y), dtype=int)
    probabilities = np.asarray(list(p), dtype=float)
    if labels.ndim != 1 or probabilities.ndim != 1 or len(labels) != len(probabilities) or not len(labels):
        raise ValueError("labels and probabilities must be non-empty, one-dimensional, and aligned")
    if not set(np.unique(labels)).issubset({0, 1}):
        raise ValueError("labels must be binary")
    if not np.isfinite(probabilities).all() or np.any((probabilities < 0) | (probabilities > 1)):
        raise ValueError("probabilities must be finite and in [0, 1]")
    clipped = np.clip(probabilities, 1e-12, 1.0 - 1e-12)
    return {
        "brier_score": float(np.mean((probabilities - labels) ** 2)),
        "log_loss": float(-np.mean(labels * np.log(clipped) + (1 - labels) * np.log(1 - clipped))),
        "roc_auc": float(roc_auc_score(labels, probabilities)),
        "average_precision": float(average_precision_score(labels, probabilities)),
        "ece_10_bins": _ece(labels, probabilities, bins=bins),
    }


def _normalise_subrun_metadata(seed_output: Path, *, base_seed: int, runner_seed: int) -> None:
    """Correct the frozen sub-runner's development-only status labels.

    Only descriptive metadata is changed. The estimator predictions, policy
    decisions, metrics, and simulation outputs are not changed.
    """
    report_path = seed_output / "reconciliation_miscalibration_report.json"
    manifest_path = seed_output / "run_manifest.json"
    report = _sha256_json(report_path)
    manifest = _sha256_json(manifest_path)

    report["source_runner_declared_status"] = report.get("status")
    report["status"] = "confirmatory_evaluation"
    report["confirmatory_protocol_id"] = PROTOCOL_ID
    report["dataset_base_seed"] = int(base_seed)
    report["runner_seed"] = int(runner_seed)
    report["limitations"] = [
        item for item in report.get("limitations", [])
        if "Previously inspected Dataset v2 test split" not in str(item)
    ]
    report["limitations"].append(
        "The test split is a fresh preregistered synthetic replicate. "
        "Ten seeds quantify variability under this generator, not real-world external validity."
    )
    report["confirmatory_metadata_note"] = (
        "The wrapped frozen runner originally labels every invocation exploratory. "
        "This wrapper changes status/provenance text only; it does not alter numerical outputs."
    )

    manifest["source_runner_declared_status"] = manifest.get("status")
    manifest["status"] = "confirmatory_evaluation"
    manifest["confirmatory_protocol_id"] = PROTOCOL_ID
    manifest["dataset_base_seed"] = int(base_seed)
    manifest["runner_seed"] = int(runner_seed)
    manifest["test_split_usage"] = (
        "Fresh preregistered independent test split; evaluated once by the frozen runner."
    )
    manifest["confirmatory_metadata_note"] = report["confirmatory_metadata_note"]

    _json_write(report_path, report)
    _json_write(manifest_path, manifest)


def _holm_adjust(p_values: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, returned in the original order."""
    if not p_values:
        return []
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [1.0] * m
    running = 0.0
    for rank, original_index in enumerate(order):
        candidate = min(1.0, (m - rank) * float(p_values[original_index]))
        running = max(running, candidate)
        adjusted[original_index] = running
    return adjusted


def _paired_inference(
    differences: Iterable[float],
    *,
    bootstrap_indices: np.ndarray,
) -> dict[str, float | int]:
    values = np.asarray(list(differences), dtype=float)
    if values.ndim != 1 or len(values) != bootstrap_indices.shape[1] or not np.isfinite(values).all():
        raise ValueError("paired differences must be finite and contain one value per registered seed")
    n = len(values)
    mean = float(values.mean())
    sd = float(values.std(ddof=1)) if n > 1 else 0.0
    bootstrap_means = values[bootstrap_indices].mean(axis=1)
    boot_low, boot_high = np.quantile(bootstrap_means, [0.025, 0.975])
    if n > 1 and sd > 0:
        t_critical = float(stats.t.ppf(0.975, df=n - 1))
        half_width = t_critical * sd / math.sqrt(n)
        t_low, t_high = mean - half_width, mean + half_width
        p_value = float(stats.ttest_1samp(values, popmean=0.0).pvalue)
    else:
        t_low = t_high = mean
        p_value = 1.0 if mean == 0 else 0.0
    return {
        "n_seed_replicates": n,
        "mean_paired_difference": mean,
        "sd_paired_difference": sd,
        "bootstrap_95ci_low": float(boot_low),
        "bootstrap_95ci_high": float(boot_high),
        "paired_t_95ci_low": float(t_low),
        "paired_t_95ci_high": float(t_high),
        "paired_t_two_sided_p": p_value,
    }


def _calc_prediction_tables(
    seed_outputs: list[tuple[int, Path]], *, bins: int, bootstrap_replicates: int, bootstrap_seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    by_seed: list[dict[str, Any]] = []
    for base_seed, seed_dir in seed_outputs:
        path = seed_dir / "reconciliation_miscalibration_evaluator_only.csv"
        frame = pd.read_csv(path)
        if "committed_evaluator_only" not in frame:
            raise ValueError(f"Evaluator labels missing from {path}")
        labels = frame["committed_evaluator_only"].to_numpy(dtype=int)
        for estimator_name, column in PREDICTION_COLUMNS.items():
            if column not in frame:
                raise ValueError(f"Prediction column {column} missing from {path}")
            row = {
                "base_seed": base_seed,
                "estimator": estimator_name.rsplit("_", 1)[0],
                "probability_variant": estimator_name.rsplit("_", 1)[1],
                "n_test": int(len(labels)),
                "positive_test": int(labels.sum()),
            }
            row.update(prediction_metrics(labels, frame[column].to_numpy(dtype=float), bins=bins))
            by_seed.append(row)
    per_seed = pd.DataFrame(by_seed)

    rng = np.random.default_rng(bootstrap_seed)
    bootstrap_indices = rng.integers(0, 10, size=(bootstrap_replicates, 10))
    inference_rows: list[dict[str, Any]] = []
    for metric in PREDICTION_METRICS:
        for variant in ("raw", "platt"):
            pivot = per_seed[per_seed["probability_variant"] == variant].pivot(
                index="base_seed", columns="estimator", values=metric
            ).sort_index()
            if set(pivot.columns) != {"global_lr", "soft_mixture"} or len(pivot) != 10:
                raise ValueError(f"Unexpected paired prediction rows for {metric}/{variant}")
            diff = pivot["soft_mixture"].to_numpy() - pivot["global_lr"].to_numpy()
            item = {
                "claim": "A_commitment_estimation",
                "metric": metric,
                "probability_variant": variant,
                "comparison": "soft_mixture_minus_global_lr",
                "direction_better": "negative" if metric in ("brier_score", "log_loss", "ece_10_bins") else "positive",
            }
            item.update(_paired_inference(diff, bootstrap_indices=bootstrap_indices))
            inference_rows.append(item)
    inference = pd.DataFrame(inference_rows)
    secondary_mask = inference["metric"].isin([m for m in PREDICTION_METRICS if m != "brier_score"])
    # Correct the four secondary predictive hypotheses per probability variant.
    inference["holm_adjusted_p_secondary_family"] = np.nan
    for variant in ("raw", "platt"):
        mask = secondary_mask & (inference["probability_variant"] == variant)
        inference.loc[mask, "holm_adjusted_p_secondary_family"] = _holm_adjust(
            inference.loc[mask, "paired_t_two_sided_p"].tolist()
        )
    return per_seed, inference


def _metric_row_lookup(frame: pd.DataFrame) -> dict[tuple[Any, ...], dict[str, Any]]:
    lookup: dict[tuple[Any, ...], dict[str, Any]] = {}
    for record in frame.to_dict(orient="records"):
        key = (
            record.get("reconciliation_profile"),
            round(float(record["q"]), 8),
            str(record["estimator"]),
            str(record["probability_variant"]),
            None if pd.isna(record.get("actual_false_negative_rate_configured")) else round(float(record["actual_false_negative_rate_configured"]), 8),
            None if pd.isna(record.get("assumed_false_negative_rate")) else round(float(record["assumed_false_negative_rate"]), 8),
        )
        lookup[key] = record
    return lookup


def _calc_policy_tables(
    seed_outputs: list[tuple[int, Path]],
    *,
    actual_rates: list[float],
    q_values: list[float],
    fixed_assumed_rate: float,
    bootstrap_replicates: int,
    bootstrap_seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    per_seed_rows: list[dict[str, Any]] = []
    paired_rows: list[dict[str, Any]] = []
    for base_seed, seed_dir in seed_outputs:
        path = seed_dir / "reconciliation_miscalibration_metrics.csv"
        frame = pd.read_csv(path)
        lookup = _metric_row_lookup(frame)
        for q in q_values:
            for actual in actual_rates:
                for estimator in ("global_lr", "soft_mixture"):
                    for variant in ("raw", "platt"):
                        profile = (
                            f"actual_fnr_{_rate_label(actual)}_assumed_fnr_{_rate_label(fixed_assumed_rate)}"
                        )
                        policy_key = (profile, round(q, 8), estimator, variant,
                                      round(actual, 8), round(fixed_assumed_rate, 8))
                        policy = lookup.get(policy_key)
                        if policy is None:
                            raise ValueError(f"Missing primary operating row in {path}: {policy_key}")
                        baseline = lookup.get(("no_reconciliation_baseline", round(q, 8), estimator, variant, None, None))
                        if baseline is None:
                            raise ValueError(f"Missing no-reconciliation baseline in {path}: q={q}, {estimator}/{variant}")
                        base_common = {
                            "base_seed": base_seed,
                            "q": q,
                            "actual_false_negative_rate": actual,
                            "assumed_false_negative_rate": fixed_assumed_rate,
                            "estimator": estimator,
                            "probability_variant": variant,
                        }
                        metrics_to_keep = (
                            *POLICY_PRIMARY_METRICS,
                            *POLICY_SECONDARY_METRICS,
                            "false_success_accepts",
                            "actions_with_duplicate_side_effects",
                            "logical_actions",
                            "recover_actions",
                            "abstain_actions",
                            "accept_actions",
                        )
                        per_seed_row = dict(base_common)
                        for metric in metrics_to_keep:
                            if metric in policy:
                                per_seed_row[f"policy_{metric}"] = policy[metric]
                            if metric in baseline:
                                per_seed_row[f"baseline_{metric}"] = baseline[metric]
                        per_seed_rows.append(per_seed_row)

                        for metric in (*POLICY_PRIMARY_METRICS, *POLICY_SECONDARY_METRICS):
                            if metric not in policy or metric not in baseline:
                                raise ValueError(f"Missing metric {metric} in policy/baseline row")
                            paired_rows.append({
                                **base_common,
                                "comparison": f"{estimator}_policy_vs_same_estimator_no_reconciliation",
                                "metric": metric,
                                "difference_policy_minus_baseline": float(policy[metric]) - float(baseline[metric]),
                            })

                # Incremental contribution of soft mixture vs global LR under the same policy.
                for variant in ("raw", "platt"):
                    profile = (
                        f"actual_fnr_{_rate_label(actual)}_assumed_fnr_{_rate_label(fixed_assumed_rate)}"
                    )
                    soft = lookup.get((profile, round(q, 8), "soft_mixture", variant,
                                       round(actual, 8), round(fixed_assumed_rate, 8)))
                    global_lr = lookup.get((profile, round(q, 8), "global_lr", variant,
                                            round(actual, 8), round(fixed_assumed_rate, 8)))
                    if soft is None or global_lr is None:
                        raise ValueError("Missing paired soft/global policy rows")
                    for metric in (*POLICY_PRIMARY_METRICS, *POLICY_SECONDARY_METRICS):
                        paired_rows.append({
                            "base_seed": base_seed,
                            "q": q,
                            "actual_false_negative_rate": actual,
                            "assumed_false_negative_rate": fixed_assumed_rate,
                            "estimator": "soft_mixture_vs_global_lr",
                            "probability_variant": variant,
                            "comparison": "soft_mixture_policy_minus_global_lr_policy",
                            "metric": metric,
                            "difference_policy_minus_baseline": float(soft[metric]) - float(global_lr[metric]),
                        })

    per_seed = pd.DataFrame(per_seed_rows)
    paired = pd.DataFrame(paired_rows)

    rng = np.random.default_rng(bootstrap_seed)
    bootstrap_indices = rng.integers(0, 10, size=(bootstrap_replicates, 10))
    inference_rows: list[dict[str, Any]] = []
    group_cols = ["comparison", "metric", "q", "actual_false_negative_rate", "probability_variant"]
    for keys, group in paired.groupby(group_cols, dropna=False, sort=True):
        group = group.sort_values("base_seed")
        values = group["difference_policy_minus_baseline"].to_numpy(dtype=float)
        if len(values) != 10 or group["base_seed"].nunique() != 10:
            raise ValueError(f"Expected ten paired seed replicates for policy cell {keys}; found {len(values)}")
        comparison, metric, q, actual, variant = keys
        item = {
            "claim": "B_safer_recovery",
            "comparison": comparison,
            "metric": metric,
            "q": float(q),
            "actual_false_negative_rate": float(actual),
            "assumed_false_negative_rate": fixed_assumed_rate,
            "probability_variant": variant,
            "direction_better": "negative" if metric in (
                "mean_realized_cost", "duplicate_action_rate", "false_success_rate_among_accepts",
                "abstention_rate", "mean_model_expected_decision_cost"
            ) else "positive",
        }
        item.update(_paired_inference(values, bootstrap_indices=bootstrap_indices))
        inference_rows.append(item)
    inference = pd.DataFrame(inference_rows)

    # Holm correction is applied within each secondary outcome/comparison/variant family
    # across the 24 preregistered (actual FNR x q) operating conditions.
    secondary_metrics = set(POLICY_SECONDARY_METRICS)
    inference["holm_adjusted_p_secondary_family"] = np.nan
    secondary_mask = inference["metric"].isin(secondary_metrics)
    family_cols = ["comparison", "metric", "probability_variant"]
    for _, indexes in inference[secondary_mask].groupby(family_cols, dropna=False).groups.items():
        ordered = list(indexes)
        adjusted = _holm_adjust(inference.loc[ordered, "paired_t_two_sided_p"].tolist())
        inference.loc[ordered, "holm_adjusted_p_secondary_family"] = adjusted
    return per_seed, paired, inference


def _rate_label(value: float) -> str:
    return f"{float(value):.6f}".rstrip("0").rstrip(".") or "0"


def _source_hashes(repo_root: Path) -> dict[str, str]:
    paths = [*CODE_PATHS, str(PROTOCOL_PATH), str(REGISTRY_PATH),
             "research/commitment_verification/confirmatory/prepare_confirmatory_datasets.py",
             "research/commitment_verification/confirmatory/audit_confirmatory_datasets.py",
             "research/commitment_verification/confirmatory/run_confirmatory_evaluation.py"]
    result = {}
    for relative in paths:
        path = repo_root / relative
        if not path.is_file():
            raise FileNotFoundError(f"Required evaluation source is missing: {relative}")
        result[relative] = sha256_file(path)
    return result


def _normalise_existing_run(seed_output: Path, base_seed: int, runner_seed: int) -> None:
    _normalise_subrun_metadata(seed_output, base_seed=base_seed, runner_seed=runner_seed)


def run_confirmatory_evaluation(
    repo_root: Path,
    dataset_root: Path,
    output_root: Path,
    *,
    trees: int | None = None,
    resume: bool = False,
) -> dict[str, Any]:
    repo_root = repo_root.resolve()
    dataset_root = dataset_root.resolve()
    output_root = output_root.resolve()
    registry = load_registry(repo_root / REGISTRY_PATH)
    params = expected_cost_parameters(registry)
    bootstrap_params = expected_bootstrap_parameters(registry)
    registered_costs = {key: float(value) for key, value in params["cost_profile"].items()}
    implementation_costs = {key: float(value) for key, value in asdict(DEFAULT_COST_PROFILE).items()}
    if implementation_costs != registered_costs:
        raise RuntimeError(
            "Runtime default cost profile differs from the preregistered registry: "
            f"implementation={implementation_costs}, registry={registered_costs}"
        )
    trees = int(params["random_forest_trees"] if trees is None else trees)
    if trees != int(params["random_forest_trees"]):
        raise ValueError("Tree count differs from the frozen registry")

    prep_manifest_path = dataset_root / "confirmatory_dataset_registry_manifest.json"
    if not prep_manifest_path.is_file():
        raise FileNotFoundError(f"Missing dataset preparation manifest: {prep_manifest_path}")
    prep_manifest = _sha256_json(prep_manifest_path)
    if prep_manifest.get("protocol_id") != PROTOCOL_ID or prep_manifest.get("status") != "prepared_not_yet_evaluated":
        raise ValueError("Dataset preparation manifest is not a fresh, unevaluated confirmatory bundle")

    # Re-audit all ten generated datasets, all split alignment, source hashes, and file hashes.
    audit = audit_bundle(dataset_root, repo_root)
    if audit.get("status") != "passed" or audit.get("dataset_count") != 10 or audit.get("test_samples_total") != 60000:
        raise RuntimeError("Confirmatory dataset audit did not pass the frozen ten-seed requirements")

    current_commit, git_status = _git_state(repo_root)
    if git_status.strip():
        raise RuntimeError("Refusing confirmatory evaluation with a dirty Git working tree. Commit the evaluation runner first.")
    current_source_hashes = _source_hashes(repo_root)
    recorded_hashes = prep_manifest.get("source_code_sha256", {})
    for path in CODE_PATHS:
        if current_source_hashes[path] != recorded_hashes.get(path):
            raise RuntimeError(f"Frozen model/policy source changed after dataset generation: {path}")

    if output_root.exists() and any(output_root.iterdir()):
        if not resume:
            raise FileExistsError(f"Output directory is not empty: {output_root}. Use a fresh output root or --resume.")
        existing_manifest_path = output_root / "confirmatory_evaluation_manifest.json"
        if not existing_manifest_path.is_file():
            raise RuntimeError("Cannot resume: output root has no confirmatory evaluation manifest")
        existing_manifest = _sha256_json(existing_manifest_path)
        frozen_expectations = {
            "protocol_id": PROTOCOL_ID,
            "dataset_root": str(dataset_root),
            "trees": trees,
            "q_values": [float(x) for x in params["recovery_success_probabilities"]],
            "actual_false_not_found_rates": [float(x) for x in params["actual_false_not_found_rates"]],
            "assumed_false_not_found_rates": [float(x) for x in params["assumed_false_not_found_rates"]],
            "primary_fixed_assumed_false_not_found_rate": float(params["primary_fixed_assumed_false_not_found_rate"]),
            "query_availability": float(params["query_availability"]),
            "false_positive_rate": float(params["false_positive_rate"]),
        }
        for key, expected_value in frozen_expectations.items():
            if existing_manifest.get(key) != expected_value:
                raise RuntimeError(f"Cannot resume: {key} differs from the existing run manifest")
        if existing_manifest.get("evaluation_commit") != current_commit:
            raise RuntimeError("Cannot resume: evaluation code commit differs from the existing run")
    output_root.mkdir(parents=True, exist_ok=True)

    seed_entries = prep_manifest["datasets"]
    if len(seed_entries) != 10:
        raise ValueError("Preparation manifest must contain exactly ten registered datasets")
    expected_seed_order = registry["base_seeds"]
    if [entry["base_seed"] for entry in seed_entries] != expected_seed_order:
        raise ValueError("Prepared dataset seed order differs from the registry")

    q_values = [float(x) for x in params["recovery_success_probabilities"]]
    actual_rates = [float(x) for x in params["actual_false_not_found_rates"]]
    assumed_rates = [float(x) for x in params["assumed_false_not_found_rates"]]
    query_availability = float(params["query_availability"])
    false_positive_rate = float(params["false_positive_rate"])
    fixed_assumed_rate = float(params["primary_fixed_assumed_false_not_found_rate"])

    run_record = {
        "experiment": EXPERIMENT_ID,
        "protocol_id": PROTOCOL_ID,
        "status": "in_progress",
        "dataset_preparation_commit": prep_manifest["git_commit"],
        "evaluation_commit": current_commit,
        "dataset_root": str(dataset_root),
        "output_root": str(output_root),
        "trees": trees,
        "q_values": q_values,
        "actual_false_not_found_rates": actual_rates,
        "assumed_false_not_found_rates": assumed_rates,
        "primary_fixed_assumed_false_not_found_rate": fixed_assumed_rate,
        "query_availability": query_availability,
        "false_positive_rate": false_positive_rate,
        "bootstrap_replicates": bootstrap_params["bootstrap_replicates"],
        "bootstrap_seed": bootstrap_params["bootstrap_seed"],
        "working_tree_clean_at_evaluation": True,
        "dataset_audit": audit,
        "source_sha256": current_source_hashes,
        "notes": [
            "The frozen per-seed numerical runner is reused without changing its model, calibration, policy, cost, simulation, or metric calculations.",
            "The wrapper changes only descriptive status/provenance strings from development-only to confirmatory for these fresh registered test splits.",
            "Primary Claim B tables use the preregistered fixed 5% assumed FNR; the full actual-by-assumed grid is retained as secondary robustness analysis.",
            "Evaluator-only CSVs and fitted models remain private in the ignored output directory.",
        ],
        "seed_runs": [],
    }
    manifest_path = output_root / "confirmatory_evaluation_manifest.json"
    _json_write(manifest_path, run_record)

    seed_outputs: list[tuple[int, Path]] = []
    errors: list[dict[str, Any]] = []
    for entry in seed_entries:
        base_seed = int(entry["base_seed"])
        runner_seed = int(entry["runner_seed"])
        dataset_dir = Path(entry["dataset_dir"])
        if not dataset_dir.is_absolute():
            dataset_dir = repo_root / dataset_dir
        seed_output = output_root / f"seed_{base_seed}"
        complete_marker = seed_output / "confirmatory_seed_manifest.json"
        if seed_output.exists():
            if not resume:
                raise FileExistsError(f"Seed output already exists: {seed_output}")
            if not complete_marker.is_file():
                raise RuntimeError(f"Incomplete prior seed output found; preserve and inspect before resuming: {seed_output}")
            existing = _sha256_json(complete_marker)
            if existing.get("base_seed") != base_seed or existing.get("runner_seed") != runner_seed:
                raise RuntimeError(f"Existing seed output does not match registry: {seed_output}")
            for filename, expected_hash in existing.get("outputs_sha256", {}).items():
                candidate = seed_output / filename
                if not candidate.is_file() or sha256_file(candidate) != expected_hash:
                    raise RuntimeError(f"Cannot resume: completed seed output hash mismatch: {candidate}")
            seed_outputs.append((base_seed, seed_output))
            run_record["seed_runs"].append({"base_seed": base_seed, "runner_seed": runner_seed, "status": "reused_completed"})
            _json_write(manifest_path, run_record)
            continue

        seed_output.mkdir(parents=True, exist_ok=False)
        try:
            result = run_frozen_miscalibration_experiment(
                dataset_dir,
                seed_output,
                seed=runner_seed,
                trees=trees,
                q_values=q_values,
                actual_fnr_rates=actual_rates,
                assumed_fnr_rates=assumed_rates,
                query_availability=query_availability,
                false_positive_rate=false_positive_rate,
            )
            expected_rows = len(q_values) * 4 * (len(actual_rates) * len(assumed_rates) + 1)
            if int(result.get("metric_rows", -1)) != expected_rows:
                raise RuntimeError(f"Unexpected metric row count for seed {base_seed}: {result}")
            _normalise_existing_run(seed_output, base_seed, runner_seed)
            output_files = [
                "reconciliation_miscalibration_metrics.csv",
                "reconciliation_miscalibration_evaluator_only.csv",
                "reconciliation_miscalibration_models.joblib",
                "reconciliation_miscalibration_report.json",
                "run_manifest.json",
            ]
            hashes = {name: sha256_file(seed_output / name) for name in output_files}
            seed_record = {
                "protocol_id": PROTOCOL_ID,
                "status": "confirmatory_evaluation_complete",
                "base_seed": base_seed,
                "runner_seed": runner_seed,
                "dataset_path": str(dataset_dir),
                "dataset_manifest_sha256": sha256_file(dataset_dir / "dataset_manifest.json"),
                "dataset_file_hashes": entry["files_sha256"],
                "trees": trees,
                "parameters": {
                    "q_values": q_values,
                    "actual_false_not_found_rates": actual_rates,
                    "assumed_false_not_found_rates": assumed_rates,
                    "query_availability": query_availability,
                    "false_positive_rate": false_positive_rate,
                    "primary_fixed_assumed_false_not_found_rate": fixed_assumed_rate,
                },
                "outputs_sha256": hashes,
                "metric_rows": int(result["metric_rows"]),
            }
            _json_write(complete_marker, seed_record)
            seed_outputs.append((base_seed, seed_output))
            run_record["seed_runs"].append({"base_seed": base_seed, "runner_seed": runner_seed, "status": "complete", "metric_rows": int(result["metric_rows"])})
            _json_write(manifest_path, run_record)
        except Exception as exc:
            errors.append({"base_seed": base_seed, "runner_seed": runner_seed, "error": repr(exc)})
            run_record["status"] = "failed"
            run_record["errors"] = errors
            _json_write(manifest_path, run_record)
            raise

    if len(seed_outputs) != 10:
        raise RuntimeError(f"Expected ten completed seed runs, found {len(seed_outputs)}")

    bootstrap_replicates = bootstrap_params["bootstrap_replicates"]
    bootstrap_seed = bootstrap_params["bootstrap_seed"]
    per_seed_prediction, prediction_inference = _calc_prediction_tables(
        seed_outputs, bins=int(params["calibration_bins"]),
        bootstrap_replicates=bootstrap_replicates, bootstrap_seed=bootstrap_seed,
    )
    per_seed_policy, paired_policy, policy_inference = _calc_policy_tables(
        seed_outputs,
        actual_rates=actual_rates,
        q_values=q_values,
        fixed_assumed_rate=fixed_assumed_rate,
        bootstrap_replicates=bootstrap_replicates, bootstrap_seed=bootstrap_seed,
    )

    per_seed_prediction.to_csv(output_root / "predictive_metrics_by_seed.csv", index=False)
    prediction_inference.to_csv(output_root / "predictive_paired_inference.csv", index=False)
    per_seed_policy.to_csv(output_root / "policy_metrics_by_seed.csv", index=False)
    paired_policy.to_csv(output_root / "policy_paired_differences_by_seed.csv", index=False)
    policy_inference.to_csv(output_root / "policy_paired_inference.csv", index=False)

    run_record["status"] = "completed"
    run_record["seed_runs"] = [
        {"base_seed": seed, "runner_seed": int(seed) + int(registry["runner_seed_offset"]), "status": "complete"}
        for seed, _ in seed_outputs
    ]
    run_record["aggregate_outputs"] = [
        "predictive_metrics_by_seed.csv",
        "predictive_paired_inference.csv",
        "policy_metrics_by_seed.csv",
        "policy_paired_differences_by_seed.csv",
        "policy_paired_inference.csv",
    ]
    run_record["aggregate_outputs_sha256"] = {
        name: sha256_file(output_root / name) for name in run_record["aggregate_outputs"]
    }
    run_record["interpretation"] = {
        "claim_a_primary": "Paired per-seed Brier difference: soft_mixture_raw minus global_lr_raw; negative favors soft mixture.",
        "claim_b_primary": "For each q x actual-FNR condition, compare realized cost, duplicate rate, and completion under fixed assumed FNR=5%; report per-seed paired differences and 95% intervals.",
        "replicate_unit": "dataset seed (n=10), not individual test rows",
        "confidence_intervals": "10,000 paired bootstrap resamples over dataset-seed clusters plus paired t intervals",
        "multiple_testing": "Holm correction is applied to preregistered secondary predictive and policy outcome families.",
    }
    _json_write(manifest_path, run_record)
    return {
        "status": "completed",
        "protocol_id": PROTOCOL_ID,
        "dataset_count": 10,
        "test_samples_total": 60000,
        "metric_rows_per_seed": len(q_values) * 4 * (len(actual_rates) * len(assumed_rates) + 1),
        "metric_rows_total": len(q_values) * 4 * (len(actual_rates) * len(assumed_rates) + 1) * 10,
        "predictive_inference_rows": len(prediction_inference),
        "policy_inference_rows": len(policy_inference),
        "output_root": str(output_root),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trees", type=int, default=None)
    parser.add_argument("--resume", action="store_true", help="Reuse only seed runs with verified completion markers")
    args = parser.parse_args()
    result = run_confirmatory_evaluation(
        Path.cwd(), args.dataset_root, args.output, trees=args.trees, resume=args.resume
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
