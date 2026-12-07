"""Sweep reconciliation false-NOT_FOUND reliability under paired simulation.

Exploratory only: uses the previously inspected Dataset v2 test split. It fits
estimators on train/calibration data using the existing decision-policy runner,
then evaluates a grid of false-negative lookup rates and recovery-success q
values. Common random numbers are shared across all grid cells so comparisons
are paired by action.

No live database, browser, GUI action, or retry is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

import joblib
import numpy as np
import pandas as pd
import sklearn

from research.commitment_verification.estimation.model import load_split
from research.commitment_verification.experiments.run_decision_policy import (
    ACTION_TYPE,
    evaluate_decision_vector,
    fit_estimators_and_calibrators,
)
from research.commitment_verification.policy.cost_model import (
    DEFAULT_COST_PROFILE,
    CostProfile,
)
from research.commitment_verification.policy.decision_policy import Decision
from research.commitment_verification.policy.reconciliation import (
    ReconciliationProtocol,
    ReconciliationSensor,
    ReconciliationStatus,
    select_reconciliation_decision,
    simulate_reconciliation,
)
from research.commitment_verification.policy.recovery_safety import Replayability
from research.commitment_verification.policy.safe_decision import select_safe_decision

EXPERIMENT = "reconciliation_false_negative_sensitivity_v1"
DEFAULT_DATASET = Path(
    "research/commitment_verification/outputs/"
    "evidence_dataset_v2_age_overlap_seed_20261207"
)
DEFAULT_OUTPUT = Path(
    "research/commitment_verification/outputs/"
    "reconciliation_sensitivity_exploratory_v1_seed_20261209"
)
DEFAULT_Q_VALUES = (0.25, 0.50, 0.75, 1.00)
DEFAULT_FALSE_NEGATIVE_RATES = (0.0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.10)
DEFAULT_QUERY_AVAILABILITY = 0.98
DEFAULT_FALSE_POSITIVE_RATE = 0.0


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        v = float(value)
        return v if math.isfinite(v) else None
    if isinstance(value, (np.bool_,)):
        return bool(value)
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_probability_list(
    name: str, values: Iterable[float], *, require_sorted: bool = True
) -> tuple[float, ...]:
    try:
        result = tuple(float(value) for value in values)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must contain numeric values") from exc
    if not result:
        raise ValueError(f"{name} must not be empty")
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must contain unique values")
    if any(not math.isfinite(v) or not 0.0 <= v <= 1.0 for v in result):
        raise ValueError(f"{name} values must be finite and in [0, 1]")
    if require_sorted and tuple(sorted(result)) != result:
        raise ValueError(f"{name} must be in ascending order")
    return result


def _rate_label(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def _baseline_decisions(
    probabilities: np.ndarray, q: float, costs: CostProfile
) -> np.ndarray:
    """No-query policy: the non-idempotent action cannot be replayed."""
    return np.asarray(
        [
            select_safe_decision(
                float(p),
                q,
                Replayability.NON_IDEMPOTENT_UNPROTECTED,
                costs=costs,
                safe_reconciliation_available=False,
                safe_compensation_available=False,
            ).decision.value
            for p in probabilities
        ],
        dtype=object,
    )


def run_experiment(
    dataset_dir: Path,
    output_dir: Path,
    *,
    seed: int = 20261209,
    trees: int = 400,
    q_values: Iterable[float] = DEFAULT_Q_VALUES,
    false_negative_rates: Iterable[float] = DEFAULT_FALSE_NEGATIVE_RATES,
    query_availability: float = DEFAULT_QUERY_AVAILABILITY,
    false_positive_rate: float = DEFAULT_FALSE_POSITIVE_RATE,
    costs: CostProfile = DEFAULT_COST_PROFILE,
) -> dict[str, Any]:
    q_values = _validate_probability_list("q_values", q_values)
    false_negative_rates = _validate_probability_list(
        "false_negative_rates", false_negative_rates
    )
    query_availability = float(query_availability)
    false_positive_rate = float(false_positive_rate)
    for name, value in (
        ("query_availability", query_availability),
        ("false_positive_rate", false_positive_rate),
    ):
        if not math.isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError(f"{name} must be finite and in [0, 1]")
    if isinstance(trees, bool) or not isinstance(trees, int) or trees < 1:
        raise ValueError("trees must be a positive integer")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {output_dir}. Choose a fresh --output path."
        )
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {dataset_dir}")

    x_test, y_test, meta_test = load_split(str(dataset_dir), "test")
    if "action_type" not in meta_test.columns:
        raise ValueError("Test metadata must contain action_type")
    action_types = sorted(meta_test["action_type"].astype(str).unique().tolist())
    if action_types != [ACTION_TYPE]:
        raise ValueError(f"Expected only {ACTION_TYPE}; found {action_types}")

    _cal_predictions, predictions, fitted = fit_estimators_and_calibrators(
        dataset_dir, seed=seed, trees=trees
    )
    expected_prediction_names = {
        "global_lr_raw", "global_lr_platt", "soft_mixture_raw", "soft_mixture_platt"
    }
    if set(predictions) != expected_prediction_names:
        raise RuntimeError(
            "Unexpected prediction variants: "
            f"expected {sorted(expected_prediction_names)}, found {sorted(predictions)}"
        )

    labels = np.asarray(y_test, dtype=int)
    n = len(labels)
    if n == 0:
        raise ValueError("Test split is empty")

    # Paired common random numbers: same query availability, false-negative,
    # false-positive, and recovery draws for every estimator, q, and FNR cell.
    availability_u = np.random.default_rng(seed + 8_103_017).random(n)
    false_negative_u = np.random.default_rng(seed + 8_203_019).random(n)
    false_positive_u = np.random.default_rng(seed + 8_303_021).random(n)
    retry_u = np.random.default_rng(seed + 8_403_023).random(n)
    available_mask = availability_u < query_availability
    committed_mask = labels.astype(bool)
    available_committed_count = int(np.sum(available_mask & committed_mask))
    committed_count = int(np.sum(committed_mask))

    prediction_frame = pd.DataFrame({
        "sample_id": meta_test["sample_id"].astype(str).to_numpy(),
        "committed_evaluator_only": labels,
        "channel_regime_evaluator_only": meta_test["channel_regime"].astype(str).to_numpy(),
        "commit_prior_setting_evaluator_only": meta_test[
            "commit_prior_setting"
        ].astype(str).to_numpy(),
        "action_type_evaluator_only": meta_test["action_type"].astype(str).to_numpy(),
        "query_available_evaluator_only": available_mask,
        "retry_uniform_evaluator_only": retry_u,
    })
    for name, values in predictions.items():
        values = np.asarray(values, dtype=float)
        if values.shape != (n,) or not np.isfinite(values).all() or np.any(
            (values < 0.0) | (values > 1.0)
        ):
            raise ValueError(f"Invalid probability vector for {name}")
        prediction_frame[f"p_{name}"] = values

    rows: list[dict[str, Any]] = []

    # Baseline rows are independent of false-negative rate and are emitted once
    # per q/estimator/probability variant for matched deltas.
    for q in q_values:
        for prediction_name, probabilities in predictions.items():
            decisions = _baseline_decisions(np.asarray(probabilities), q, costs)
            metrics = evaluate_decision_vector(
                decisions, labels, retry_u, q,
                costs=costs, commit_probabilities=probabilities,
            )
            rows.append({
                "false_negative_rate_configured": None,
                "query_availability_configured": 0.0,
                "false_positive_rate_configured": 0.0,
                "q": q,
                "estimator": prediction_name.rsplit("_", 1)[0],
                "probability_variant": prediction_name.rsplit("_", 1)[1],
                "reconciliation_profile": "no_reconciliation_baseline",
                "query_availability_rate": 0.0,
                "found_rate": 0.0,
                "not_found_rate": 0.0,
                "indeterminate_rate": 1.0,
                "retry_authorized_by_protocol_rate": 0.0,
                "false_not_found_count": 0,
                "false_not_found_rate_per_committed_action": 0.0,
                "false_not_found_rate_among_available_committed": 0.0,
                "false_not_found_share_of_not_found": None,
                "recover_after_false_not_found_count": 0,
                "recover_after_false_not_found_rate_per_action": 0.0,
                "recover_after_false_not_found_rate_given_false_not_found": None,
                "duplicate_from_false_not_found_count": 0,
                **metrics,
            })

    protocol = ReconciliationProtocol()
    sensor_fingerprint = {
        "query_availability": query_availability,
        "false_positive_rate": false_positive_rate,
        "protocol": asdict(protocol),
    }

    for fnr in false_negative_rates:
        sensor = ReconciliationSensor(
            availability=query_availability,
            false_negative_rate=fnr,
            false_positive_rate=false_positive_rate,
        )
        statuses = simulate_reconciliation(
            labels, availability_u, false_negative_u, false_positive_u, sensor
        )
        status_not_found = statuses == ReconciliationStatus.NOT_FOUND.value
        status_found = statuses == ReconciliationStatus.FOUND.value
        status_indeterminate = statuses == ReconciliationStatus.INDETERMINATE.value
        false_not_found = status_not_found & committed_mask
        false_not_found_count = int(false_not_found.sum())
        not_found_count = int(status_not_found.sum())
        available_count = int(available_mask.sum())

        for q in q_values:
            for prediction_name, probabilities in predictions.items():
                decisions: list[str] = []
                posteriors: list[float] = []
                authorized: list[bool] = []
                conflicts: list[bool] = []
                for prior, status_value in zip(probabilities, statuses):
                    result = select_reconciliation_decision(
                        float(prior),
                        ReconciliationStatus(str(status_value)),
                        q,
                        protocol,
                        sensor,
                        costs=costs,
                    )
                    decisions.append(result.decision.value)
                    posteriors.append(result.posterior_commit_probability)
                    authorized.append(result.retry_authorized_by_protocol)
                    conflicts.append(result.evidence_conflict)

                decision_array = np.asarray(decisions, dtype=object)
                posterior_array = np.asarray(posteriors, dtype=float)
                authorized_array = np.asarray(authorized, dtype=bool)
                recover_mask = decision_array == Decision.RECOVER.value
                if np.any(recover_mask & ~authorized_array):
                    raise RuntimeError("Recovery selected without a protocol certificate")

                metrics = evaluate_decision_vector(
                    decision_array,
                    labels,
                    retry_u,
                    q,
                    costs=costs,
                    commit_probabilities=posterior_array,
                )
                recover_after_false_not_found = recover_mask & false_not_found
                duplicate_after_false_not_found = (
                    recover_after_false_not_found & (retry_u < q)
                )
                rows.append({
                    "false_negative_rate_configured": fnr,
                    "query_availability_configured": query_availability,
                    "false_positive_rate_configured": false_positive_rate,
                    "q": q,
                    "estimator": prediction_name.rsplit("_", 1)[0],
                    "probability_variant": prediction_name.rsplit("_", 1)[1],
                    "reconciliation_profile": f"authoritative_fnr_{_rate_label(fnr)}",
                    "query_availability_rate": float(1.0 - status_indeterminate.mean()),
                    "found_rate": float(status_found.mean()),
                    "not_found_rate": float(status_not_found.mean()),
                    "indeterminate_rate": float(status_indeterminate.mean()),
                    "retry_authorized_by_protocol_rate": float(authorized_array.mean()),
                    "false_not_found_count": false_not_found_count,
                    "false_not_found_rate_per_committed_action": (
                        false_not_found_count / committed_count if committed_count else None
                    ),
                    "false_not_found_rate_among_available_committed": (
                        false_not_found_count / available_committed_count
                        if available_committed_count else None
                    ),
                    "false_not_found_share_of_not_found": (
                        false_not_found_count / not_found_count if not_found_count else None
                    ),
                    "recover_after_false_not_found_count": int(
                        recover_after_false_not_found.sum()
                    ),
                    "recover_after_false_not_found_rate_per_action": float(
                        recover_after_false_not_found.mean()
                    ),
                    "recover_after_false_not_found_rate_given_false_not_found": (
                        float(recover_after_false_not_found.sum() / false_not_found_count)
                        if false_not_found_count else None
                    ),
                    "duplicate_from_false_not_found_count": int(
                        duplicate_after_false_not_found.sum()
                    ),
                    "paired_query_available_actions": available_count,
                    "paired_available_committed_actions": available_committed_count,
                    "paired_committed_actions": committed_count,
                    "evidence_conflict_rate": float(np.mean(conflicts)),
                    **metrics,
                })
                # Expose observed query results only in evaluator-only artifact.
                prediction_frame[
                    f"reconciliation_status_fnr_{_rate_label(fnr)}_evaluator_only"
                ] = statuses

    output_dir.mkdir(parents=True, exist_ok=True)
    metric_frame = pd.DataFrame(rows)
    metric_frame.to_csv(output_dir / "reconciliation_sensitivity_metrics.csv", index=False)
    prediction_frame.to_csv(
        output_dir / "reconciliation_sensitivity_evaluator_only.csv", index=False
    )
    joblib.dump(fitted, output_dir / "reconciliation_sensitivity_models.joblib")

    report = {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "dataset": dataset_dir.name,
        "action_type": ACTION_TYPE,
        "seed": seed,
        "trees": trees,
        "q_values": list(q_values),
        "false_negative_rates": list(false_negative_rates),
        "sensor_assumptions": sensor_fingerprint,
        "probability_variants": sorted(predictions),
        "metrics": metric_frame.to_dict(orient="records"),
        "interpretation_notes": [
            "false_negative_rate_configured is the probability that a committed operation is reported NOT_FOUND, conditional on a query being available.",
            "The false-positive lookup rate is fixed at the configured value (default zero) to isolate false-NOT_FOUND risk.",
            "Query availability is fixed across the sweep and common random numbers are reused across rates, q values, and estimators.",
            "The protocol is declared authoritative while non-zero false-negative rates are injected deliberately; these cells represent contract violations or hidden reliability faults, not a valid exact-authority guarantee.",
            "A false NOT_FOUND is not itself a duplicate: duplication requires the policy to choose RECOVER and the simulated recovery to succeed after an original commit.",
            "The model's calibration update is supplied the configured sensor rates. This is an informed-sensor sensitivity analysis; deployment with unknown sensor error rates requires separate robustness analysis.",
        ],
        "limitations": [
            "Previously inspected Dataset v2 test split; exploratory only and not confirmatory.",
            "Synthetic reconciliation availability and error rates are assumptions rather than measurements from a real service.",
            "One unprotected non-idempotent create-record action type is represented.",
            "At most one recovery attempt is simulated; no live query or action is performed.",
            "No confidence intervals are computed; confirmatory work requires fresh datasets and paired uncertainty estimates.",
        ],
        "safety_invariants": [
            "Only NOT_FOUND under a complete read-only, unique-identity, scope-matching, authoritative, settled, consistency-window-complete protocol can authorize recovery.",
            "FOUND and INDETERMINATE never authorize recovery.",
            "No real retry is executed by this experiment.",
        ],
    }
    (output_dir / "reconciliation_sensitivity_report.json").write_text(
        json.dumps(_json_safe(report), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    dataset_files = [
        "dataset_manifest.json",
        "train_features.csv", "train_labels.csv", "train_metadata.csv",
        "calibration_features.csv", "calibration_labels.csv", "calibration_metadata.csv",
        "test_features.csv", "test_labels.csv", "test_metadata.csv",
    ]
    manifest = {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "seed": seed,
        "trees": trees,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "dataset_directory_argument": str(dataset_dir),
        "dataset_sha256": {
            name: _sha256(dataset_dir / name)
            for name in dataset_files if (dataset_dir / name).exists()
        },
        "false_negative_rates": list(false_negative_rates),
        "q_values": list(q_values),
        "query_availability": query_availability,
        "false_positive_rate": false_positive_rate,
        "paired_common_random_numbers": True,
        "test_split_usage": "Previously inspected during development; exploratory only, not confirmatory.",
        "agent_visible_inputs": [
            "model evidence features", "read-only reconciliation status", "protocol-level retry permission"
        ],
        "evaluator_only_inputs": [
            "first commitment label", "hidden channel", "hidden prior", "availability/error/retry random draws"
        ],
        "outputs": [
            "reconciliation_sensitivity_metrics.csv",
            "reconciliation_sensitivity_report.json",
            "reconciliation_sensitivity_evaluator_only.csv",
            "reconciliation_sensitivity_models.joblib",
        ],
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(_json_safe(manifest), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    expected_rows = len(q_values) * len(predictions) * (1 + len(false_negative_rates))
    if len(metric_frame) != expected_rows:
        raise RuntimeError(f"Unexpected metric row count: {len(metric_frame)} != {expected_rows}")

    return {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "test_actions": int(n),
        "false_negative_rates": list(false_negative_rates),
        "q_values": list(q_values),
        "estimators": sorted(predictions),
        "metric_rows": int(len(metric_frame)),
        "expected_metric_rows": int(expected_rows),
        "output_dir": str(output_dir),
        "warning": "Previously inspected Dataset v2 test split; do not report as confirmatory evidence.",
    }


def _parse_float_list(raw: str) -> tuple[float, ...]:
    try:
        return tuple(float(part.strip()) for part in raw.split(",") if part.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected comma-separated numeric values") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=20261209)
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--q-values", type=_parse_float_list, default=DEFAULT_Q_VALUES)
    parser.add_argument(
        "--false-negative-rates", type=_parse_float_list,
        default=DEFAULT_FALSE_NEGATIVE_RATES,
    )
    parser.add_argument("--query-availability", type=float, default=DEFAULT_QUERY_AVAILABILITY)
    parser.add_argument("--false-positive-rate", type=float, default=DEFAULT_FALSE_POSITIVE_RATE)
    args = parser.parse_args()
    result = run_experiment(
        args.dataset,
        args.output,
        seed=args.seed,
        trees=args.trees,
        q_values=args.q_values,
        false_negative_rates=args.false_negative_rates,
        query_availability=args.query_availability,
        false_positive_rate=args.false_positive_rate,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
