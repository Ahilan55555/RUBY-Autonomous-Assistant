"""Evaluate cost-sensitive commitment decisions on a held-out evidence split.

This is an exploratory simulator runner for the existing synthetic v2 dataset.
It trains global-LR and soft-mixture estimators on the training split, fits
probability calibration on the calibration split, and evaluates policy
outcomes against test labels. Test labels and hidden metadata are used only by
the evaluator after predictions and decisions have been generated.

The v2 dataset represents an unprotected, non-idempotent create-record action.
Therefore, the proposed safety-gated policy is not allowed to automatically
retry. Legacy fixed-retry rules and the two-way cost-threshold rule are kept as
explicitly unsafe comparison baselines only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path
from typing import Any, Iterable

import joblib
import numpy as np
import pandas as pd
import sklearn

from research.commitment_verification.estimation.model import (
    load_split,
    select_model_features,
)
from research.commitment_verification.experiments.run_soft_regime_mixture import (
    CHANNELS,
    GATE_FEATURES,
    PlattMap,
    _fit_temperature,
    _temperature_scale,
    fit_models,
)
from research.commitment_verification.policies.retry_policies import POLICIES
from research.commitment_verification.policy.cost_model import (
    DEFAULT_COST_PROFILE,
    CostProfile,
)
from research.commitment_verification.policy.decision_policy import (
    Decision,
    select_decision,
)
from research.commitment_verification.policy.recovery_safety import Replayability
from research.commitment_verification.policy.safe_decision import select_safe_decision

DEFAULT_DATASET = Path(
    "research/commitment_verification/outputs/"
    "evidence_dataset_v2_age_overlap_seed_20261207"
)
DEFAULT_OUTPUT = Path(
    "research/commitment_verification/outputs/"
    "decision_policy_exploratory_v1_seed_20261207"
)
DEFAULT_Q_VALUES = (0.25, 0.50, 0.75, 1.00)
EXPERIMENT_NAME = "cost_sensitive_decision_policy_evaluation_v1"
ACTION_TYPE = "non_idempotent_create_record"
PROBABILITY_NAMES = (
    "global_lr_raw",
    "global_lr_platt",
    "soft_mixture_raw",
    "soft_mixture_platt",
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


def _validate_q_values(q_values: Iterable[float]) -> tuple[float, ...]:
    values = tuple(float(value) for value in q_values)
    if not values:
        raise ValueError("At least one recovery-success probability is required")
    if len(set(values)) != len(values):
        raise ValueError("Recovery-success probabilities must be unique")
    if any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for value in values):
        raise ValueError("Recovery-success probabilities must be finite and in [0, 1]")
    return values


def _predict_deployable_estimators(
    observations: pd.DataFrame,
    *,
    global_model: Any,
    gate: Any,
    experts: dict[str, Any],
    gate_temperature: float,
) -> dict[str, np.ndarray]:
    """Predict only with agent-visible features; never accepts evaluator metadata."""
    features = select_model_features(observations)

    global_probability = global_model.predict_proba(features)[:, 1]

    gate_raw = gate.predict_proba(features.loc[:, list(GATE_FEATURES)])
    gate_classes = list(gate.named_steps["classifier"].classes_)
    if set(gate_classes) != set(CHANNELS):
        raise ValueError(f"Gate did not learn every expected channel: {gate_classes}")
    gate_raw = gate_raw[:, [gate_classes.index(channel) for channel in CHANNELS]]
    gate_probability = _temperature_scale(gate_raw, gate_temperature)

    expert_probability = np.column_stack(
        [experts[channel].predict_proba(features)[:, 1] for channel in CHANNELS]
    )
    soft_probability = np.sum(gate_probability * expert_probability, axis=1)

    return {
        "global_lr": np.clip(global_probability, 0.0, 1.0),
        "soft_mixture": np.clip(soft_probability, 0.0, 1.0),
    }


def fit_estimators_and_calibrators(
    dataset_dir: Path,
    *,
    seed: int,
    trees: int,
) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], dict[str, Any]]:
    """Fit models on train, fit calibration maps on calibration, predict test."""
    x_train, y_train, meta_train = load_split(str(dataset_dir), "train")
    x_cal, y_cal, meta_cal = load_split(str(dataset_dir), "calibration")
    x_test, _y_test, _meta_test = load_split(str(dataset_dir), "test")

    # The channel regime is a supervised gate target during fitting/calibration;
    # it is not passed to the prediction function as an input feature.
    global_model, gate, experts = fit_models(
        x_train, y_train, meta_train, seed=seed, trees=trees
    )

    cal_features = select_model_features(x_cal)
    gate_cal_raw = gate.predict_proba(cal_features.loc[:, list(GATE_FEATURES)])
    gate_classes = list(gate.named_steps["classifier"].classes_)
    if set(gate_classes) != set(CHANNELS):
        raise ValueError(f"Gate did not learn every expected channel: {gate_classes}")
    gate_cal_raw = gate_cal_raw[:, [gate_classes.index(channel) for channel in CHANNELS]]
    gate_temperature = _fit_temperature(
        gate_cal_raw, meta_cal["channel_regime"].astype(str).to_numpy()
    )

    cal_raw = _predict_deployable_estimators(
        x_cal,
        global_model=global_model,
        gate=gate,
        experts=experts,
        gate_temperature=gate_temperature,
    )
    test_raw = _predict_deployable_estimators(
        x_test,
        global_model=global_model,
        gate=gate,
        experts=experts,
        gate_temperature=gate_temperature,
    )

    calibrators = {
        model_name: PlattMap(seed).fit(cal_raw[model_name], y_cal)
        for model_name in ("global_lr", "soft_mixture")
    }

    calibration_predictions: dict[str, np.ndarray] = {}
    test_predictions: dict[str, np.ndarray] = {}
    for model_name in ("global_lr", "soft_mixture"):
        calibration_predictions[f"{model_name}_raw"] = cal_raw[model_name]
        test_predictions[f"{model_name}_raw"] = test_raw[model_name]
        calibration_predictions[f"{model_name}_platt"] = calibrators[model_name].predict(
            cal_raw[model_name]
        )
        test_predictions[f"{model_name}_platt"] = calibrators[model_name].predict(
            test_raw[model_name]
        )

    fitted_objects = {
        "global_model": global_model,
        "gate": gate,
        "experts": experts,
        "gate_temperature": gate_temperature,
        "platt_calibrators": calibrators,
        "channels": CHANNELS,
        "gate_features": GATE_FEATURES,
    }
    return calibration_predictions, test_predictions, fitted_objects


def _fixed_rule_decisions(features: pd.DataFrame, rule: Any) -> np.ndarray:
    decisions: list[str] = []
    for row in features.to_dict(orient="records"):
        # A fixed rule that does not retry is interpreted as proceeding on the
        # assumption that the step completed (implicit ACCEPT).
        decisions.append(
            Decision.RECOVER.value if rule.should_retry(row) else Decision.ACCEPT.value
        )
    return np.asarray(decisions, dtype=object)


def _two_way_cost_decisions(
    probabilities: np.ndarray,
    recovery_success_probability: float,
    costs: CostProfile,
) -> np.ndarray:
    """Minimize expected cost over ACCEPT/RECOVER, deliberately without safety."""
    return np.asarray(
        [
            select_decision(
                float(probability),
                recovery_success_probability,
                costs=costs,
                allowed_decisions=(Decision.ACCEPT, Decision.RECOVER),
            ).decision.value
            for probability in probabilities
        ],
        dtype=object,
    )


def _safe_three_way_decisions(
    probabilities: np.ndarray,
    recovery_success_probability: float,
    costs: CostProfile,
) -> np.ndarray:
    """Apply the production-style safety gate for unprotected create-record actions."""
    return np.asarray(
        [
            select_safe_decision(
                float(probability),
                recovery_success_probability,
                Replayability.NON_IDEMPOTENT_UNPROTECTED,
                costs=costs,
                safe_reconciliation_available=True,
                safe_compensation_available=False,
            ).decision.value
            for probability in probabilities
        ],
        dtype=object,
    )


def evaluate_decision_vector(
    decisions: Iterable[str],
    first_attempt_committed: Iterable[int | bool],
    retry_uniforms: Iterable[float],
    recovery_success_probability: float,
    *,
    costs: CostProfile = DEFAULT_COST_PROFILE,
    commit_probabilities: Iterable[float] | None = None,
) -> dict[str, Any]:
    """Evaluate one policy on non-idempotent actions with at most one retry.

    ``first_attempt_committed`` and ``retry_uniforms`` are evaluator-only.
    The policy decision itself must already have been computed from observations
    and, where applicable, the estimator probability only.
    """
    q = _validate_q_values((recovery_success_probability,))[0]
    decision_array = np.asarray(list(decisions), dtype=object)
    first = np.asarray(list(first_attempt_committed), dtype=int)
    uniforms = np.asarray(list(retry_uniforms), dtype=float)

    if decision_array.ndim != 1 or first.ndim != 1 or uniforms.ndim != 1:
        raise ValueError("decisions, labels, and retry uniforms must be one-dimensional")
    if not (len(decision_array) == len(first) == len(uniforms)) or len(first) == 0:
        raise ValueError("decisions, labels, and retry uniforms must have equal non-zero lengths")
    if not set(np.unique(decision_array)).issubset({item.value for item in Decision}):
        raise ValueError("decisions contain an unknown outcome")
    if not set(np.unique(first)).issubset({0, 1}):
        raise ValueError("first_attempt_committed must contain only binary values")
    if not np.isfinite(uniforms).all() or np.any((uniforms < 0.0) | (uniforms >= 1.0)):
        raise ValueError("retry uniforms must be finite values in [0, 1)")

    retry = decision_array == Decision.RECOVER.value
    accept = decision_array == Decision.ACCEPT.value
    abstain = decision_array == Decision.ABSTAIN.value
    retry_succeeds = uniforms < q
    successful_retry = retry & retry_succeeds
    duplicate = first.astype(bool) & successful_retry
    final_committed = first.astype(bool) | successful_retry
    initial_noncommit = ~first.astype(bool)
    unnecessary_retry = retry & first.astype(bool)
    recovered_after_noncommit = initial_noncommit & successful_retry
    failed_recovery_after_noncommit = initial_noncommit & retry & ~retry_succeeds
    false_success_accept = accept & initial_noncommit

    n = int(len(first))
    n_accept = int(accept.sum())
    n_recover = int(retry.sum())
    n_abstain = int(abstain.sum())
    n_noncommit = int(initial_noncommit.sum())
    n_duplicate_actions = int(duplicate.sum())
    n_recovered = int(recovered_after_noncommit.sum())
    n_false_accept = int(false_success_accept.sum())

    # Realized evaluator-side cost under the simulated retry outcomes.
    realized = np.zeros(n, dtype=float)
    realized[accept & initial_noncommit] += costs.false_success
    realized[abstain] += costs.abstention
    realized[retry] += costs.recovery_attempt
    realized[duplicate] += costs.duplicate_side_effect
    realized[failed_recovery_after_noncommit] += costs.failed_recovery

    result: dict[str, Any] = {
        "logical_actions": n,
        "first_attempt_committed_actions": int(first.sum()),
        "first_attempt_not_committed_actions": n_noncommit,
        "accept_actions": n_accept,
        "recover_actions": n_recover,
        "abstain_actions": n_abstain,
        "accept_rate": n_accept / n,
        "retry_rate": n_recover / n,
        "abstention_rate": n_abstain / n,
        "task_completed_actions": int(final_committed.sum()),
        "task_completion_rate": float(final_committed.mean()),
        "unresolved_actions": int((~final_committed).sum()),
        "unresolved_action_rate": float((~final_committed).mean()),
        "actions_with_duplicate_side_effects": n_duplicate_actions,
        "duplicate_action_rate": n_duplicate_actions / n,
        "total_duplicate_records": n_duplicate_actions,
        "unnecessary_retries_after_first_commit": int(unnecessary_retry.sum()),
        "unnecessary_retry_rate_per_action": float(unnecessary_retry.mean()),
        "unnecessary_retry_fraction_of_retries": (
            float(unnecessary_retry.sum() / n_recover) if n_recover else 0.0
        ),
        "successful_recoveries_after_noncommit": n_recovered,
        "recovery_success_rate_given_initial_noncommit": (
            n_recovered / n_noncommit if n_noncommit else None
        ),
        "failed_recoveries_after_noncommit": int(failed_recovery_after_noncommit.sum()),
        "false_success_accepts": n_false_accept,
        "false_success_rate_among_accepts": (
            n_false_accept / n_accept if n_accept else None
        ),
        "mean_attempts_per_action": float(1.0 + retry.mean()),
        "mean_realized_cost": float(realized.mean()),
    }

    if commit_probabilities is not None:
        p = np.asarray(list(commit_probabilities), dtype=float)
        if p.shape != (n,) or not np.isfinite(p).all() or np.any((p < 0.0) | (p > 1.0)):
            raise ValueError("commit_probabilities must align with actions and be in [0, 1]")
        expected_accept = (1.0 - p) * costs.false_success
        expected_recover = (
            costs.recovery_attempt
            + p * q * costs.duplicate_side_effect
            + (1.0 - p) * (1.0 - q) * costs.failed_recovery
        )
        expected_abstain = np.full(n, costs.abstention, dtype=float)
        selected_expected = np.select(
            [accept, retry, abstain],
            [expected_accept, expected_recover, expected_abstain],
            default=np.nan,
        )
        result["mean_model_expected_decision_cost"] = float(np.mean(selected_expected))
    else:
        result["mean_model_expected_decision_cost"] = None

    return result


def run_experiment(
    dataset_dir: Path,
    output_dir: Path,
    *,
    seed: int = 20261208,
    trees: int = 400,
    bins: int = 10,
    q_values: Iterable[float] = DEFAULT_Q_VALUES,
    costs: CostProfile = DEFAULT_COST_PROFILE,
) -> dict[str, Any]:
    q_values = _validate_q_values(q_values)
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {output_dir}. Choose a fresh --output path."
        )
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {dataset_dir}")

    x_test, y_test, meta_test = load_split(str(dataset_dir), "test")
    if "action_type" not in meta_test.columns:
        raise ValueError("Test metadata must identify the simulated action_type")
    action_types = sorted(meta_test["action_type"].astype(str).unique().tolist())
    if action_types != [ACTION_TYPE]:
        raise ValueError(
            "This runner is designed specifically for the unprotected non-idempotent "
            f"create-record dataset; found action_type values: {action_types}"
        )

    _cal_predictions, predictions, fitted = fit_estimators_and_calibrators(
        dataset_dir, seed=seed, trees=trees
    )
    if set(predictions) != set(PROBABILITY_NAMES):
        raise RuntimeError(f"Unexpected estimator predictions: {sorted(predictions)}")

    # A single evaluator-only retry draw per test action is reused for all policies
    # and q values (common random numbers), enabling paired comparisons.
    retry_uniforms = np.random.default_rng(seed + 1_000_003).random(len(y_test))
    first_labels = np.asarray(y_test, dtype=int)
    rows: list[dict[str, Any]] = []
    prediction_frame = pd.DataFrame({
        "sample_id": meta_test["sample_id"].astype(str).to_numpy(),
        "committed_evaluator_only": first_labels,
        "channel_regime_evaluator_only": meta_test["channel_regime"].astype(str).to_numpy(),
        "commit_prior_setting_evaluator_only": meta_test["commit_prior_setting"].astype(str).to_numpy(),
        "action_type_evaluator_only": meta_test["action_type"].astype(str).to_numpy(),
    })
    for name, probability in predictions.items():
        prediction_frame[f"p_{name}"] = probability

    # Observation-only retry baselines do not consume estimator probabilities.
    for q in q_values:
        for fixed_policy in POLICIES:
            decisions = _fixed_rule_decisions(x_test, fixed_policy)
            metrics = evaluate_decision_vector(
                decisions, first_labels, retry_uniforms, q, costs=costs
            )
            rows.append({
                "q": q,
                "estimator": "observation_rules",
                "probability_variant": "not_used",
                "policy": fixed_policy.name,
                "unsafe_automatic_replay_comparator": fixed_policy.name != "no_retry",
                "replayability": Replayability.NON_IDEMPOTENT_UNPROTECTED.value,
                **metrics,
            })

        for prediction_name, probabilities in predictions.items():
            # Comparator: expected-cost accept/recover decision without an
            # abstention option and without the recovery-safety gate.
            threshold_decisions = _two_way_cost_decisions(probabilities, q, costs)
            threshold_metrics = evaluate_decision_vector(
                threshold_decisions, first_labels, retry_uniforms, q,
                costs=costs, commit_probabilities=probabilities,
            )
            rows.append({
                "q": q,
                "estimator": prediction_name.rsplit("_", 1)[0],
                "probability_variant": prediction_name.rsplit("_", 1)[1],
                "policy": "cost_threshold_without_abstention_ungated",
                "unsafe_automatic_replay_comparator": True,
                "replayability": Replayability.NON_IDEMPOTENT_UNPROTECTED.value,
                **threshold_metrics,
            })

            # Proposed policy: the actual dataset action is not replay-safe.
            safe_decisions = _safe_three_way_decisions(probabilities, q, costs)
            safe_metrics = evaluate_decision_vector(
                safe_decisions, first_labels, retry_uniforms, q,
                costs=costs, commit_probabilities=probabilities,
            )
            if np.any(safe_decisions == Decision.RECOVER.value):
                raise RuntimeError(
                    "Recovery-safety invariant violated for unprotected create-record action"
                )
            rows.append({
                "q": q,
                "estimator": prediction_name.rsplit("_", 1)[0],
                "probability_variant": prediction_name.rsplit("_", 1)[1],
                "policy": "proposed_cost_sensitive_three_way_safety_gated",
                "unsafe_automatic_replay_comparator": False,
                "replayability": Replayability.NON_IDEMPOTENT_UNPROTECTED.value,
                **safe_metrics,
            })

    output_dir.mkdir(parents=True, exist_ok=True)
    metrics_frame = pd.DataFrame(rows)
    metrics_frame.to_csv(output_dir / "policy_metrics.csv", index=False)
    prediction_frame.to_csv(
        output_dir / "test_predictions_evaluator_only.csv", index=False
    )

    report: dict[str, Any] = {
        "experiment": EXPERIMENT_NAME,
        "status": "exploratory_development_evaluation",
        "dataset": dataset_dir.name,
        "action_type": ACTION_TYPE,
        "replayability": Replayability.NON_IDEMPOTENT_UNPROTECTED.value,
        "seed": seed,
        "gate_trees": trees,
        "calibration": (
            "Gate temperature and separate Platt maps are fitted using the calibration split only. "
            "No test labels or test metadata are provided to estimator prediction functions."
        ),
        "estimators": ["global_lr", "soft_mixture"],
        "probability_variants": ["raw", "platt"],
        "recovery_success_probabilities": list(q_values),
        "cost_profile": {
            "false_success": costs.false_success,
            "duplicate_side_effect": costs.duplicate_side_effect,
            "recovery_attempt": costs.recovery_attempt,
            "failed_recovery": costs.failed_recovery,
            "abstention": costs.abstention,
        },
        "policies": metrics_frame.to_dict(orient="records"),
        "safety_interpretation": (
            "The proposed three-way policy uses the safety gate and therefore cannot automatically "
            "retry this unprotected non-idempotent create-record action. Legacy fixed-retry rules and "
            "the two-way cost-threshold policy are deliberately ungated diagnostic comparators only; "
            "they are unsafe for this action and are not deployment recommendations."
        ),
        "limitations": [
            "The Dataset v2 test split has already been inspected during exploratory model development; these results are not confirmatory.",
            "All evidence and outcomes are synthetic; no live Ruby GUI actions are executed.",
            "At most one retry is simulated per logical action.",
            "Retry success is an independent Bernoulli event with probability q; common random numbers are reused across policies and q settings.",
            "The action is an unprotected non-idempotent create-record operation; the proposed safety-gated policy consequently abstains rather than replaying.",
            "Read-only reconciliation and human-supervision workflows are recommended by the safety module but are not executed or assigned completion credit in this runner.",
            "The channel regime is used as a supervised gate target during model fitting and calibration, but is not an estimator input at inference.",
        ],
    }
    (output_dir / "decision_policy_report.json").write_text(
        json.dumps(_json_safe(report), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    files_to_hash = [
        "dataset_manifest.json",
        "train_features.csv", "train_labels.csv", "train_metadata.csv",
        "calibration_features.csv", "calibration_labels.csv", "calibration_metadata.csv",
        "test_features.csv", "test_labels.csv", "test_metadata.csv",
    ]
    dataset_hashes = {
        name: _sha256(dataset_dir / name)
        for name in files_to_hash
        if (dataset_dir / name).exists()
    }
    manifest = {
        "experiment": EXPERIMENT_NAME,
        "status": "exploratory_development_evaluation",
        "seed": seed,
        "trees": trees,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
        "dataset_directory_argument": str(dataset_dir),
        "dataset_sha256": dataset_hashes,
        "recovery_success_probabilities": list(q_values),
        "common_random_numbers": True,
        "max_retries_per_logical_action": 1,
        "test_split_usage": "Evaluation only; already used for exploratory development; not confirmatory.",
        "agent_visible_model_features": [
            "execution_status", "confirmation_status", "postcondition_state",
            "observation_age_ms", "time_since_action_ms", "evidence_source",
        ],
        "evaluator_only_fields": [
            "committed", "channel_regime", "commit_prior_setting", "action_type",
        ],
        "outputs": [
            "policy_metrics.csv",
            "test_predictions_evaluator_only.csv",
            "decision_policy_report.json",
            "run_manifest.json",
            "decision_policy_models.joblib",
        ],
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(_json_safe(manifest), indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    joblib.dump(fitted, output_dir / "decision_policy_models.joblib")

    return {
        "experiment": EXPERIMENT_NAME,
        "status": "exploratory_development_evaluation",
        "output_dir": str(output_dir),
        "test_actions": int(len(y_test)),
        "metric_rows": int(len(metrics_frame)),
        "policies": sorted(metrics_frame["policy"].unique().tolist()),
        "estimators": sorted(metrics_frame["estimator"].unique().tolist()),
        "warning": "These results use the previously inspected Dataset v2 test split and are not confirmatory.",
    }


def _parse_q_values(value: str) -> tuple[float, ...]:
    try:
        return tuple(float(part.strip()) for part in value.split(",") if part.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError("q values must be comma-separated numbers") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=20261208)
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--q-values", type=_parse_q_values, default=DEFAULT_Q_VALUES)
    args = parser.parse_args()
    result = run_experiment(
        args.dataset,
        args.output,
        seed=args.seed,
        trees=args.trees,
        q_values=args.q_values,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
