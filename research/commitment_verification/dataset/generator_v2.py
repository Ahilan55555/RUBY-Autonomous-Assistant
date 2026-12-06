"""Generate v2 synthetic evidence with channel-independent observation ages.

Version 2 removes the channel-specific age ranges used by evidence_dataset_v1.
All channel regimes draw observation ages from the same common distribution.
Postcondition reliability still decreases with observation age through an
explicit freshness multiplier. The hidden channel still affects other evidence
and the baseline postcondition reliability, but age itself is not a channel ID.

This is a controlled synthetic stress-test design, not a measured GUI-agent
observation model.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

from research.commitment_verification.dataset.schema import FEATURES, LABELS, METADATA, SPLITS
from research.commitment_verification.dataset.generator import (
    CHANNELS,
    CHANNEL_ACCURACY,
    CHANNEL_MISSINGNESS,
    CONFIRMATION_DISTRIBUTIONS,
    EXECUTION_DISTRIBUTIONS,
    SOURCE_ACCURACY,
    SOURCE_WEIGHTS,
    _weighted_choice,
    _write_csv,
    COMMIT_PRIORS,
)

GENERATOR_VERSION = "evidence_dataset_v2_age_overlap"
DATASET_NAME = "synthetic_post_action_commitment_evidence_v2_age_overlap"
ACTION_TYPE = "non_idempotent_create_record"
COMMON_AGE_RANGE_MS = (100, 30_000)
FRESHNESS_MULTIPLIER_RANGE = (1.0, 0.65)


def freshness_multiplier(observation_age_ms: int) -> float:
    """Linear reliability multiplier from 1.0 (fresh) to 0.65 (old)."""
    low, high = COMMON_AGE_RANGE_MS
    fresh, old = FRESHNESS_MULTIPLIER_RANGE
    if not low <= observation_age_ms <= high:
        raise ValueError(
            f"observation_age_ms must be within [{low}, {high}], got {observation_age_ms}"
        )
    progress = (observation_age_ms - low) / (high - low)
    return fresh + (old - fresh) * progress


def _sample_one_v2(
    rng: random.Random,
    *,
    sample_id: str,
    split: str,
    seed: int,
    commit_prior: float,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    committed = rng.random() < commit_prior
    channel = _weighted_choice(rng, CHANNELS)
    source = _weighted_choice(rng, SOURCE_WEIGHTS)

    execution_status = _weighted_choice(
        rng, EXECUTION_DISTRIBUTIONS[(committed, channel)]
    )
    confirmation_status = _weighted_choice(
        rng, CONFIRMATION_DISTRIBUTIONS[(committed, channel)]
    )

    # Crucial v2 change: age distribution is identical across all hidden channels.
    observation_age_ms = rng.randint(*COMMON_AGE_RANGE_MS)
    time_since_action_ms = observation_age_ms + rng.randint(100, 1_500)

    is_missing = rng.random() < CHANNEL_MISSINGNESS[channel]
    if is_missing:
        postcondition_state = "unavailable"
    else:
        effective_accuracy = min(
            0.995,
            CHANNEL_ACCURACY[channel]
            * SOURCE_ACCURACY[source]
            * freshness_multiplier(observation_age_ms),
        )
        observed_matches_truth = rng.random() < effective_accuracy
        observed_present = committed if observed_matches_truth else not committed
        postcondition_state = "present" if observed_present else "absent"

    features = {
        "sample_id": sample_id,
        "execution_status": execution_status,
        "confirmation_status": confirmation_status,
        "postcondition_state": postcondition_state,
        "observation_age_ms": observation_age_ms,
        "time_since_action_ms": time_since_action_ms,
        "evidence_source": source,
    }
    label = {"sample_id": sample_id, "committed": int(committed)}
    metadata = {
        "sample_id": sample_id,
        "split": split,
        "simulation_seed": seed,
        "channel_regime": channel,
        "commit_prior_setting": f"{commit_prior:.2f}",
        "action_type": ACTION_TYPE,
    }
    return features, label, metadata


def generate_dataset_v2(
    output_dir: Path,
    *,
    samples_per_split: int = 6_000,
    seed: int = 20261207,
) -> dict[str, Any]:
    if samples_per_split < 30:
        raise ValueError("samples_per_split must be >= 30 to cover the prior settings")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    split_counts: dict[str, dict[str, Any]] = {}
    split_seeds = {
        "train": seed + 101,
        "calibration": seed + 202,
        "test": seed + 303,
    }

    for split in SPLITS:
        split_seed = split_seeds[split]
        rng = random.Random(split_seed)
        feature_rows: list[dict[str, Any]] = []
        label_rows: list[dict[str, Any]] = []
        metadata_rows: list[dict[str, Any]] = []

        base = samples_per_split // len(COMMIT_PRIORS)
        remainder = samples_per_split % len(COMMIT_PRIORS)
        quotas = [base + (1 if i < remainder else 0) for i in range(len(COMMIT_PRIORS))]
        index = 0
        for prior, count in zip(COMMIT_PRIORS, quotas):
            for _ in range(count):
                index += 1
                sample_id = f"{split}-{index:07d}"
                feature, label, meta = _sample_one_v2(
                    rng,
                    sample_id=sample_id,
                    split=split,
                    seed=split_seed,
                    commit_prior=prior,
                )
                feature_rows.append(feature)
                label_rows.append(label)
                metadata_rows.append(meta)

        order = list(range(samples_per_split))
        rng.shuffle(order)
        feature_rows = [feature_rows[i] for i in order]
        label_rows = [label_rows[i] for i in order]
        metadata_rows = [metadata_rows[i] for i in order]

        _write_csv(output_dir / f"{split}_features.csv", ("sample_id", *FEATURES), feature_rows)
        _write_csv(output_dir / f"{split}_labels.csv", ("sample_id", *LABELS), label_rows)
        _write_csv(output_dir / f"{split}_metadata.csv", ("sample_id", *METADATA), metadata_rows)

        class_counts = Counter(row["committed"] for row in label_rows)
        split_counts[split] = {
            "samples": len(feature_rows),
            "committed": class_counts[1],
            "not_committed": class_counts[0],
            "simulation_seed": split_seed,
            "features_file": f"{split}_features.csv",
            "labels_file": f"{split}_labels.csv",
            "metadata_file": f"{split}_metadata.csv",
        }

    manifest = {
        "dataset": DATASET_NAME,
        "generator_version": GENERATOR_VERSION,
        "base_seed": seed,
        "split_strategy": "independent RNG seeds for train, calibration, and test; each split balances three hidden prior strata",
        "samples_per_split": samples_per_split,
        "total_samples": samples_per_split * len(SPLITS),
        "action_type": ACTION_TYPE,
        "feature_columns": list(FEATURES),
        "label_columns": list(LABELS),
        "evaluation_only_metadata_columns": list(METADATA),
        "hidden_commit_prior_settings": list(COMMIT_PRIORS),
        "age_design": {
            "distribution": "uniform integer distribution shared by every hidden channel regime",
            "common_range_ms": list(COMMON_AGE_RANGE_MS),
            "channel_independent": True,
            "time_since_action_design": "observation_age_ms plus an independent uniform 100-1500 ms delay",
            "freshness_multiplier": "linear from 1.0 at 100 ms to 0.65 at 30000 ms",
        },
        "postcondition_design": {
            "effective_accuracy": "channel_accuracy * source_accuracy * freshness_multiplier(age)",
            "hidden_channel_still_affects_baseline_reliability": True,
            "missingness_still_depends_on_hidden_channel": True,
        },
        "separation_rule": "Features, labels, and evaluation metadata are separate. sample_id is a join key, not a model feature. Hidden channel, prior, and commitment labels must never be estimator inputs.",
        "limitations": [
            "Synthetic controlled data, not measured observations from real GUI agents.",
            "The shared uniform age distribution and linear freshness multiplier are explicit design assumptions.",
            "The hidden channel still affects execution, confirmation, postcondition baseline accuracy, and missingness.",
            "Only one non-idempotent create-record action type is represented.",
        ],
        "splits": split_counts,
    }
    (output_dir / "dataset_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples-per-split", type=int, default=6_000)
    parser.add_argument("--seed", type=int, default=20261207)
    args = parser.parse_args()
    manifest = generate_dataset_v2(
        args.output,
        samples_per_split=args.samples_per_split,
        seed=args.seed,
    )
    print(json.dumps(manifest, indent=2))
    print(f"\nDataset written to: {args.output}")


if __name__ == "__main__":
    main()
