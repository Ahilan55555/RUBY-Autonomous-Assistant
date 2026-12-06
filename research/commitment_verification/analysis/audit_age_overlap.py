"""Evaluator-only audit of whether observation age predicts hidden channel."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.dummy import DummyClassifier


def run_audit(dataset_dir: Path, seed: int = 20261207) -> dict:
    features = pd.read_csv(dataset_dir / "test_features.csv")
    metadata = pd.read_csv(dataset_dir / "test_metadata.csv")
    merged = features.merge(metadata, on="sample_id", validate="one_to_one")

    x = merged[["observation_age_ms"]]
    y = merged["channel_regime"]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)

    model = RandomForestClassifier(
        n_estimators=300,
        min_samples_leaf=10,
        random_state=seed,
        n_jobs=-1,
    )
    baseline = DummyClassifier(strategy="most_frequent")
    scores = cross_validate(
        model, x, y, cv=cv,
        scoring={"accuracy": "accuracy", "balanced_accuracy": "balanced_accuracy"},
        n_jobs=1,
    )
    baseline_scores = cross_validate(
        baseline, x, y, cv=cv,
        scoring={"accuracy": "accuracy", "balanced_accuracy": "balanced_accuracy"},
        n_jobs=1,
    )

    summary = merged.groupby("channel_regime")["observation_age_ms"].agg(
        ["count", "mean", "std", "min", "median", "max"]
    ).reset_index()

    return {
        "experiment": "age_channel_leakage_audit_v1",
        "scope": "evaluator-only diagnostic; hidden channel is the target and is never a commitment-model feature",
        "samples": int(len(merged)),
        "age_only_random_forest_5fold": {
            "accuracy_mean": float(scores["test_accuracy"].mean()),
            "accuracy_std": float(scores["test_accuracy"].std()),
            "balanced_accuracy_mean": float(scores["test_balanced_accuracy"].mean()),
            "balanced_accuracy_std": float(scores["test_balanced_accuracy"].std()),
        },
        "majority_class_baseline_5fold": {
            "accuracy_mean": float(baseline_scores["test_accuracy"].mean()),
            "balanced_accuracy_mean": float(baseline_scores["test_balanced_accuracy"].mean()),
        },
        "age_distribution_by_channel": summary.to_dict(orient="records"),
        "warning": "This evaluates only whether age reveals the simulated channel. It does not establish real-world freshness validity.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261207)
    args = parser.parse_args()
    report = run_audit(args.dataset, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
