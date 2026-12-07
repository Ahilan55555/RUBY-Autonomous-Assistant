"""Audit prepared confirmatory datasets and verify their SHA-256 registry."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from research.commitment_verification.dataset.schema import FEATURES, LABELS, METADATA, SPLITS
from research.commitment_verification.confirmatory.prepare_confirmatory_datasets import (
    CODE_PATHS, PROTOCOL_PATH, REGISTRY_PATH, load_registry, sha256_file,
)


def audit_dataset(dataset_dir: Path, base_seed: int, samples_per_split: int) -> dict[str, Any]:
    manifest_path = dataset_dir / "dataset_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("base_seed") != base_seed:
        raise ValueError(f"Base seed mismatch in {dataset_dir}")
    if manifest.get("generator_version") != "evidence_dataset_v2_age_overlap":
        raise ValueError(f"Unexpected generator version in {dataset_dir}")
    if manifest.get("samples_per_split") != samples_per_split:
        raise ValueError(f"Sample-count mismatch in {dataset_dir}")

    per_split: dict[str, Any] = {}
    for split in SPLITS:
        feature_path = dataset_dir / f"{split}_features.csv"
        label_path = dataset_dir / f"{split}_labels.csv"
        metadata_path = dataset_dir / f"{split}_metadata.csv"
        import csv
        with feature_path.open(newline="", encoding="utf-8") as f:
            feature_rows = list(csv.DictReader(f))
            feature_columns = list(feature_rows[0].keys()) if feature_rows else []
        with label_path.open(newline="", encoding="utf-8") as f:
            label_rows = list(csv.DictReader(f))
            label_columns = list(label_rows[0].keys()) if label_rows else []
        with metadata_path.open(newline="", encoding="utf-8") as f:
            metadata_rows = list(csv.DictReader(f))
            metadata_columns = list(metadata_rows[0].keys()) if metadata_rows else []
        if len(feature_rows) != samples_per_split or len(label_rows) != samples_per_split or len(metadata_rows) != samples_per_split:
            raise ValueError(f"Wrong row count for split {split} in {dataset_dir}")
        ids = [row["sample_id"] for row in feature_rows]
        label_values = [int(row["committed"]) for row in label_rows]
        if not set(label_values).issubset({0, 1}):
            raise ValueError(f"Non-binary commitment label in {split}")
        if len(set(ids)) != len(ids):
            raise ValueError(f"Duplicate sample IDs in {split} features")
        if ids != [row["sample_id"] for row in label_rows] or ids != [row["sample_id"] for row in metadata_rows]:
            raise ValueError(f"Feature/label/metadata IDs or row order do not align in {split}")
        if feature_columns != ["sample_id", *FEATURES]:
            raise ValueError(f"Feature schema mismatch in {split}")
        if label_columns != ["sample_id", *LABELS]:
            raise ValueError(f"Label schema mismatch in {split}")
        if metadata_columns != ["sample_id", *METADATA]:
            raise ValueError(f"Metadata schema mismatch in {split}")
        if set(feature_columns) & (set(LABELS) | set(METADATA)):
            raise ValueError(f"Label/metadata leakage into features in {split}")
        expected_split_seed = base_seed + {"train": 101, "calibration": 202, "test": 303}[split]
        actual_split_seed = manifest["splits"][split]["simulation_seed"]
        if actual_split_seed != expected_split_seed:
            raise ValueError(f"Unexpected {split} RNG seed in {dataset_dir}")
        per_split[split] = {
            "samples": len(feature_rows),
            "committed": sum(label_values),
            "not_committed": len(label_values) - sum(label_values),
            "simulation_seed": actual_split_seed,
        }
    return {"base_seed": base_seed, "splits": per_split}


def audit_bundle(output_root: Path, repo_root: Path, registry_path: Path = REGISTRY_PATH) -> dict[str, Any]:
    registry = load_registry(repo_root / registry_path)
    record_path = output_root / "confirmatory_dataset_registry_manifest.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if record.get("protocol_id") != registry["protocol_id"]:
        raise ValueError("Protocol ID mismatch")
    if record.get("registry_sha256") != sha256_file(repo_root / registry_path):
        raise ValueError("Seed registry hash mismatch")
    if record.get("protocol_sha256") != sha256_file(repo_root / PROTOCOL_PATH):
        raise ValueError("Protocol document hash mismatch")
    for relative in CODE_PATHS:
        if record["source_code_sha256"].get(relative) != sha256_file(repo_root / relative):
            raise ValueError(f"Frozen source changed after dataset preparation: {relative}")

    if len(record.get("datasets", [])) != len(registry["base_seeds"]):
        raise ValueError("Dataset count does not match preregistered seed count")
    results = []
    for entry, expected_seed in zip(record["datasets"], registry["base_seeds"]):
        if entry["base_seed"] != expected_seed:
            raise ValueError("Dataset seed order differs from preregistration")
        dataset_dir = Path(entry["dataset_dir"])
        if not dataset_dir.is_absolute():
            dataset_dir = repo_root / dataset_dir
        audit = audit_dataset(dataset_dir, expected_seed, registry["samples_per_split"])
        for filename, expected_hash in entry["files_sha256"].items():
            actual_path = dataset_dir / filename
            if sha256_file(actual_path) != expected_hash:
                raise ValueError(f"File hash mismatch: {actual_path}")
        results.append(audit)
    return {
        "status": "passed",
        "protocol_id": registry["protocol_id"],
        "dataset_count": len(results),
        "test_samples_total": sum(x["splits"]["test"]["samples"] for x in results),
        "datasets": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, default=REGISTRY_PATH)
    args = parser.parse_args()
    result = audit_bundle(args.input_root, Path.cwd().resolve(), args.registry)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
