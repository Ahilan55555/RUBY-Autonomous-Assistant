"""Exploratory diagnosis of heterogeneous post-action evidence relationships.

This is a development diagnostic, not a final held-out evaluation. The v1 test
split has already been inspected in prior experiments and must not be described
as an untouched final test set.

Models:
- global_lr_all: existing logistic regression using all declared features
- global_lr_no_postcondition: global LR after removing postcondition_state
- global_lr_age_interactions: LR with observable age-band interactions
- global_random_forest: nonlinear global baseline
- oracle_conditioned_lr: separate LR models trained/evaluated within each hidden
  channel group. Hidden channel metadata is used only to select rows for this
  evaluator-side diagnostic; it is never included as a predictive feature.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from research.commitment_verification.dataset.schema import FEATURES
from research.commitment_verification.estimation.model import build_base_model, load_split

CATEGORICAL = [
    "execution_status",
    "confirmation_status",
    "postcondition_state",
    "evidence_source",
]
NUMERIC = ["observation_age_ms", "time_since_action_ms"]
CHANNELS = ("healthy", "degraded", "outage", "stale")


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _metrics(y_true: np.ndarray, probabilities: np.ndarray, bins: int = 10) -> dict[str, Any]:
    y = np.asarray(y_true, dtype=int)
    p = np.clip(np.asarray(probabilities, dtype=float), 1e-8, 1.0 - 1e-8)
    if len(y) == 0:
        raise ValueError("Cannot evaluate an empty subset")
    if len(np.unique(y)) != 2:
        return {
            "samples": int(len(y)),
            "commit_prevalence": float(np.mean(y)),
            "roc_auc": None,
            "pr_auc_average_precision": None,
            "brier_score": float(brier_score_loss(y, p)),
            "log_loss": float(log_loss(y, p, labels=[0, 1])),
            "ece": _ece(y, p, bins),
            "accuracy_at_0_5": float(accuracy_score(y, p >= 0.5)),
            "balanced_accuracy_at_0_5": None,
        }
    hard = (p >= 0.5).astype(int)
    return {
        "samples": int(len(y)),
        "commit_prevalence": float(np.mean(y)),
        "roc_auc": float(roc_auc_score(y, p)),
        "pr_auc_average_precision": float(average_precision_score(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "ece": _ece(y, p, bins),
        "accuracy_at_0_5": float(accuracy_score(y, hard)),
        "balanced_accuracy_at_0_5": float(balanced_accuracy_score(y, hard)),
    }


def _ece(y: np.ndarray, p: np.ndarray, bins: int) -> float:
    edges = np.linspace(0.0, 1.0, bins + 1)
    ece = 0.0
    for index in range(bins):
        if index == bins - 1:
            mask = (p >= edges[index]) & (p <= edges[index + 1])
        else:
            mask = (p >= edges[index]) & (p < edges[index + 1])
        if np.any(mask):
            ece += float(mask.mean()) * abs(float(p[mask].mean()) - float(y[mask].mean()))
    return float(ece)


def _pipeline(categorical: list[str], numeric: list[str], seed: int) -> Pipeline:
    transform = ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical),
            ("numeric", StandardScaler(), numeric),
        ],
        remainder="drop",
    )
    return Pipeline(
        steps=[
            ("preprocess", transform),
            ("classifier", LogisticRegression(max_iter=3000, solver="lbfgs", random_state=seed)),
        ]
    )


def _with_age_interactions(
    train: pd.DataFrame, test: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, list[float]]:
    """Add observable age quantiles and evidence×age interactions.

    Quantile cut points are estimated from training observations only and then
    reused unchanged for test observations. No hidden channel labels are used.
    """
    train_out = train.copy()
    test_out = test.copy()
    train_age = pd.to_numeric(train_out["observation_age_ms"], errors="raise").to_numpy()
    internal = np.unique(np.quantile(train_age, [0.20, 0.40, 0.60, 0.80])).tolist()
    train_out, test_out = _add_age_band_and_interactions(train_out, internal), _add_age_band_and_interactions(test_out, internal)
    return train_out, test_out, [float(value) for value in internal]


def _add_age_band_and_interactions(frame: pd.DataFrame, internal_edges: list[float]) -> pd.DataFrame:
    out = frame.copy()
    age = pd.to_numeric(out["observation_age_ms"], errors="raise").to_numpy()
    band_ids = np.digitize(age, np.asarray(internal_edges, dtype=float), right=True)
    bands = np.asarray([f"age_q{value}" for value in band_ids], dtype=object)
    out["observable_age_band"] = bands
    for field in ("postcondition_state", "execution_status", "confirmation_status"):
        out[f"{field}_by_age"] = out[field].astype(str).to_numpy() + "__" + bands
    return out


def _record(
    rows: list[dict[str, Any]],
    model_name: str,
    scope: str,
    y: np.ndarray,
    p: np.ndarray,
    bins: int,
) -> None:
    row: dict[str, Any] = {"model": model_name, "scope": scope}
    row.update(_metrics(y, p, bins=bins))
    rows.append(row)


def run_diagnostic(dataset_dir: Path, output_dir: Path, seed: int = 20261206, bins: int = 10, trees: int = 400) -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    x_train, y_train, meta_train = load_split(str(dataset_dir), "train")
    x_test, y_test, meta_test = load_split(str(dataset_dir), "test")
    if len(x_train) != len(meta_train) or len(x_test) != len(meta_test):
        raise ValueError("Feature and metadata row counts do not match")

    results: list[dict[str, Any]] = []
    prediction_frame = pd.DataFrame({"sample_id": meta_test.index.astype(str)})
    # metadata index is not guaranteed to be reset by all pandas readers; use
    # the source CSV keys to retain exact alignment for prediction artifacts.
    test_features_file = dataset_dir / "test_features.csv"
    prediction_frame["sample_id"] = pd.read_csv(test_features_file, usecols=["sample_id"])["sample_id"].astype(str)

    # M1: existing global LR using all declared evidence features.
    m1 = build_base_model(seed=seed)
    m1.fit(x_train, y_train)
    p1 = m1.predict_proba(x_test)[:, 1]
    prediction_frame["p_global_lr_all"] = p1
    _record(results, "global_lr_all", "overall", y_test, p1, bins)
    for channel in CHANNELS:
        mask = meta_test["channel_regime"].to_numpy() == channel
        _record(results, "global_lr_all", f"channel:{channel}", y_test[mask], p1[mask], bins)

    # M2: global LR without the postcondition feature.
    x_train_no_post = x_train.drop(columns=["postcondition_state"])
    x_test_no_post = x_test.drop(columns=["postcondition_state"])
    m2 = _pipeline(
        [column for column in CATEGORICAL if column != "postcondition_state"],
        NUMERIC,
        seed,
    )
    m2.fit(x_train_no_post, y_train)
    p2 = m2.predict_proba(x_test_no_post)[:, 1]
    prediction_frame["p_global_lr_no_postcondition"] = p2
    _record(results, "global_lr_no_postcondition", "overall", y_test, p2, bins)
    for channel in CHANNELS:
        mask = meta_test["channel_regime"].to_numpy() == channel
        _record(results, "global_lr_no_postcondition", f"channel:{channel}", y_test[mask], p2[mask], bins)

    # M4: global LR with interactions using observable age, fitted without
    # consulting channel metadata. All cut points are learned from train only.
    x_train_inter, x_test_inter, age_edges = _with_age_interactions(x_train, x_test)
    interaction_cats = CATEGORICAL + [
        "observable_age_band",
        "postcondition_state_by_age",
        "execution_status_by_age",
        "confirmation_status_by_age",
    ]
    m4 = _pipeline(interaction_cats, NUMERIC, seed)
    m4.fit(x_train_inter, y_train)
    p4 = m4.predict_proba(x_test_inter)[:, 1]
    prediction_frame["p_global_lr_age_interactions"] = p4
    _record(results, "global_lr_age_interactions", "overall", y_test, p4, bins)
    for channel in CHANNELS:
        mask = meta_test["channel_regime"].to_numpy() == channel
        _record(results, "global_lr_age_interactions", f"channel:{channel}", y_test[mask], p4[mask], bins)

    # M5: nonlinear global RF baseline, still using only observable features.
    rf_transform = ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
            ("numeric", "passthrough", NUMERIC),
        ],
        remainder="drop",
    )
    m5 = Pipeline(
        steps=[
            ("preprocess", rf_transform),
            ("classifier", RandomForestClassifier(
                n_estimators=trees,
                min_samples_leaf=8,
                max_features="sqrt",
                random_state=seed,
                n_jobs=-1,
            )),
        ]
    )
    m5.fit(x_train, y_train)
    p5 = m5.predict_proba(x_test)[:, 1]
    prediction_frame["p_global_random_forest"] = p5
    _record(results, "global_random_forest", "overall", y_test, p5, bins)
    for channel in CHANNELS:
        mask = meta_test["channel_regime"].to_numpy() == channel
        _record(results, "global_random_forest", f"channel:{channel}", y_test[mask], p5[mask], bins)

    # M3: evaluator-only channel-conditioned diagnostic. The hidden channel
    # selects rows but is never fed to a classifier as a feature.
    channel_models: dict[str, Any] = {}
    for channel in CHANNELS:
        train_mask = meta_train["channel_regime"].to_numpy() == channel
        test_mask = meta_test["channel_regime"].to_numpy() == channel
        if train_mask.sum() < 20 or len(np.unique(y_train[train_mask])) != 2:
            continue
        model = _pipeline(CATEGORICAL, NUMERIC, seed)
        model.fit(x_train.loc[train_mask], y_train[train_mask])
        probabilities = model.predict_proba(x_test.loc[test_mask])[:, 1]
        channel_models[channel] = {
            "train_samples": int(train_mask.sum()),
            "test_samples": int(test_mask.sum()),
            "uses_hidden_channel_as_feature": False,
            "hidden_channel_used_for_evaluator_subset_selection": True,
        }
        _record(results, f"oracle_conditioned_lr:{channel}", f"channel:{channel}", y_test[test_mask], probabilities, bins)
        if channel == "outage":
            prediction_frame.loc[test_mask, "p_oracle_outage_lr"] = probabilities

    report = {
        "experiment": "evidence_heterogeneity_diagnostic_v1",
        "seed": seed,
        "dataset_path": str(dataset_dir),
        "evaluation_role": "exploratory development diagnostic; the v1 test split has already been inspected and is not an untouched final test set",
        "samples": {"train": int(len(y_train)), "test": int(len(y_test))},
        "model_definitions": {
            "global_lr_all": "Existing global logistic regression using all six declared features.",
            "global_lr_no_postcondition": "Global logistic regression after removing postcondition_state.",
            "global_lr_age_interactions": "Global logistic regression with observable age quantile bands and evidence-by-age categorical interactions; age cut points fit on training data only.",
            "global_random_forest": f"Random forest with {trees} trees and min_samples_leaf=8, using only the six observable features.",
            "oracle_conditioned_lr": "Separate channel-specific logistic regressions. Hidden channel metadata selects evaluator subsets only and is not a predictive feature; diagnostic only, not deployable without a channel detector.",
        },
        "age_interaction_quantile_edges_ms_fit_on_train": age_edges,
        "oracle_channel_diagnostics": channel_models,
        "feature_leakage_policy": "No label or hidden metadata is passed as a predictive feature. Channel metadata is used only for evaluator-side subgroup selection and oracle-conditioned diagnostics.",
        "limitations": [
            "Synthetic generator assumptions only; not real-world performance.",
            "The current v1 test split has already informed prior analysis and must be treated as development data.",
            "Model comparisons on this split are exploratory; final claims require a new untouched evaluation dataset/seed after model design is frozen.",
            "No probability calibration is performed in this diagnostic; it compares raw model probability outputs.",
        ],
        "metrics": results,
    }

    prediction_frame.to_csv(output_dir / "test_predictions_diagnostic.csv", index=False)
    with (output_dir / "diagnostic_metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    (output_dir / "diagnostic_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    hashes = {}
    for filename in (
        "train_features.csv", "train_labels.csv", "train_metadata.csv",
        "test_features.csv", "test_labels.csv", "test_metadata.csv",
    ):
        hashes[filename] = _hash_file(dataset_dir / filename)
    manifest = {
        "experiment": report["experiment"],
        "seed": seed,
        "scikit_learn_version": sklearn.__version__,
        "dataset_file_sha256": hashes,
        "outputs": ["diagnostic_report.json", "diagnostic_metrics.csv", "test_predictions_diagnostic.csv"],
        "warning": report["limitations"],
    }
    (output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--trees", type=int, default=400)
    args = parser.parse_args()
    report = run_diagnostic(args.dataset, args.output, args.seed, args.bins, args.trees)
    print(json.dumps({
        "experiment": report["experiment"],
        "evaluation_role": report["evaluation_role"],
        "overall": [row for row in report["metrics"] if row["scope"] == "overall"],
        "outage": [row for row in report["metrics"] if row["scope"] == "channel:outage"],
        "outputs": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
