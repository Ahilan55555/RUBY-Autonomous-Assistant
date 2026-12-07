"""Explore safe read-only reconciliation for uncertain create-record actions.

This is an exploratory synthetic experiment on the previously inspected
Dataset v2 split. It never performs real database/GUI queries or retries.
Retries are simulated only after a NOT_FOUND response and a complete protocol
contract (read-only, unique operation identity, matching action scope,
authoritative source, consistency window elapsed).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from dataclasses import asdict, dataclass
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
from research.commitment_verification.policy.cost_model import DEFAULT_COST_PROFILE, CostProfile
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

EXPERIMENT = "read_only_reconciliation_safety_evaluation_v1"
DEFAULT_DATASET = Path("research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207")
DEFAULT_OUTPUT = Path("research/commitment_verification/outputs/reconciliation_exploratory_v1_seed_20261208")
DEFAULT_Q = (0.25, 0.50, 0.75, 1.0)


@dataclass(frozen=True)
class ReconciliationProfile:
    name: str
    protocol: ReconciliationProtocol
    sensor: ReconciliationSensor
    interpretation: str


def default_profiles() -> tuple[ReconciliationProfile, ...]:
    """Scenario assumptions for a controlled robustness comparison."""
    valid = ReconciliationProtocol()
    eventually_consistent = ReconciliationProtocol(
        authoritative=False, consistency_window_elapsed=False, operation_settled=False
    )
    missing_key = ReconciliationProtocol(operation_identity_available=False)
    return (
        ReconciliationProfile(
            "authoritative_exact",
            valid,
            ReconciliationSensor(availability=0.98, false_negative_rate=0.0, false_positive_rate=0.0),
            "Ideal authoritative lookup with unique identity and completed consistency window.",
        ),
        ReconciliationProfile(
            "authoritative_fault_injection_1pct",
            valid,
            ReconciliationSensor(availability=0.98, false_negative_rate=0.01, false_positive_rate=0.01),
            "Deliberate 1% false-negative and false-positive faults despite an authoritative contract; tests contract-violation impact.",
        ),
        ReconciliationProfile(
            "eventually_consistent_replica",
            eventually_consistent,
            ReconciliationSensor(availability=0.98, false_negative_rate=0.08, false_positive_rate=0.02),
            "Non-authoritative replica before a completed consistency window; negative results cannot authorize replay.",
        ),
        ReconciliationProfile(
            "missing_unique_operation_identity",
            missing_key,
            ReconciliationSensor(availability=0.95, false_negative_rate=0.08, false_positive_rate=0.03),
            "Query cannot be uniquely tied to the requested operation; negative results cannot authorize replay.",
        ),
    )


def _json_safe(value: Any) -> Any:
    """Convert numpy scalars and non-finite floats to strict JSON values."""
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, (np.bool_,)):
        return bool(value)
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _validate_q(values: Iterable[float]) -> tuple[float, ...]:
    result = tuple(float(value) for value in values)
    if not result or len(set(result)) != len(result):
        raise ValueError("q values must be non-empty and unique")
    if any(not math.isfinite(v) or not 0.0 <= v <= 1.0 for v in result):
        raise ValueError("q values must be finite and in [0, 1]")
    return result


def run_experiment(
    dataset_dir: Path,
    output_dir: Path,
    *,
    seed: int = 20261208,
    trees: int = 400,
    q_values: Iterable[float] = DEFAULT_Q,
    costs: CostProfile = DEFAULT_COST_PROFILE,
    profiles: tuple[ReconciliationProfile, ...] | None = None,
) -> dict[str, Any]:
    q_values = _validate_q(q_values)
    profiles = profiles or default_profiles()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    if not dataset_dir.is_dir():
        raise FileNotFoundError(dataset_dir)

    x_test, y_test, meta_test = load_split(str(dataset_dir), "test")
    action_types = sorted(meta_test["action_type"].astype(str).unique().tolist())
    if action_types != [ACTION_TYPE]:
        raise ValueError(f"Expected only {ACTION_TYPE}; found {action_types}")

    _cal_predictions, predictions, fitted = fit_estimators_and_calibrators(
        dataset_dir, seed=seed, trees=trees
    )
    labels = np.asarray(y_test, dtype=int)
    n = len(labels)
    rng = np.random.default_rng(seed + 8_103_017)
    # Common random numbers across profiles/models/q values support paired comparisons.
    availability_u = rng.random(n)
    false_negative_u = rng.random(n)
    false_positive_u = rng.random(n)
    retry_u = np.random.default_rng(seed + 9_203_019).random(n)

    prediction_frame = pd.DataFrame({
        "sample_id": meta_test["sample_id"].astype(str).to_numpy(),
        "committed_evaluator_only": labels,
        "channel_regime_evaluator_only": meta_test["channel_regime"].astype(str).to_numpy(),
        "commit_prior_setting_evaluator_only": meta_test["commit_prior_setting"].astype(str).to_numpy(),
        "action_type_evaluator_only": meta_test["action_type"].astype(str).to_numpy(),
    })
    for name, probability in predictions.items():
        prediction_frame[f"p_{name}"] = probability

    rows: list[dict[str, Any]] = []

    # Baseline rows are emitted once per q / estimator / probability variant.
    for q in q_values:
        for prediction_name, probabilities in predictions.items():
            baseline_results = [
                select_safe_decision(
                    float(p), q, Replayability.NON_IDEMPOTENT_UNPROTECTED,
                    costs=costs, safe_reconciliation_available=True,
                    safe_compensation_available=False,
                )
                for p in probabilities
            ]
            baseline_decisions = np.asarray([r.decision.value for r in baseline_results], dtype=object)
            baseline = evaluate_decision_vector(
                baseline_decisions, labels, retry_u, q,
                costs=costs, commit_probabilities=probabilities,
            )
            rows.append({
                "q": q,
                "estimator": prediction_name.rsplit("_", 1)[0],
                "probability_variant": prediction_name.rsplit("_", 1)[1],
                "reconciliation_profile": "no_reconciliation_baseline",
                "policy": "safety_gated_without_reconciliation",
                "query_availability_rate": 0.0,
                "found_rate": 0.0,
                "not_found_rate": 0.0,
                "indeterminate_rate": 1.0,
                "retry_authorized_by_protocol_rate": 0.0,
                "evidence_conflict_rate": 0.0,
                **baseline,
            })

    for profile in profiles:
        statuses = simulate_reconciliation(
            labels, availability_u, false_negative_u, false_positive_u, profile.sensor
        )
        prediction_frame[f"reconciliation_{profile.name}_evaluator_view"] = statuses

        for q in q_values:
            for prediction_name, probabilities in predictions.items():
                decisions: list[str] = []
                posteriors: list[float] = []
                authorized: list[bool] = []
                conflicts: list[bool] = []
                for prior, status_value in zip(probabilities, statuses):
                    result = select_reconciliation_decision(
                        float(prior), ReconciliationStatus(str(status_value)), q,
                        profile.protocol, profile.sensor, costs=costs,
                    )
                    decisions.append(result.decision.value)
                    posteriors.append(result.posterior_commit_probability)
                    authorized.append(result.retry_authorized_by_protocol)
                    conflicts.append(result.evidence_conflict)
                decision_array = np.asarray(decisions, dtype=object)
                posterior_array = np.asarray(posteriors, dtype=float)
                metrics = evaluate_decision_vector(
                    decision_array, labels, retry_u, q,
                    costs=costs, commit_probabilities=posterior_array,
                )
                found_rate = float(np.mean(statuses == ReconciliationStatus.FOUND.value))
                not_found_rate = float(np.mean(statuses == ReconciliationStatus.NOT_FOUND.value))
                indeterminate_rate = float(np.mean(statuses == ReconciliationStatus.INDETERMINATE.value))
                rows.append({
                    "q": q,
                    "estimator": prediction_name.rsplit("_", 1)[0],
                    "probability_variant": prediction_name.rsplit("_", 1)[1],
                    "reconciliation_profile": profile.name,
                    "policy": "reconcile_then_cost_sensitive_decision",
                    "query_availability_rate": 1.0 - indeterminate_rate,
                    "found_rate": found_rate,
                    "not_found_rate": not_found_rate,
                    "indeterminate_rate": indeterminate_rate,
                    "retry_authorized_by_protocol_rate": float(np.mean(authorized)),
                    "evidence_conflict_rate": float(np.mean(conflicts)),
                    **metrics,
                })

                if np.any((decision_array == Decision.RECOVER.value) & ~np.asarray(authorized, dtype=bool)):
                    raise RuntimeError("Recovery was selected without a valid reconciliation certificate")

    output_dir.mkdir(parents=True, exist_ok=True)
    metrics_frame = pd.DataFrame(rows)
    metrics_frame.to_csv(output_dir / "reconciliation_metrics.csv", index=False)
    prediction_frame.to_csv(output_dir / "reconciliation_evaluator_only.csv", index=False)

    profile_manifest = []
    for profile in profiles:
        profile_manifest.append({
            "name": profile.name,
            "protocol": asdict(profile.protocol),
            "sensor": asdict(profile.sensor),
            "interpretation": profile.interpretation,
            "retry_permitted_after_not_found": profile.protocol.permits_retry_after_not_found,
        })

    report = {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "dataset": dataset_dir.name,
        "action_type": ACTION_TYPE,
        "seed": seed,
        "trees": trees,
        "recovery_success_probabilities": list(q_values),
        "cost_profile": asdict(costs),
        "reconciliation_profiles": profile_manifest,
        "metrics": metrics_frame.to_dict(orient="records"),
        "safety_invariants": [
            "FOUND never authorizes retry.",
            "INDETERMINATE never authorizes retry.",
            "NOT_FOUND authorizes retry only when the query is read-only, operation identity is available and unique, scope matches the action, source is authoritative, and consistency window has elapsed.",
            "No real query or retry is executed by this simulator.",
        ],
        "limitations": [
            "Previously inspected Dataset v2 test split; results are exploratory, not confirmatory.",
            "Synthetic reconciliation availability and error rates are design assumptions, not measured service characteristics.",
            "The authoritative_fault_injection_1pct profile deliberately violates the claimed zero-false-negative guarantee to quantify the impact of contract faults.",
            "Reconciliation is modeled as a single read-only lookup; repeated polling, timeouts, and distributed consistency dynamics are not yet modeled.",
            "Only a single non-idempotent create-record action type is represented.",
            "No live Ruby GUI, database, API, or external side effect is involved.",
        ],
    }
    (output_dir / "reconciliation_report.json").write_text(
        json.dumps(_json_safe(report), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    dataset_files = [
        "dataset_manifest.json", "train_features.csv", "train_labels.csv", "train_metadata.csv",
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
        "dataset_sha256": {name: _sha256(dataset_dir / name) for name in dataset_files if (dataset_dir / name).exists()},
        "common_random_numbers": True,
        "max_retries_per_action": 1,
        "test_split_usage": "Previously inspected during model development; exploratory only, not confirmatory.",
        "agent_visible_inputs": ["model evidence features", "reconciliation status", "protocol-level retry permission"],
        "evaluator_only_inputs": ["first commitment label", "hidden channel", "hidden prior", "simulation random draws"],
        "outputs": ["reconciliation_metrics.csv", "reconciliation_report.json", "reconciliation_evaluator_only.csv", "reconciliation_models.joblib", "run_manifest.json"],
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(_json_safe(manifest), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    joblib.dump(fitted, output_dir / "reconciliation_models.joblib")

    return {
        "experiment": EXPERIMENT,
        "status": "exploratory_development_evaluation",
        "test_actions": int(n),
        "metric_rows": int(len(metrics_frame)),
        "profiles": [p.name for p in profiles],
        "estimators": ["global_lr", "soft_mixture"],
        "warning": "Previously inspected Dataset v2 test split; do not report as confirmatory evidence.",
        "output_dir": str(output_dir),
    }


def _parse_q(raw: str) -> tuple[float, ...]:
    try:
        return tuple(float(x.strip()) for x in raw.split(",") if x.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError("q values must be comma-separated numbers") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=20261208)
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--q-values", type=_parse_q, default=DEFAULT_Q)
    args = parser.parse_args()
    result = run_experiment(args.dataset, args.output, seed=args.seed, trees=args.trees, q_values=args.q_values)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
