"""Train, Platt-calibrate, and evaluate the first commitment estimator.

Protocol:
  * training split: fit the logistic-regression base estimator;
  * calibration split: fit a one-dimensional Platt sigmoid map;
  * test split: evaluate once, without using test labels for fitting.

Evaluation metadata (hidden prior and channel regime) is used only for subgroup
reporting after predictions have been produced. It is never passed to the model.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn

from research.commitment_verification.estimation.metrics import (
    grouped_probability_metrics,
    probability_metrics,
)
from research.commitment_verification.estimation.model import (
    CalibratedCommitmentEstimator,
    load_split,
    select_model_features,
)

EXPERIMENT_NAME = "logistic_commitment_estimator_with_platt_calibration_v1"


def _json_value(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"Cannot serialize {type(value).__name__}")


def run_experiment(
    dataset_dir: Path,
    output_dir: Path,
    *,
    seed: int = 20261206,
    n_bins: int = 10,
) -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")

    x_train, y_train, train_metadata = load_split(str(dataset_dir), "train")
    x_cal, y_cal, cal_metadata = load_split(str(dataset_dir), "calibration")
    x_test, y_test, test_metadata = load_split(str(dataset_dir), "test")

    # Explicit schema validation makes it difficult to accidentally pass IDs,
    # labels, or hidden evaluator metadata to the estimator.
    x_train = select_model_features(x_train)
    x_cal = select_model_features(x_cal)
    x_test = select_model_features(x_test)

    estimator = CalibratedCommitmentEstimator.fit(
        x_train,
        y_train,
        x_cal,
        y_cal,
        seed=seed,
    )

    p_cal_raw = estimator.predict_raw_proba(x_cal)
    p_calibrated = estimator.predict_calibrated_proba(x_cal)
    p_test_raw = estimator.predict_raw_proba(x_test)
    p_test_calibrated = estimator.predict_calibrated_proba(x_test)

    # Prior-only baseline is fitted on training prevalence, not on calibration
    # or test labels. It provides a simple no-feature probability reference.
    training_prevalence = float(y_train.mean())
    p_test_prior = np.full(len(y_test), training_prevalence, dtype=float)

    test_metrics = {
        "prior_only_training_prevalence": probability_metrics(y_test, p_test_prior, n_bins=n_bins),
        "logistic_regression_raw": probability_metrics(y_test, p_test_raw, n_bins=n_bins),
        "logistic_regression_platt_calibrated": probability_metrics(
            y_test, p_test_calibrated, n_bins=n_bins
        ),
    }

    # Group metadata is evaluator-only and only used after predictions exist.
    metadata_groups: dict[str, dict[str, Any]] = {}
    for group_column in ("commit_prior_setting", "channel_regime"):
        if group_column not in test_metadata.columns:
            continue
        groups = test_metadata[group_column].astype(str).to_numpy()
        metadata_groups[group_column] = {
            "logistic_regression_raw": grouped_probability_metrics(
                y_test, p_test_raw, groups, n_bins=n_bins
            ),
            "logistic_regression_platt_calibrated": grouped_probability_metrics(
                y_test, p_test_calibrated, groups, n_bins=n_bins
            ),
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    predictions = pd.DataFrame(
        {
            "sample_id": pd.read_csv(dataset_dir / "test_features.csv")["sample_id"].astype(str),
            "committed": y_test,
            "p_prior_only": p_test_prior,
            "p_logistic_raw": p_test_raw,
            "p_logistic_platt_calibrated": p_test_calibrated,
        }
    )
    predictions.to_csv(output_dir / "test_predictions.csv", index=False)

    artifact = {
        "estimator": estimator,
        "feature_columns": list(x_train.columns),
        "calibration_method": "Platt scaling (logistic regression on base-model logits)",
        "seed": seed,
    }
    joblib.dump(artifact, output_dir / "commitment_estimator.joblib")

    try:
        dataset_manifest = json.loads((dataset_dir / "dataset_manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read dataset_manifest.json in {dataset_dir}") from exc

    dataset_hashes = {}
    for filename in (
        "dataset_manifest.json",
        "train_features.csv", "train_labels.csv",
        "calibration_features.csv", "calibration_labels.csv",
        "test_features.csv", "test_labels.csv",
    ):
        digest = hashlib.sha256((dataset_dir / filename).read_bytes()).hexdigest()
        dataset_hashes[filename] = digest

    report: dict[str, Any] = {
        "experiment": EXPERIMENT_NAME,
        "seed": seed,
        "software_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
            "joblib": joblib.__version__,
        },
        "dataset_sha256": dataset_hashes,
        "dataset": dataset_manifest.get("dataset"),
        "dataset_generator_version": dataset_manifest.get("generator_version"),
        "split_sizes": {
            "train": int(len(y_train)),
            "calibration": int(len(y_cal)),
            "test": int(len(y_test)),
        },
        "model": {
            "base_estimator": "OneHotEncoder + StandardScaler + LogisticRegression",
            "calibration_method": "Platt scaling using calibration split only",
            "calibration_parameters": estimator.calibration_parameters(),
            "base_logistic_regression_parameters": estimator.base_model.named_steps["classifier"].get_params(),
            "platt_logistic_regression_parameters": estimator.calibration_model.get_params(),
            "training_prevalence_for_prior_baseline": training_prevalence,
            "feature_columns": list(x_train.columns),
            "excluded_from_model_inputs": [
                "sample_id",
                "committed",
                "split",
                "simulation_seed",
                "channel_regime",
                "commit_prior_setting",
                "action_type",
            ],
            "test_set_used_for_fitting_or_calibration": False,
        },
        "calibration_split_diagnostic": {
            "raw": probability_metrics(y_cal, p_cal_raw, n_bins=n_bins),
            "after_platt_fit_on_same_calibration_split": probability_metrics(
                y_cal, p_calibrated, n_bins=n_bins
            ),
            "warning": "Calibration-split metrics are descriptive/in-sample for the fitted calibrator; use test metrics for final claims.",
        },
        "test_metrics": test_metrics,
        "test_subgroup_metrics_evaluator_only": metadata_groups,
        "interpretation_limitations": [
            "The dataset is synthetic and reflects the generator's probability assumptions, not an empirical GUI-agent distribution.",
            "The test set uses the same family of channel and prior-generation mechanisms as training and calibration, although its random seed is independent.",
            "Subgroup metadata is used only for evaluator reporting and must not be supplied to the online estimator.",
            "This evaluates probability estimation on one simulated non-idempotent create-record action type only.",
        ],
    }
    (output_dir / "estimator_report.json").write_text(
        json.dumps(report, indent=2, default=_json_value) + "\n", encoding="utf-8"
    )
    (output_dir / "run_manifest.json").write_text(
        json.dumps(
            {
                "experiment": EXPERIMENT_NAME,
                "seed": seed,
                "n_bins": n_bins,
                "dataset_path_argument": str(dataset_dir),
                "software_versions": {
                    "python": platform.python_version(),
                    "numpy": np.__version__,
                    "pandas": pd.__version__,
                    "scikit_learn": sklearn.__version__,
                    "joblib": joblib.__version__,
                },
                "dataset_sha256": dataset_hashes,
                "outputs": [
                    "estimator_report.json",
                    "test_predictions.csv",
                    "commitment_estimator.joblib",
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True, help="Directory containing train/calibration/test CSV files")
    parser.add_argument("--output", type=Path, required=True, help="New or empty output directory")
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--bins", type=int, default=10)
    args = parser.parse_args()
    if args.bins < 2:
        parser.error("--bins must be at least 2")

    report = run_experiment(args.dataset, args.output, seed=args.seed, n_bins=args.bins)
    print(json.dumps(report["test_metrics"], indent=2))
    print(f"\nOutputs written to: {args.output}")


if __name__ == "__main__":
    main()
