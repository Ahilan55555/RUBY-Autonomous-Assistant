"""Run an exploratory age-feature ablation for commitment estimation.

Uses the existing v1 train/test splits. Hidden metadata is used only by the
 evaluator to report subgroup metrics; it is never passed to a model.
The v1 test split has already been inspected and is development data, not a
fresh confirmatory test set.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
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
from sklearn.base import BaseEstimator, TransformerMixin

from research.commitment_verification.estimation.model import build_base_model, load_split

CATEGORICAL = (
    "execution_status",
    "confirmation_status",
    "postcondition_state",
    "evidence_source",
)
AGE_COLUMNS = ("observation_age_ms", "time_since_action_ms")
ALL_COLUMNS = (*CATEGORICAL, *AGE_COLUMNS)


class AgeEvidenceInteractionTransformer(BaseEstimator, TransformerMixin):
    """One-hot evidence plus standardized log-age and evidence x age products."""

    def fit(self, X: pd.DataFrame, y: Any = None):
        self._validate_frame(X)
        self.categories_ = {
            col: tuple(sorted(X[col].astype(str).unique().tolist()))
            for col in CATEGORICAL
        }
        age = np.log1p(X.loc[:, AGE_COLUMNS].to_numpy(dtype=float))
        self.age_mean_ = age.mean(axis=0)
        self.age_scale_ = age.std(axis=0)
        self.age_scale_[self.age_scale_ == 0] = 1.0
        self.cat_width_ = sum(len(v) for v in self.categories_.values())
        return self

    @staticmethod
    def _validate_frame(X: pd.DataFrame):
        missing = set(ALL_COLUMNS) - set(X.columns)
        extra = set(X.columns) - set(ALL_COLUMNS)
        if missing or extra:
            raise ValueError(
                f"Unexpected estimator feature schema; missing={sorted(missing)}, "
                f"extra={sorted(extra)}"
            )
        numeric = X.loc[:, AGE_COLUMNS].to_numpy(dtype=float)
        if not np.isfinite(numeric).all() or (numeric < 0).any():
            raise ValueError("Age features must be finite, non-negative values")
        if X.loc[:, CATEGORICAL].isna().any().any():
            raise ValueError("Categorical evidence features cannot be missing")

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        self._validate_frame(X)
        blocks = []
        for col in CATEGORICAL:
            values = X[col].astype(str).to_numpy()
            cats = self.categories_[col]
            block = np.column_stack([values == category for category in cats]).astype(float)
            blocks.append(block)
        cat = np.concatenate(blocks, axis=1)
        age = np.log1p(X.loc[:, AGE_COLUMNS].to_numpy(dtype=float))
        age = (age - self.age_mean_) / self.age_scale_
        interactions = (cat[:, :, None] * age[:, None, :]).reshape(len(X), -1)
        return np.concatenate([cat, age, interactions], axis=1)


def _model_age_interactions(seed: int) -> Pipeline:
    return Pipeline([
        ("features", AgeEvidenceInteractionTransformer()),
        ("classifier", LogisticRegression(solver="lbfgs", max_iter=3000, random_state=seed)),
    ])


def _model_no_age(seed: int) -> Pipeline:
    prep = ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore"), list(CATEGORICAL)),
    ], remainder="drop")
    return Pipeline([
        ("preprocess", prep),
        ("classifier", LogisticRegression(solver="lbfgs", max_iter=3000, random_state=seed)),
    ])


def _model_forest(seed: int, trees: int) -> Pipeline:
    prep = ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore"), list(CATEGORICAL)),
        ("numeric", "passthrough", list(AGE_COLUMNS)),
    ])
    return Pipeline([
        ("preprocess", prep),
        ("classifier", RandomForestClassifier(
            n_estimators=trees,
            max_features="sqrt",
            min_samples_leaf=2,
            random_state=seed,
            n_jobs=-1,
        )),
    ])


def permute_age_pair(frame: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Break row-wise age/evidence alignment while preserving age-pair values."""
    out = frame.copy()
    order = np.random.default_rng(seed).permutation(len(out))
    out.loc[:, list(AGE_COLUMNS)] = frame.iloc[order].loc[:, list(AGE_COLUMNS)].to_numpy()
    return out


def expected_calibration_error(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0.0, 1.0, bins + 1)
    ece = 0.0
    for i in range(bins):
        mask = (p >= edges[i]) & ((p < edges[i + 1]) if i < bins - 1 else (p <= edges[i + 1]))
        if mask.any():
            ece += mask.mean() * abs(float(p[mask].mean()) - float(y[mask].mean()))
    return float(ece)


def calculate_metrics(y: np.ndarray, p: np.ndarray, bins: int = 10) -> dict[str, Any]:
    p = np.clip(np.asarray(p, dtype=float), 1e-7, 1 - 1e-7)
    y = np.asarray(y, dtype=int)
    if len(np.unique(y)) < 2:
        auc = ap = None
    else:
        auc = float(roc_auc_score(y, p))
        ap = float(average_precision_score(y, p))
    pred = (p >= 0.5).astype(int)
    return {
        "samples": int(len(y)),
        "commit_prevalence": float(y.mean()) if len(y) else None,
        "roc_auc": auc,
        "pr_auc_average_precision": ap,
        "brier_score": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "ece": expected_calibration_error(y, p, bins=bins),
        "accuracy_at_0_5": float(accuracy_score(y, pred)),
        "balanced_accuracy_at_0_5": float(balanced_accuracy_score(y, pred)),
    }


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(dataset: Path, output: Path, seed: int = 20261206, trees: int = 400, bins: int = 10):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output}")
    output.mkdir(parents=True, exist_ok=True)

    x_train, y_train, _meta_train = load_split(str(dataset), "train")
    x_test, y_test, meta_test = load_split(str(dataset), "test")
    # load_split validates alignment and removes sample_id from model inputs.
    # Keep the real test IDs separately for evaluator output only.
    test_feature_file = pd.read_csv(dataset / "test_features.csv")
    test_sample_ids = test_feature_file["sample_id"].astype(str).to_numpy()
    if len(test_sample_ids) != len(x_test):
        raise ValueError("Test sample IDs do not align with loaded test rows")
    train = x_train.loc[:, list(ALL_COLUMNS)].copy()
    test = x_test.loc[:, list(ALL_COLUMNS)].copy()

    # The paired age permutation uses the same operation on train and test but
    # independent deterministic permutations. Marginal age-pair distributions
    # are preserved while their alignment to the evidence rows is destroyed.
    train_shuffled = permute_age_pair(train, seed + 1)
    test_shuffled = permute_age_pair(test, seed + 2)

    models = {
        "global_lr_all": (build_base_model(seed), train, test),
        "global_lr_no_age": (_model_no_age(seed), train, test),
        "global_lr_age_interactions": (_model_age_interactions(seed), train, test),
        "global_lr_age_interactions_shuffled_age": (
            _model_age_interactions(seed), train_shuffled, test_shuffled
        ),
        "global_random_forest": (_model_forest(seed, trees), train, test),
    }

    prediction_rows: list[dict[str, Any]] = []
    metric_rows: list[dict[str, Any]] = []
    report: dict[str, Any] = {
        "experiment": "evidence_age_ablation_v1",
        "role": "exploratory development analysis; v1 test split is not an untouched confirmatory test set",
        "seed": seed,
        "trees": trees,
        "ece_bins": bins,
        "model_inputs": list(ALL_COLUMNS),
        "excluded_evaluator_metadata": ["channel_regime", "commit_prior_setting", "simulation_seed"],
        "models": {},
    }

    for name, (model, model_train, model_test) in models.items():
        model.fit(model_train, y_train)
        p = model.predict_proba(model_test)[:, 1]
        report["models"][name] = {"overall": calculate_metrics(y_test, p, bins)}
        metric_rows.append({"model": name, "scope": "overall", **report["models"][name]["overall"]})
        for field in ("channel_regime", "commit_prior_setting"):
            group_report = {}
            for group_value, indices in meta_test.groupby(field).groups.items():
                # pandas group indices retain the original row index from CSV.
                idx = np.asarray(list(indices), dtype=int)
                y_group = y_test[idx]
                p_group = p[idx]
                m = calculate_metrics(y_group, p_group, bins)
                group_report[str(group_value)] = m
                metric_rows.append({"model": name, "scope": field, "group": str(group_value), **m})
            report["models"][name][field] = group_report

        # Store evaluator-only metadata alongside predictions for post-hoc analysis.
        for row_idx, probability in enumerate(p):
            prediction_rows.append({
                "sample_id": str(test_sample_ids[row_idx]),
                "committed": int(y_test[row_idx]),
                "model": name,
                "predicted_probability": float(probability),
                "channel_regime_evaluator_only": str(meta_test.iloc[row_idx]["channel_regime"]),
                "commit_prior_setting_evaluator_only": str(meta_test.iloc[row_idx]["commit_prior_setting"]),
            })

    pd.DataFrame(metric_rows).to_csv(output / "age_ablation_metrics.csv", index=False)
    pd.DataFrame(prediction_rows).to_csv(output / "age_ablation_predictions_evaluator_only.csv", index=False)
    (output / "age_ablation_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    manifest = {
        "experiment": report["experiment"],
        "seed": seed,
        "trees": trees,
        "ece_bins": bins,
        "dataset_directory": str(dataset),
        "dataset_file_sha256": {
            name: _sha256(dataset / name)
            for name in (
                "train_features.csv", "train_labels.csv", "train_metadata.csv",
                "test_features.csv", "test_labels.csv", "test_metadata.csv",
            )
        },
        "note": "Predictions file is evaluator-only because it includes ground-truth labels and hidden subgroup metadata. Do not feed it to any estimator.",
    }
    (output / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "experiment": report["experiment"],
        "models": list(report["models"].keys()),
        "output": str(output),
        "overall": [row for row in metric_rows if row["scope"] == "overall"],
        "warning": report["role"],
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--bins", type=int, default=10)
    args = parser.parse_args()
    run(args.dataset, args.output, args.seed, args.trees, args.bins)


if __name__ == "__main__":
    main()
