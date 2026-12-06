"""Classification and probability-calibration metrics for commitment estimates."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    log_loss,
    roc_auc_score,
)


def reliability_bins(
    labels: np.ndarray,
    probabilities: np.ndarray,
    *,
    n_bins: int = 10,
) -> list[dict[str, float | int]]:
    y = np.asarray(labels, dtype=int)
    p = np.asarray(probabilities, dtype=float)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bins: list[dict[str, float | int]] = []
    for index in range(n_bins):
        lower, upper = float(edges[index]), float(edges[index + 1])
        if index == n_bins - 1:
            mask = (p >= lower) & (p <= upper)
        else:
            mask = (p >= lower) & (p < upper)
        count = int(mask.sum())
        if count == 0:
            continue
        bins.append(
            {
                "bin": index,
                "lower": lower,
                "upper": upper,
                "count": count,
                "mean_predicted_probability": float(p[mask].mean()),
                "observed_commit_rate": float(y[mask].mean()),
            }
        )
    return bins


def expected_calibration_error(
    labels: np.ndarray,
    probabilities: np.ndarray,
    *,
    n_bins: int = 10,
) -> float:
    y = np.asarray(labels, dtype=int)
    p = np.asarray(probabilities, dtype=float)
    bins = reliability_bins(y, p, n_bins=n_bins)
    return float(
        sum(
            int(item["count"]) / len(y)
            * abs(float(item["observed_commit_rate"]) - float(item["mean_predicted_probability"]))
            for item in bins
        )
    )


def probability_metrics(
    labels: np.ndarray,
    probabilities: np.ndarray,
    *,
    n_bins: int = 10,
) -> dict[str, float | int | list[dict[str, float | int]]]:
    y = np.asarray(labels, dtype=int)
    p = np.clip(np.asarray(probabilities, dtype=float), 1e-12, 1.0 - 1e-12)
    if len(y) == 0 or len(y) != len(p):
        raise ValueError("Labels and probabilities must have the same non-zero length")
    if len(np.unique(y)) != 2:
        raise ValueError("Metrics require both commitment classes")
    if not np.isfinite(p).all():
        raise ValueError("Predicted probabilities contain non-finite values")

    return {
        "samples": int(len(y)),
        "commit_prevalence": float(y.mean()),
        "roc_auc": float(roc_auc_score(y, p)),
        "pr_auc_average_precision": float(average_precision_score(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "ece": expected_calibration_error(y, p, n_bins=n_bins),
        "accuracy_at_0_5": float(accuracy_score(y, p >= 0.5)),
        "balanced_accuracy_at_0_5": float(balanced_accuracy_score(y, p >= 0.5)),
        "reliability_bins": reliability_bins(y, p, n_bins=n_bins),
    }


def grouped_probability_metrics(
    labels: np.ndarray,
    probabilities: np.ndarray,
    groups: np.ndarray,
    *,
    n_bins: int = 10,
    min_group_size: int = 30,
) -> dict[str, dict[str, float | int]]:
    y = np.asarray(labels, dtype=int)
    p = np.asarray(probabilities, dtype=float)
    g = np.asarray(groups).astype(str)
    result: dict[str, dict[str, float | int]] = {}
    for value in sorted(set(g.tolist())):
        mask = g == value
        if int(mask.sum()) < min_group_size or len(np.unique(y[mask])) != 2:
            continue
        metrics = probability_metrics(y[mask], p[mask], n_bins=n_bins)
        metrics.pop("reliability_bins", None)
        result[value] = metrics  # type: ignore[assignment]
    return result
