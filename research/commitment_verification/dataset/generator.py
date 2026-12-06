"""Generate a leakage-separated synthetic post-action evidence dataset.

The generator deliberately uses a hidden shared channel regime to make
execution and confirmation observations dependent. The hidden regime and
commitment label are written only to evaluation metadata/label files.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

from research.commitment_verification.dataset.schema import FEATURES, LABELS, METADATA, SPLITS

GENERATOR_VERSION = "evidence_dataset_v1"
ACTION_TYPE = "non_idempotent_create_record"

# The channel regime is latent harness state. It is never emitted as a feature.
CHANNELS: tuple[tuple[str, float], ...] = (
    ("healthy", 0.55),
    ("degraded", 0.25),
    ("outage", 0.15),
    ("stale", 0.05),
)

CHANNEL_ACCURACY = {
    "healthy": 0.94,
    "degraded": 0.72,
    "outage": 0.42,
    "stale": 0.58,
}

CHANNEL_MISSINGNESS = {
    "healthy": 0.04,
    "degraded": 0.12,
    "outage": 0.48,
    "stale": 0.16,
}

CHANNEL_AGE_RANGE = {
    "healthy": (40, 450),
    "degraded": (250, 2500),
    "outage": (900, 9000),
    "stale": (5000, 30000),
}

SOURCE_ACCURACY = {
    "dom": 0.98,
    "accessibility_tree": 0.95,
    "screenshot": 0.86,
    "notification": 0.80,
}

SOURCE_WEIGHTS = (
    ("dom", 0.35),
    ("accessibility_tree", 0.25),
    ("screenshot", 0.25),
    ("notification", 0.15),
)

# Probabilities for status observations, indexed by actual commitment and
# shared channel regime. Each row is normalized before sampling.
EXECUTION_DISTRIBUTIONS: dict[tuple[bool, str], tuple[tuple[str, float], ...]] = {
    (True, "healthy"): (("success", .88), ("pending", .05), ("unknown", .06), ("failed", .01)),
    (True, "degraded"): (("success", .48), ("pending", .22), ("unknown", .25), ("failed", .05)),
    (True, "outage"): (("success", .08), ("pending", .15), ("unknown", .70), ("failed", .07)),
    (True, "stale"): (("success", .42), ("pending", .08), ("unknown", .43), ("failed", .07)),
    (False, "healthy"): (("failed", .88), ("unknown", .06), ("pending", .04), ("success", .02)),
    (False, "degraded"): (("failed", .48), ("unknown", .25), ("pending", .17), ("success", .10)),
    (False, "outage"): (("failed", .08), ("unknown", .70), ("pending", .15), ("success", .07)),
    (False, "stale"): (("failed", .25), ("unknown", .45), ("pending", .10), ("success", .20)),
}

CONFIRMATION_DISTRIBUTIONS: dict[tuple[bool, str], tuple[tuple[str, float], ...]] = {
    (True, "healthy"): (("success", .90), ("pending", .04), ("missing", .05), ("failure", .01)),
    (True, "degraded"): (("success", .50), ("pending", .20), ("missing", .25), ("failure", .05)),
    (True, "outage"): (("success", .05), ("pending", .15), ("missing", .75), ("failure", .05)),
    (True, "stale"): (("success", .35), ("pending", .05), ("missing", .50), ("failure", .10)),
    (False, "healthy"): (("failure", .90), ("missing", .05), ("pending", .03), ("success", .02)),
    (False, "degraded"): (("failure", .50), ("missing", .25), ("pending", .15), ("success", .10)),
    (False, "outage"): (("failure", .05), ("missing", .75), ("pending", .15), ("success", .05)),
    (False, "stale"): (("failure", .25), ("missing", .50), ("pending", .05), ("success", .20)),
}

# Vary the class prior by hidden environment setting, evenly represented in
# each split. The setting is held only in evaluation metadata, not features.
COMMIT_PRIORS = (0.30, 0.50, 0.70)


def _weighted_choice(rng: random.Random, items: tuple[tuple[str, float], ...]) -> str:
    names = [item[0] for item in items]
    weights = [item[1] for item in items]
    return rng.choices(names, weights=weights, k=1)[0]


def _write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _sample_one(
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

    execution_status = _weighted_choice(rng, EXECUTION_DISTRIBUTIONS[(committed, channel)])
    confirmation_status = _weighted_choice(rng, CONFIRMATION_DISTRIBUTIONS[(committed, channel)])

    # Postcondition observation is a noisy, potentially unavailable view of
    # application state. A common channel regime induces correlated errors
    # across the status and postcondition evidence.
    is_missing = rng.random() < CHANNEL_MISSINGNESS[channel]
    if is_missing:
        postcondition_state = "unavailable"
    else:
        correct_probability = min(0.995, CHANNEL_ACCURACY[channel] * SOURCE_ACCURACY[source])
        observed_matches_truth = rng.random() < correct_probability
        observed_present = committed if observed_matches_truth else not committed
        postcondition_state = "present" if observed_present else "absent"

    age_low, age_high = CHANNEL_AGE_RANGE[channel]
    observation_age_ms = rng.randint(age_low, age_high)
    time_since_action_ms = rng.randint(100, max(1500, observation_age_ms + 1200))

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


def generate_dataset(
    output_dir: Path,
    *,
    samples_per_split: int = 6000,
    seed: int = 20261206,
) -> dict[str, Any]:
    if samples_per_split < 30:
        raise ValueError("samples_per_split must be >= 30 to cover the prior settings")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)

    split_counts: dict[str, dict[str, Any]] = {}
    split_seeds = {"train": seed + 101, "calibration": seed + 202, "test": seed + 303}

    for split in SPLITS:
        split_seed = split_seeds[split]
        rng = random.Random(split_seed)
        feature_rows: list[dict[str, Any]] = []
        label_rows: list[dict[str, Any]] = []
        metadata_rows: list[dict[str, Any]] = []

        # Balance environment priors within each split, then sample labels
        # probabilistically within each prior stratum.
        base = samples_per_split // len(COMMIT_PRIORS)
        remainder = samples_per_split % len(COMMIT_PRIORS)
        quota = [base + (1 if i < remainder else 0) for i in range(len(COMMIT_PRIORS))]
        index = 0
        for prior, count in zip(COMMIT_PRIORS, quota):
            for _ in range(count):
                index += 1
                sample_id = f"{split}-{index:07d}"
                features, label, metadata = _sample_one(
                    rng,
                    sample_id=sample_id,
                    split=split,
                    seed=split_seed,
                    commit_prior=prior,
                )
                feature_rows.append(features)
                label_rows.append(label)
                metadata_rows.append(metadata)

        # Shuffle within split so prior strata are not ordered in output.
        order = list(range(samples_per_split))
        rng.shuffle(order)
        feature_rows = [feature_rows[i] for i in order]
        label_rows = [label_rows[i] for i in order]
        metadata_rows = [metadata_rows[i] for i in order]

        prefix = split
        _write_csv(output_dir / f"{prefix}_features.csv", ("sample_id", *FEATURES), feature_rows)
        _write_csv(output_dir / f"{prefix}_labels.csv", ("sample_id", *LABELS), label_rows)
        _write_csv(output_dir / f"{prefix}_metadata.csv", ("sample_id", *METADATA), metadata_rows)

        class_counts = Counter(row["committed"] for row in label_rows)
        split_counts[split] = {
            "samples": len(feature_rows),
            "committed": class_counts[1],
            "not_committed": class_counts[0],
            "simulation_seed": split_seed,
            "features_file": f"{prefix}_features.csv",
            "labels_file": f"{prefix}_labels.csv",
            "metadata_file": f"{prefix}_metadata.csv",
        }

    manifest = {
        "dataset": "synthetic_post_action_commitment_evidence_v1",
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
        "shared_latent_channel": "A hidden channel regime jointly affects execution, confirmation, and postcondition observations, so evidence sources are not assumed independent.",
        "separation_rule": "Features, labels, and evaluation metadata are written to separate files. sample_id is a join key, not a model feature. Never expose labels or metadata to the online estimator.",
        "limitations": [
            "This is a synthetic controlled dataset, not a measured distribution from real GUI agents.",
            "The channel and observation probabilities are design assumptions and require sensitivity analysis.",
            "Only one non-idempotent create-record action type is represented in this version.",
        ],
        "splits": split_counts,
    }
    (output_dir / "dataset_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "outputs" / "evidence_dataset_v1",
    )
    parser.add_argument("--samples-per-split", type=int, default=6000)
    parser.add_argument("--seed", type=int, default=20261206)
    args = parser.parse_args()
    manifest = generate_dataset(args.output, samples_per_split=args.samples_per_split, seed=args.seed)
    print(json.dumps(manifest, indent=2))
    print(f"\nDataset written to: {args.output}")


if __name__ == "__main__":
    main()
