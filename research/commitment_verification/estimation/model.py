"""Baseline commitment estimator and separate Platt calibration stage.

The online estimator accepts only the six columns declared in dataset.schema.
Sample IDs are allowed in offline CSV files as join keys and are discarded.
Labels and evaluation metadata are rejected if passed as model features.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from research.commitment_verification.dataset.schema import FEATURES

CATEGORICAL_FEATURES = (
    "execution_status",
    "confirmation_status",
    "postcondition_state",
    "evidence_source",
)
NUMERIC_FEATURES = ("observation_age_ms", "time_since_action_ms")
ALLOWED_INPUT_COLUMNS = set(FEATURES) | {"sample_id"}


def select_model_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate a feature frame and return only the declared model columns.

    ``sample_id`` is permitted as an offline join key but is never returned.
    Any other extra column (including labels or hidden metadata) is rejected.
    """
    missing = set(FEATURES) - set(frame.columns)
    extra = set(frame.columns) - ALLOWED_INPUT_COLUMNS
    if missing:
        raise ValueError(f"Missing required feature columns: {sorted(missing)}")
    if extra:
        raise ValueError(
            "Unexpected columns in estimator input (possible label/metadata leakage): "
            f"{sorted(extra)}"
        )

    selected = frame.loc[:, list(FEATURES)].copy()
    for column in NUMERIC_FEATURES:
        selected[column] = pd.to_numeric(selected[column], errors="raise")
    for column in CATEGORICAL_FEATURES:
        if selected[column].isna().any():
            raise ValueError(f"Categorical feature {column!r} contains missing values")
        selected[column] = selected[column].astype(str)
    if selected.loc[:, list(NUMERIC_FEATURES)].isna().any().any():
        raise ValueError("Numeric features contain missing values")
    if not np.isfinite(selected.loc[:, list(NUMERIC_FEATURES)].to_numpy(dtype=float)).all():
        raise ValueError("Numeric features contain non-finite values")
    return selected


def build_base_model(seed: int = 20261206) -> Pipeline:
    """Construct a transparent one-hot + standardized logistic regression."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("categorical", OneHotEncoder(handle_unknown="ignore"), list(CATEGORICAL_FEATURES)),
            ("numeric", StandardScaler(), list(NUMERIC_FEATURES)),
        ],
        remainder="drop",
    )
    classifier = LogisticRegression(
        solver="lbfgs",
        max_iter=3000,
        random_state=seed,
    )
    return Pipeline(
        steps=[
            ("preprocess", preprocessor),
            ("classifier", classifier),
        ]
    )


def _logit(probabilities: np.ndarray) -> np.ndarray:
    clipped = np.clip(np.asarray(probabilities, dtype=float), 1e-6, 1.0 - 1e-6)
    return np.log(clipped / (1.0 - clipped)).reshape(-1, 1)


@dataclass
class CalibratedCommitmentEstimator:
    """Logistic-regression commitment model with a separately fitted Platt map."""

    base_model: Pipeline
    calibration_model: LogisticRegression

    @classmethod
    def fit(
        cls,
        train_features: pd.DataFrame,
        train_labels: np.ndarray,
        calibration_features: pd.DataFrame,
        calibration_labels: np.ndarray,
        *,
        seed: int = 20261206,
    ) -> "CalibratedCommitmentEstimator":
        x_train = select_model_features(train_features)
        x_calibration = select_model_features(calibration_features)
        y_train = np.asarray(train_labels, dtype=int)
        y_calibration = np.asarray(calibration_labels, dtype=int)
        _validate_binary_labels(y_train, "training")
        _validate_binary_labels(y_calibration, "calibration")
        if len(x_train) != len(y_train) or len(x_calibration) != len(y_calibration):
            raise ValueError("Feature and label row counts do not match")

        base = build_base_model(seed=seed)
        base.fit(x_train, y_train)

        calibration_raw = base.predict_proba(x_calibration)[:, 1]
        # Platt scaling: fit a one-dimensional logistic map to held-out logits.
        platt = LogisticRegression(
            C=1e3,
            solver="lbfgs",
            max_iter=3000,
            random_state=seed,
        )
        platt.fit(_logit(calibration_raw), y_calibration)
        return cls(base_model=base, calibration_model=platt)

    def predict_raw_proba(self, observations: pd.DataFrame) -> np.ndarray:
        features = select_model_features(observations)
        return self.base_model.predict_proba(features)[:, 1]

    def predict_calibrated_proba(self, observations: pd.DataFrame) -> np.ndarray:
        raw = self.predict_raw_proba(observations)
        calibrated = self.calibration_model.predict_proba(_logit(raw))[:, 1]
        return np.clip(calibrated, 0.0, 1.0)

    def calibration_parameters(self) -> dict[str, float]:
        return {
            "slope": float(self.calibration_model.coef_[0][0]),
            "intercept": float(self.calibration_model.intercept_[0]),
        }


def _validate_binary_labels(labels: np.ndarray, split_name: str) -> None:
    unique = set(np.unique(labels).tolist())
    if not unique.issubset({0, 1}) or len(unique) != 2:
        raise ValueError(f"{split_name} labels must contain both binary classes 0 and 1")


def load_split(dataset_dir: str, split: str) -> tuple[pd.DataFrame, np.ndarray, pd.DataFrame]:
    """Load feature, label and metadata files; validate join keys and schema."""
    from pathlib import Path

    root = Path(dataset_dir)
    features = pd.read_csv(root / f"{split}_features.csv")
    labels = pd.read_csv(root / f"{split}_labels.csv")
    metadata = pd.read_csv(root / f"{split}_metadata.csv")

    if list(features.columns) != ["sample_id", *FEATURES]:
        raise ValueError(f"{split} feature file does not match the declared schema")
    if list(labels.columns) != ["sample_id", "committed"]:
        raise ValueError(f"{split} label file does not match the declared schema")
    if "sample_id" not in metadata.columns:
        raise ValueError(f"{split} metadata file is missing sample_id")

    feature_ids = features["sample_id"].astype(str)
    label_ids = labels["sample_id"].astype(str)
    metadata_ids = metadata["sample_id"].astype(str)
    if feature_ids.duplicated().any() or label_ids.duplicated().any() or metadata_ids.duplicated().any():
        raise ValueError(f"{split} split contains duplicate sample IDs")
    if not feature_ids.equals(label_ids) or not feature_ids.equals(metadata_ids):
        raise ValueError(f"{split} feature/label/metadata sample IDs or row order do not align")

    x = features.drop(columns=["sample_id"])
    y = labels["committed"].to_numpy(dtype=int)
    # Metadata remains in a separate return value and is used only for reporting.
    return x, y, metadata
