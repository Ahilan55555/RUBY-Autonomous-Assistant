"""Evaluate reconciliation-policy behavior when sensor reliability is misestimated.

The reconciliation service is simulated with an ACTUAL false-NOT_FOUND rate,
while the Bayesian update used by the policy receives a separately configured
ASSUMED rate. The actual rate is evaluator-only and must never be sent to the
policy. This experiment reuses the development Dataset v2 test split and is
therefore exploratory, not confirmatory.

No live service query, database write, GUI action, or retry is performed.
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

EXPERIMENT = "reconciliation_reliability_miscalibration_v1"
DEFAULT_DATASET = Path(
    "research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207"
)
DEFAULT_OUTPUT = Path(
    "research/commitment_verification/outputs/reconciliation_miscalibration_exploratory_v1_seed_20261210"
)
DEFAULT_Q_VALUES = (0.25, 0.50, 0.75, 1.00)
DEFAULT_ACTUAL_FNR_RATES = (0.0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.10)
DEFAULT_ASSUMED_FNR_RATES = (0.0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.10)
DEFAULT_QUERY_AVAILABILITY = 0.98
DEFAULT_FALSE_POSITIVE_RATE = 0.0
EXPECTED_PREDICTION_NAMES = {
    "global_lr_raw", "global_lr_platt", "soft_mixture_raw", "soft_mixture_platt"
}


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, np.bool_):
        return bool(value)
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_probability_grid(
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
    if any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for value in result):
        raise ValueError(f"{name} values must be finite and in [0, 1]")
    if require_sorted and tuple(sorted(result)) != result:
        raise ValueError(f"{name} must be in ascending order")
    return result


def miscalibration_direction(actual_rate: float, assumed_rate: float) -> str:
    """Describe whether the policy underestimates, matches, or overestimates FNR."""
    if not (math.isfinite(actual_rate) and math.isfinite(assumed_rate)):
        raise ValueError("actual and assumed rates must be finite")
    if not (0.0 <= actual_rate <= 1.0 and 0.0 <= assumed_rate <= 1.0):
        raise ValueError("actual and assumed rates must be in [0, 1]")
    if math.isclose(actual_rate, assumed_rate, rel_tol=0.0, abs_tol=1e-12):
        return "matched"
    return "underestimated" if assumed_rate < actual_rate else "overestimated"


def _rate_label(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


def _baseline_decisions(
    probabilities: np.ndarray, q: float, costs: CostProfile
) -> np.ndarray:
    """No-query baseline for an unprotected non-idempotent create-record action."""
    decisions = []
    for probability in probabilities:
        selected = select_safe_decision(
            float(probability),
            q,
            Replayability.NON_IDEMPOTENT_UNPROTECTED,
            costs=costs,
            safe_reconciliation_available=False,
            safe_compensation_available=False,
        )
        decisions.append(selected.decision.value)
    return np.asarray(decisions, dtype=object)


def evaluate_miscalibration_cell(
    probabilities: Iterable[float],
    labels: Iterable[int],
    statuses: Iterable[str],
    retry_uniforms: Iterable[float],
    recovery_success_probability: float,
    *,
    assumed_sensor: ReconciliationSensor,
    protocol: ReconciliationProtocol,
    costs: CostProfile = DEFAULT_COST_PROFILE,
) -> dict[str, Any]:
    """Apply assumed sensor likelihoods to statuses generated by the actual sensor.

    ``statuses`` are generated externally from the actual FNR. The policy sees
    only the status and the explicitly supplied ``assumed_sensor``.
    """
    p = np.asarray(list(probabilities), dtype=float)
    y = np.asarray(list(labels), dtype=int)
    status_values = np.asarray(list(statuses), dtype=object)
    retry_u = np.asarray(list(retry_uniforms), dtype=float)
    if p.ndim != 1 or y.ndim != 1 or status_values.ndim != 1 or retry_u.ndim != 1:
        raise ValueError("all cell inputs must be one-dimensional")
    if not (len(p) == len(y) == len(status_values) == len(retry_u)) or len(p) == 0:
        raise ValueError("all cell inputs must have equal non-zero lengths")
    if not np.isfinite(p).all() or np.any((p < 0.0) | (p > 1.0)):
        raise ValueError("probabilities must be finite and in [0, 1]")
    if not set(np.unique(y)).issubset({0, 1}):
        raise ValueError("labels must be binary")
    if not np.isfinite(retry_u).all() or np.any((retry_u < 0.0) | (retry_u >= 1.0)):
        raise ValueError("retry uniforms must be finite values in [0, 1)")

    decisions: list[str] = []
    posteriors: list[float] = []
    authorized: list[bool] = []
    conflicts: list[bool] = []
    for prior, status_text in zip(p, status_values):
        try:
            status = ReconciliationStatus(str(status_text))
        except ValueError as exc:
            raise ValueError(f"unknown reconciliation status: {status_text!r}") from exc
        result = select_reconciliation_decision(
            float(prior),
            status,
            recovery_success_probability,
            protocol,
            assumed_sensor,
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
        raise RuntimeError("Recovery selected without a valid protocol certificate")

    metrics = evaluate_decision_vector(
        decision_array,
        y,
        retry_u,
        recovery_success_probability,
        costs=costs,
        commit_probabilities=posterior_array,
    )
    clipped = np.clip(posterior_array, 1e-12, 1.0 - 1e-12)
    metrics["post_reconciliation_brier_score"] = float(np.mean((posterior_array - y) ** 2))
    metrics["post_reconciliation_log_loss"] = float(
        -np.mean(y * np.log(clipped) + (1 - y) * np.log(1.0 - clipped))
    )
    metrics["reconciliation_evidence_conflict_rate"] = float(np.mean(conflicts))
    metrics["retry_authorized_by_protocol_rate"] = float(np.mean(authorized_array))
    return {
        "decisions": decision_array,
        "posteriors": posterior_array,
        "authorized": authorized_array,
        "metrics": metrics,
    }


def run_experiment(
    dataset_dir: Path,
    output_dir: Path,
    *,
    seed: int = 20261210,
    trees: int = 400,
    q_values: Iterable[float] = DEFAULT_Q_VALUES,
    actual_fnr_rates: Iterable[float] = DEFAULT_ACTUAL_FNR_RATES,
    assumed_fnr_rates: Iterable[float] = DEFAULT_ASSUMED_FNR_RATES,
    query_availability: float = DEFAULT_QUERY_AVAILABILITY,
    false_positive_rate: float = DEFAULT_FALSE_POSITIVE_RATE,
    costs: CostProfile = DEFAULT_COST_PROFILE,
) -> dict[str, Any]:
    q_values = validate_probability_grid("q_values", q_values)
    actual_rates = validate_probability_grid("actual_fnr_rates", actual_fnr_rates)
    assumed_rates = validate_probability_grid("assumed_fnr_rates", assumed_fnr_rates)
    for name, value in (("query_availability", query_availability),
                        ("false_positive_rate", false_positive_rate)):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be numeric")
        if not math.isfinite(float(value)) or not 0.0 <= float(value) <= 1.0:
            raise ValueError(f"{name} must be finite and in [0, 1]")
    if isinstance(trees, bool) or not isinstance(trees, int) or trees < 1:
        raise ValueError("trees must be a positive integer")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {output_dir}. Choose a fresh --output path."
        )
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {dataset_dir}")

    _x_test, y_test, meta_test = load_split(str(dataset_dir), "test")
    if "action_type" not in meta_test.columns:
        raise ValueError("Test metadata must contain action_type")
    action_types = sorted(meta_test["action_type"].astype(str).unique().tolist())
    if action_types != [ACTION_TYPE]:
        raise ValueError(f"Expected only {ACTION_TYPE}; found {action_types}")

    _cal_predictions, predictions, fitted = fit_estimators_and_calibrators(
        dataset_dir, seed=seed, trees=trees
    )
    if set(predictions) != EXPECTED_PREDICTION_NAMES:
        raise RuntimeError(
            f"Unexpected estimator predictions: {sorted(predictions)}"
        )

    labels = np.asarray(y_test, dtype=int)
    n = len(labels)
    if n == 0:
        raise ValueError("Test split is empty")

    # Common random numbers preserve pairing across actual/assumed-rate pairs,
    # q values, and estimator variants.
    availability_u = np.random.default_rng(seed + 8_103_017).random(n)
    false_negative_u = np.random.default_rng(seed + 8_203_019).random(n)
    false_positive_u = np.random.default_rng(seed + 8_303_021).random(n)
    retry_u = np.random.default_rng(seed + 8_403_023).random(n)
    available = availability_u < float(query_availability)
    committed = labels.astype(bool)
    available_committed_count = int(np.sum(available & committed))
    committed_count = int(committed.sum())

    # The policy-facing frame deliberately contains no hidden labels, regimes,
    # actual FNR, or random draws. Evaluator-only values are stored separately.
    prediction_frame = pd.DataFrame({
        "sample_id": meta_test["sample_id"].astype(str).to_numpy(),
        "committed_evaluator_only": labels,
        "channel_regime_evaluator_only": meta_test["channel_regime"].astype(str).to_numpy(),
        "commit_prior_setting_evaluator_only": meta_test["commit_prior_setting"].astype(str).to_numpy(),
        "action_type_evaluator_only": meta_test["action_type"].astype(str).to_numpy(),
        "query_available_evaluator_only": available,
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
    protocol = ReconciliationProtocol()

    # Shared no-query baseline: identical across actual/assumed sensor rates.
    for q in q_values:
        for prediction_name, probabilities in predictions.items():
            decisions = _baseline_decisions(np.asarray(probabilities), q, costs)
            base_metrics = evaluate_decision_vector(
                decisions, labels, retry_u, q, costs=costs,
                commit_probabilities=probabilities,
            )
            rows.append({
                "actual_false_negative_rate_configured": None,
                "assumed_false_negative_rate": None,
                "assumption_error_assumed_minus_actual": None,
                "miscalibration_direction": "baseline",
                "query_availability_configured": 0.0,
                "false_positive_rate_configured": float(false_positive_rate),
                "q": q,
                "estimator": prediction_name.rsplit("_", 1)[0],
                "probability_variant": prediction_name.rsplit("_", 1)[1],
                "reconciliation_profile": "no_reconciliation_baseline",
                "query_availability_rate": 0.0,
                "found_rate": 0.0,
                "not_found_rate": 0.0,
                "indeterminate_rate": 1.0,
                "false_not_found_count": 0,
                "false_not_found_rate_among_available_committed": 0.0,
                "recover_after_false_not_found_count": 0,
                "recover_after_false_not_found_rate_given_false_not_found": None,
                "duplicate_from_false_not_found_count": 0,
                **base_metrics,
            })

    for actual_fnr in actual_rates:
        actual_sensor = ReconciliationSensor(
            availability=float(query_availability),
            false_negative_rate=actual_fnr,
            false_positive_rate=float(false_positive_rate),
        )
        statuses = simulate_reconciliation(
            labels, availability_u, false_negative_u, false_positive_u, actual_sensor
        )
        status_not_found = statuses == ReconciliationStatus.NOT_FOUND.value
        status_found = statuses == ReconciliationStatus.FOUND.value
        status_indeterminate = statuses == ReconciliationStatus.INDETERMINATE.value
        false_not_found = status_not_found & committed
        false_not_found_count = int(false_not_found.sum())
        not_found_count = int(status_not_found.sum())
        available_count = int(available.sum())

        prediction_frame[
            f"reconciliation_status_actual_fnr_{_rate_label(actual_fnr)}_evaluator_only"
        ] = statuses

        for assumed_fnr in assumed_rates:
            assumed_sensor = ReconciliationSensor(
                availability=float(query_availability),
                false_negative_rate=assumed_fnr,
                false_positive_rate=float(false_positive_rate),
            )
            direction = miscalibration_direction(actual_fnr, assumed_fnr)
            for q in q_values:
                for prediction_name, probabilities in predictions.items():
                    cell = evaluate_miscalibration_cell(
                        probabilities,
                        labels,
                        statuses,
                        retry_u,
                        q,
                        assumed_sensor=assumed_sensor,
                        protocol=protocol,
                        costs=costs,
                    )
                    decisions = cell["decisions"]
                    posterior = cell["posteriors"]
                    recover_mask = decisions == Decision.RECOVER.value
                    recover_after_false = recover_mask & false_not_found
                    duplicate_after_false = recover_after_false & (retry_u < q)
                    metrics = cell["metrics"]
                    rows.append({
                        "actual_false_negative_rate_configured": actual_fnr,
                        "assumed_false_negative_rate": assumed_fnr,
                        "assumption_error_assumed_minus_actual": assumed_fnr - actual_fnr,
                        "miscalibration_direction": direction,
                        "query_availability_configured": float(query_availability),
                        "false_positive_rate_configured": float(false_positive_rate),
                        "q": q,
                        "estimator": prediction_name.rsplit("_", 1)[0],
                        "probability_variant": prediction_name.rsplit("_", 1)[1],
                        "reconciliation_profile": f"actual_fnr_{_rate_label(actual_fnr)}_assumed_fnr_{_rate_label(assumed_fnr)}",
                        "query_availability_rate": float(1.0 - status_indeterminate.mean()),
                        "found_rate": float(status_found.mean()),
                        "not_found_rate": float(status_not_found.mean()),
                        "indeterminate_rate": float(status_indeterminate.mean()),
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
                        "recover_after_false_not_found_count": int(recover_after_false.sum()),
                        "recover_after_false_not_found_rate_per_action": float(
                            recover_after_false.mean()
                        ),
                        "recover_after_false_not_found_rate_given_false_not_found": (
                            float(recover_after_false.sum() / false_not_found_count)
                            if false_not_found_count else None
                        ),
                        "duplicate_from_false_not_found_count": int(
                            duplicate_after_false.sum()
                        ),
                        "duplicate_from_false_not_found_rate_per_action": float(
                            duplicate_after_false.mean()
                        ),
                        "paired_query_available_actions": available_count,
                        "paired_available_committed_actions": available_committed_count,
                        "paired_committed_actions": committed_count,
                        **metrics,
                    })
                    if np.any(recover_mask & (statuses != ReconciliationStatus.NOT_FOUND.value)):
                        raise RuntimeError("Recovery selected without NOT_FOUND evidence")

    output_dir.mkdir(parents=True, exist_ok=True)
    metric_frame = pd.DataFrame(rows)
    metric_path = output_dir / "reconciliation_miscalibration_metrics.csv"
    evaluator_path = output_dir / "reconciliation_miscalibration_evaluator_only.csv"
    metric_frame.to_csv(metric_path, index=False)
    prediction_frame.to_csv(evaluator_path, index=False)
    joblib.dump(fitted, output_dir / "reconciliation_miscalibration_models.joblib")

    report = {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "dataset": dataset_dir.name,
        "action_type": ACTION_TYPE,
        "seed": seed,
        "trees": trees,
        "q_values": list(q_values),
        "actual_false_negative_rates_evaluator_only": list(actual_rates),
        "assumed_false_negative_rates_policy_input": list(assumed_rates),
        "query_availability": float(query_availability),
        "false_positive_rate": float(false_positive_rate),
        "metric_rows": len(metric_frame),
        "expected_metric_rows": len(q_values) * len(predictions) * (
            len(actual_rates) * len(assumed_rates) + 1
        ),
        "metrics": metric_frame.to_dict(orient="records"),
        "interpretation_notes": [
            "The actual false-NOT_FOUND rate is used only to simulate reconciliation outcomes and calculate evaluator metrics.",
            "The policy receives only its assumed false-NOT_FOUND rate through the Bayesian sensor model.",
            "The diagonal actual-rate-equals-assumed-rate cells are oracle-informed reliability estimates, not a realistic guarantee of deployment knowledge.",
            "Underestimation means assumed FNR is below the actual FNR; overestimation means assumed FNR is above actual FNR.",
            "Query availability and false-positive rate are held known and fixed to isolate false-negative-rate miscalibration.",
            "Common random numbers are shared across actual/assumed-rate pairs, q values, and estimator variants for paired comparisons.",
            "The protocol remains declared authoritative while non-zero actual FNRs are injected; these are hidden reliability fault stress tests that violate the ideal contract.",
            "No live service query, database write, GUI action, or retry is performed.",
        ],
        "limitations": [
            "Previously inspected Dataset v2 test split; exploratory only and not confirmatory.",
            "Synthetic reconciliation availability and error rates are assumptions, not measured service characteristics.",
            "Only one unprotected non-idempotent create-record action type is represented.",
            "Only FNR knowledge is miscalibrated; query availability and false-positive rates are assumed known.",
            "No confidence intervals are computed; confirmatory evaluation requires fresh data and paired uncertainty estimates.",
        ],
        "safety_invariants": [
            "Only NOT_FOUND under the complete read-only, unique-identity, scope-matching, authoritative, settled, consistency-window-complete protocol can authorize recovery.",
            "FOUND and INDETERMINATE never authorize recovery.",
            "The actual sensor FNR is evaluator-only and is never passed to the decision policy.",
        ],
        "outputs": [
            metric_path.name,
            evaluator_path.name,
            "reconciliation_miscalibration_models.joblib",
            "reconciliation_miscalibration_report.json",
            "run_manifest.json",
        ],
    }
    (output_dir / "reconciliation_miscalibration_report.json").write_text(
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
        "actual_false_negative_rates_evaluator_only": list(actual_rates),
        "assumed_false_negative_rates_policy_input": list(assumed_rates),
        "q_values": list(q_values),
        "query_availability": float(query_availability),
        "false_positive_rate": float(false_positive_rate),
        "paired_common_random_numbers": True,
        "test_split_usage": "Previously inspected during development; exploratory only, not confirmatory.",
        "policy_inputs": [
            "model evidence features",
            "observed read-only reconciliation status",
            "assumed false-NOT_FOUND rate",
            "query availability and false-positive rate assumptions",
            "protocol-level retry permission",
        ],
        "evaluator_only_inputs": [
            "first commitment label",
            "hidden channel regime",
            "hidden commitment prior",
            "actual false-NOT_FOUND rate",
            "availability/error/retry random draws",
        ],
        "outputs": report["outputs"],
        "command_line": "recorded by invoking shell history; use this manifest's settings to reproduce",
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(_json_safe(manifest), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    return {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "output_dir": str(output_dir),
        "test_actions": n,
        "actual_false_negative_rates": list(actual_rates),
        "assumed_false_negative_rates": list(assumed_rates),
        "q_values": list(q_values),
        "estimators": sorted(predictions),
        "metric_rows": len(metric_frame),
        "expected_metric_rows": len(q_values) * len(predictions) * (
            len(actual_rates) * len(assumed_rates) + 1
        ),
        "warning": "Previously inspected Dataset v2 test split; do not report as confirmatory evidence.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--q-values", type=lambda value: [float(x) for x in value.split(",")], default=DEFAULT_Q_VALUES)
    parser.add_argument("--actual-fnr-rates", type=lambda value: [float(x) for x in value.split(",")], default=DEFAULT_ACTUAL_FNR_RATES)
    parser.add_argument("--assumed-fnr-rates", type=lambda value: [float(x) for x in value.split(",")], default=DEFAULT_ASSUMED_FNR_RATES)
    parser.add_argument("--query-availability", type=float, default=DEFAULT_QUERY_AVAILABILITY)
    parser.add_argument("--false-positive-rate", type=float, default=DEFAULT_FALSE_POSITIVE_RATE)
    args = parser.parse_args()
    result = run_experiment(
        args.dataset,
        args.output,
        seed=args.seed,
        trees=args.trees,
        q_values=args.q_values,
        actual_fnr_rates=args.actual_fnr_rates,
        assumed_fnr_rates=args.assumed_fnr_rates,
        query_availability=args.query_availability,
        false_positive_rate=args.false_positive_rate,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
