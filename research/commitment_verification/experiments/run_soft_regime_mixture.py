"""Exploratory soft mixture-of-experts for post-action commitment estimation.

The hidden communication regime is used only as a training target for the gate,
for partitioning training rows into experts, and for evaluator-only subgroup/oracle
analysis. It is never an input feature at inference.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from scipy.optimize import minimize_scalar
from scipy.special import logit, softmax
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    log_loss,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from research.commitment_verification.estimation.model import load_split, select_model_features

CHANNELS = ("degraded", "healthy", "outage", "stale")
GATE_FEATURES = ("execution_status", "confirmation_status", "postcondition_state")
CATEGORICAL_FEATURES = (
    "execution_status", "confirmation_status", "postcondition_state", "evidence_source"
)
NUMERIC_FEATURES = ("observation_age_ms", "time_since_action_ms")
ALL_FEATURES = (*CATEGORICAL_FEATURES, *NUMERIC_FEATURES)
MODEL_NAMES = ("global_lr", "soft_mixture", "hard_mixture", "oracle_mixture")


def _make_commitment_model(seed: int) -> Pipeline:
    prep = ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), list(CATEGORICAL_FEATURES)),
            ("numeric", StandardScaler(), list(NUMERIC_FEATURES)),
        ],
        remainder="drop",
    )
    return Pipeline([
        ("preprocess", prep),
        ("classifier", LogisticRegression(solver="lbfgs", max_iter=3000, random_state=seed)),
    ])


def _make_gate(seed: int, trees: int) -> Pipeline:
    prep = ColumnTransformer(
        [("categorical", OneHotEncoder(handle_unknown="ignore"), list(GATE_FEATURES))],
        remainder="drop",
    )
    clf = RandomForestClassifier(
        n_estimators=trees,
        min_samples_leaf=10,
        class_weight=None,
        random_state=seed,
        n_jobs=-1,
    )
    return Pipeline([("preprocess", prep), ("classifier", clf)])


def _safe_logit(p: np.ndarray) -> np.ndarray:
    return logit(np.clip(np.asarray(p, dtype=float), 1e-6, 1.0 - 1e-6)).reshape(-1, 1)


class PlattMap:
    """One-dimensional Platt mapping fitted on the dedicated calibration split."""
    def __init__(self, seed: int = 20261207):
        self.model = LogisticRegression(C=1e3, solver="lbfgs", max_iter=3000, random_state=seed)

    def fit(self, probabilities: np.ndarray, labels: np.ndarray) -> "PlattMap":
        self.model.fit(_safe_logit(probabilities), np.asarray(labels, dtype=int))
        return self

    def predict(self, probabilities: np.ndarray) -> np.ndarray:
        return np.clip(self.model.predict_proba(_safe_logit(probabilities))[:, 1], 0.0, 1.0)


def _fit_temperature(probabilities: np.ndarray, labels: np.ndarray) -> float:
    """Fit a single multiclass temperature using calibration rows only."""
    p = np.clip(np.asarray(probabilities, dtype=float), 1e-8, 1.0)
    y = np.asarray(labels)
    classes = np.asarray(CHANNELS)
    indices = np.array([int(np.where(classes == value)[0][0]) for value in y], dtype=int)
    logits = np.log(p)

    def objective(temp: float) -> float:
        calibrated = softmax(logits / temp, axis=1)
        return float(-np.mean(np.log(np.clip(calibrated[np.arange(len(y)), indices], 1e-12, 1.0))))

    result = minimize_scalar(objective, bounds=(0.25, 4.0), method="bounded")
    return float(result.x)


def _temperature_scale(probabilities: np.ndarray, temperature: float) -> np.ndarray:
    p = np.clip(np.asarray(probabilities, dtype=float), 1e-8, 1.0)
    return softmax(np.log(p) / float(temperature), axis=1)


def _ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    y = np.asarray(y, dtype=int)
    p = np.asarray(p, dtype=float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    total = 0.0
    for i in range(bins):
        mask = (p >= edges[i]) & (p < edges[i + 1] if i < bins - 1 else p <= edges[i + 1])
        if mask.any():
            total += float(mask.mean()) * abs(float(p[mask].mean()) - float(y[mask].mean()))
    return total


def binary_metrics(y: np.ndarray, p: np.ndarray, bins: int = 10) -> dict[str, float | int]:
    y = np.asarray(y, dtype=int)
    p = np.clip(np.asarray(p, dtype=float), 1e-8, 1.0 - 1e-8)
    pred = (p >= 0.5).astype(int)
    result: dict[str, float | int] = {
        "samples": int(len(y)),
        "commit_prevalence": float(y.mean()),
        "brier_score": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "ece": _ece(y, p, bins),
        "accuracy_at_0_5": float(accuracy_score(y, pred)),
        "balanced_accuracy_at_0_5": float(balanced_accuracy_score(y, pred)),
    }
    result["roc_auc"] = float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else float("nan")
    result["pr_auc_average_precision"] = float(average_precision_score(y, p)) if len(np.unique(y)) == 2 else float("nan")
    return result


def fit_models(
    x_train: pd.DataFrame,
    y_train: np.ndarray,
    meta_train: pd.DataFrame,
    *, seed: int = 20261207, trees: int = 400,
) -> tuple[Pipeline, Pipeline, dict[str, Pipeline]]:
    x = select_model_features(x_train)
    y = np.asarray(y_train, dtype=int)
    regimes = meta_train["channel_regime"].astype(str).to_numpy()
    unknown = set(regimes) - set(CHANNELS)
    if unknown:
        raise ValueError(f"Unexpected channel regimes: {sorted(unknown)}")

    global_model = _make_commitment_model(seed)
    global_model.fit(x, y)

    gate = _make_gate(seed, trees)
    gate.fit(x.loc[:, list(GATE_FEATURES)], regimes)

    experts: dict[str, Pipeline] = {}
    for channel in CHANNELS:
        mask = regimes == channel
        if mask.sum() < 30 or len(np.unique(y[mask])) < 2:
            raise ValueError(f"Insufficient training examples/classes for expert {channel!r}")
        expert = _make_commitment_model(seed)
        expert.fit(x.loc[mask], y[mask])
        experts[channel] = expert

    return global_model, gate, experts


def predict_strategies(
    x: pd.DataFrame,
    meta: pd.DataFrame,
    global_model: Pipeline,
    gate: Pipeline,
    experts: dict[str, Pipeline],
    gate_temperature: float,
) -> tuple[dict[str, np.ndarray], np.ndarray]:
    features = select_model_features(x)
    gate_raw = gate.predict_proba(features.loc[:, list(GATE_FEATURES)])
    gate_classes = list(gate.named_steps["classifier"].classes_)
    if set(gate_classes) != set(CHANNELS):
        raise ValueError(f"Gate did not learn all regimes: {gate_classes}")
    gate_raw = gate_raw[:, [gate_classes.index(c) for c in CHANNELS]]
    gate_probs = _temperature_scale(gate_raw, gate_temperature)

    expert_probs = np.column_stack([experts[c].predict_proba(features)[:, 1] for c in CHANNELS])
    soft = np.sum(gate_probs * expert_probs, axis=1)
    hard_index = np.argmax(gate_probs, axis=1)
    hard = expert_probs[np.arange(len(features)), hard_index]

    true_regimes = meta["channel_regime"].astype(str).to_numpy()
    oracle_index = np.array([CHANNELS.index(c) for c in true_regimes], dtype=int)
    oracle = expert_probs[np.arange(len(features)), oracle_index]

    global_raw = global_model.predict_proba(features)[:, 1]
    return {
        "global_lr": global_raw,
        "soft_mixture": soft,
        "hard_mixture": hard,
        "oracle_mixture": oracle,
    }, gate_probs


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _evaluate_grouped(
    rows: list[dict[str, Any]], y: np.ndarray, probabilities: dict[str, np.ndarray],
    groups: dict[str, np.ndarray], bins: int,
) -> None:
    for scope, values in groups.items():
        for value in sorted(pd.unique(values).tolist()):
            mask = np.asarray(values) == value
            for model_name, p in probabilities.items():
                try:
                    metrics = binary_metrics(y[mask], p[mask], bins)
                except ValueError:
                    continue
                rows.append({"scope": scope, "group": str(value), "model": model_name, **metrics})


def run(dataset_dir: Path, output_dir: Path, *, seed: int, trees: int, bins: int) -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    x_train, y_train, meta_train = load_split(str(dataset_dir), "train")
    x_cal, y_cal, meta_cal = load_split(str(dataset_dir), "calibration")
    x_test, y_test, meta_test = load_split(str(dataset_dir), "test")

    global_model, gate, experts = fit_models(
        x_train, y_train, meta_train, seed=seed, trees=trees
    )

    # Fit gate temperature on calibration data, using channel labels only as gate targets.
    gate_raw_cal = gate.predict_proba(select_model_features(x_cal).loc[:, list(GATE_FEATURES)])
    gate_classes = list(gate.named_steps["classifier"].classes_)
    gate_raw_cal = gate_raw_cal[:, [gate_classes.index(c) for c in CHANNELS]]
    gate_temp = _fit_temperature(gate_raw_cal, meta_cal["channel_regime"].astype(str).to_numpy())

    # Commitment calibration is fitted on the separate calibration split.
    cal_raw, _ = predict_strategies(
        x_cal, meta_cal, global_model, gate, experts, gate_temp
    )
    calibrators = {
        name: PlattMap(seed).fit(probability, y_cal)
        for name, probability in cal_raw.items()
    }

    test_raw, gate_test = predict_strategies(
        x_test, meta_test, global_model, gate, experts, gate_temp
    )
    test_all = {}
    for name, raw in test_raw.items():
        test_all[f"{name}_raw"] = raw
        test_all[f"{name}_platt"] = calibrators[name].predict(raw)

    report_rows: list[dict[str, Any]] = []
    for name, probability in test_all.items():
        report_rows.append({"scope": "overall", "group": "all", "model": name, **binary_metrics(y_test, probability, bins)})

    groups = {
        "channel_regime": meta_test["channel_regime"].astype(str).to_numpy(),
        "commit_prior_setting": meta_test["commit_prior_setting"].astype(str).to_numpy(),
    }
    _evaluate_grouped(report_rows, y_test, test_all, groups, bins)

    channel_metrics = {
        "samples": int(len(y_test)),
        "accuracy": float(accuracy_score(
            meta_test["channel_regime"].astype(str),
            np.asarray(CHANNELS)[np.argmax(gate_test, axis=1)],
        )),
        "balanced_accuracy": float(balanced_accuracy_score(
            meta_test["channel_regime"].astype(str),
            np.asarray(CHANNELS)[np.argmax(gate_test, axis=1)],
        )),
        "macro_f1": float(f1_score(
            meta_test["channel_regime"].astype(str),
            np.asarray(CHANNELS)[np.argmax(gate_test, axis=1)],
            labels=list(CHANNELS), average="macro", zero_division=0,
        )),
        "log_loss_temperature_scaled": float(log_loss(
            meta_test["channel_regime"].astype(str), gate_test,
            labels=list(CHANNELS),
        )),
        "temperature": gate_temp,
    }

    predictions = pd.DataFrame({
        "sample_id": pd.read_csv(dataset_dir / "test_features.csv")["sample_id"].astype(str),
        "committed_evaluator_only": y_test,
        "channel_regime_evaluator_only": meta_test["channel_regime"].astype(str),
        "commit_prior_setting_evaluator_only": meta_test["commit_prior_setting"].astype(str),
    })
    for name, probability in test_raw.items():
        predictions[f"p_{name}_raw"] = probability
        predictions[f"p_{name}_platt"] = test_all[f"{name}_platt"]
    for i, channel in enumerate(CHANNELS):
        predictions[f"p_channel_{channel}"] = gate_test[:, i]
    predictions.to_csv(output_dir / "test_predictions_evaluator_only.csv", index=False)
    pd.DataFrame(report_rows).to_csv(output_dir / "metrics.csv", index=False)

    hashes = {}
    for filename in [
        "dataset_manifest.json", "train_features.csv", "train_labels.csv", "train_metadata.csv",
        "calibration_features.csv", "calibration_labels.csv", "calibration_metadata.csv",
        "test_features.csv", "test_labels.csv", "test_metadata.csv",
    ]:
        path = dataset_dir / filename
        hashes[filename] = _sha256(path)

    report = {
        "experiment": "soft_regime_mixture_of_experts_v1",
        "role": "exploratory development experiment; the supplied v2 dataset has already been examined",
        "seed": seed,
        "trees": trees,
        "bins": bins,
        "channels": list(CHANNELS),
        "gate_features": list(GATE_FEATURES),
        "expert_features": list(ALL_FEATURES),
        "gate_training": "Random forest trained on training features with hidden channel labels as supervision; channel labels are never input features.",
        "experts_training": "One logistic-regression commitment expert per channel, trained on training rows selected by evaluation-only channel metadata.",
        "routing": "Soft mixture marginalizes expert commitment probabilities using temperature-scaled gate probabilities. Hard routing is a comparator; oracle routing uses true channel only as an evaluator upper-bound diagnostic.",
        "calibration": "Gate temperature and separate Platt maps are fitted on the calibration split only. Test split is not used for fitting or calibration.",
        "channel_gate_test_metrics": channel_metrics,
        "metrics": report_rows,
        "dataset_sha256": hashes,
        "limitations": [
            "Synthetic dataset only; no real GUI observations are evaluated.",
            "The oracle mixture is not deployable and is included only as an evaluator diagnostic.",
            "The hidden channel is a simulator variable, not an asserted real-world taxonomy.",
            "The v2 test split has already been used for exploratory development and is not confirmatory.",
            "Per-channel experts may have unequal sample sizes; inspect subgroup counts and uncertainty.",
        ],
    }
    (output_dir / "mixture_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    manifest = {
        "experiment": report["experiment"], "seed": seed, "trees": trees, "bins": bins,
        "python": platform.python_version(), "numpy": np.__version__,
        "pandas": pd.__version__, "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__, "dataset_directory_argument": str(dataset_dir),
        "dataset_sha256": hashes,
        "outputs": ["mixture_report.json", "metrics.csv", "test_predictions_evaluator_only.csv"],
    }
    (output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    joblib.dump({"global_model": global_model, "gate": gate, "experts": experts,
                 "gate_temperature": gate_temp, "platt_calibrators": calibrators,
                 "channels": CHANNELS, "gate_features": GATE_FEATURES, "expert_features": ALL_FEATURES},
                output_dir / "mixture_models.joblib")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261207)
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--bins", type=int, default=10)
    args = parser.parse_args()
    result = run(args.dataset, args.output, seed=args.seed, trees=args.trees, bins=args.bins)
    print(json.dumps({
        "experiment": result["experiment"],
        "channel_gate_test_metrics": result["channel_gate_test_metrics"],
        "outputs": str(args.output),
        "note": "Inspect metrics.csv for overall and subgroup model comparisons.",
    }, indent=2))


if __name__ == "__main__":
    main()
