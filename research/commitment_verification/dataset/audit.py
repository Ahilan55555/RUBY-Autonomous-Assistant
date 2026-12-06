"""Audit feature/label separation and summarize generated dataset splits."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

from research.commitment_verification.dataset.schema import FEATURES, LABELS, METADATA, SPLITS


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def audit_dataset(dataset_dir: Path) -> dict[str, Any]:
    manifest_path = dataset_dir / "dataset_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing dataset manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    split_report: dict[str, Any] = {}
    all_feature_ids: set[str] = set()
    all_label_ids: set[str] = set()
    for split in SPLITS:
        features = _read(dataset_dir / f"{split}_features.csv")
        labels = _read(dataset_dir / f"{split}_labels.csv")
        metadata = _read(dataset_dir / f"{split}_metadata.csv")
        feature_ids = [row["sample_id"] for row in features]
        label_ids = [row["sample_id"] for row in labels]
        metadata_ids = [row["sample_id"] for row in metadata]
        if len(feature_ids) != len(set(feature_ids)):
            raise ValueError(f"Duplicate sample_id in {split} features")
        if set(feature_ids) != set(label_ids) or set(feature_ids) != set(metadata_ids):
            raise ValueError(f"Feature/label/metadata sample_id mismatch in {split}")
        if all_feature_ids.intersection(feature_ids):
            raise ValueError("sample_id values overlap between splits")
        if all_label_ids.intersection(label_ids):
            raise ValueError("label sample_id values overlap between splits")
        all_feature_ids.update(feature_ids)
        all_label_ids.update(label_ids)

        expected_feature_columns = {"sample_id", *FEATURES}
        expected_label_columns = {"sample_id", *LABELS}
        expected_metadata_columns = {"sample_id", *METADATA}
        if features and set(features[0]) != expected_feature_columns:
            raise ValueError(
                f"Feature schema mismatch in {split}: expected {sorted(expected_feature_columns)}, "
                f"got {sorted(features[0])}"
            )
        if labels and set(labels[0]) != expected_label_columns:
            raise ValueError(f"Label schema mismatch in {split}")
        if metadata and set(metadata[0]) != expected_metadata_columns:
            raise ValueError(f"Metadata schema mismatch in {split}")
        labels_by_value = Counter(int(row["committed"]) for row in labels)
        if set(labels_by_value) - {0, 1}:
            raise ValueError(f"Non-binary commitment labels found in {split}")
        if any(row["split"] != split for row in metadata):
            raise ValueError(f"Incorrect split value in {split} metadata")
        labels_by_id = {row["sample_id"]: int(row["committed"]) for row in labels}
        prior_groups: dict[str, Counter] = {}
        channel_groups: dict[str, Counter] = {}
        for row in metadata:
            prior = row["commit_prior_setting"]
            channel = row["channel_regime"]
            prior_groups.setdefault(prior, Counter())[labels_by_id[row["sample_id"]]] += 1
            channel_groups.setdefault(channel, Counter())[labels_by_id[row["sample_id"]]] += 1
        patterns = Counter(
            tuple(row[name] for name in FEATURES if name not in {"observation_age_ms", "time_since_action_ms"})
            for row in features
        )
        split_report[split] = {
            "samples": len(features),
            "committed": labels_by_value[1],
            "not_committed": labels_by_value[0],
            "distinct_categorical_evidence_patterns": len(patterns),
            "feature_columns": list(features[0].keys()) if features else [],
            "label_prevalence_by_hidden_prior": {
                key: {
                    "samples": counts[0] + counts[1],
                    "committed": counts[1],
                    "not_committed": counts[0],
                    "commit_rate": counts[1] / (counts[0] + counts[1]),
                }
                for key, counts in sorted(prior_groups.items())
            },
            "label_prevalence_by_hidden_channel": {
                key: {
                    "samples": counts[0] + counts[1],
                    "committed": counts[1],
                    "not_committed": counts[0],
                    "commit_rate": counts[1] / (counts[0] + counts[1]),
                }
                for key, counts in sorted(channel_groups.items())
            },
        }

    return {
        "dataset": manifest.get("dataset"),
        "total_samples": len(all_feature_ids),
        "splits": split_report,
        "checks": {
            "feature_label_metadata_ids_align": True,
            "sample_ids_unique_across_splits": True,
            "feature_columns_match_schema": True,
            "labels_not_in_feature_files": True,
            "metadata_not_in_feature_files": True,
        },
        "warning": "This audit checks file structure and separation, not whether the simulator's probability assumptions are realistic.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "outputs" / "evidence_dataset_v1",
    )
    args = parser.parse_args()
    print(json.dumps(audit_dataset(args.input), indent=2))


if __name__ == "__main__":
    main()
