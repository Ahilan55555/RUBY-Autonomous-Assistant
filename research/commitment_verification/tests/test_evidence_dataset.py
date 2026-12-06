from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from research.commitment_verification.dataset.audit import audit_dataset
from research.commitment_verification.dataset.generator import generate_dataset


def read_csv(path: Path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_generator_creates_separate_train_calibration_test_splits(tmp_path):
    out = tmp_path / "dataset"
    manifest = generate_dataset(out, samples_per_split=90, seed=77)
    assert manifest["total_samples"] == 270
    assert set(manifest["splits"]) == {"train", "calibration", "test"}
    assert (out / "dataset_manifest.json").exists()
    for split in ("train", "calibration", "test"):
        assert len(read_csv(out / f"{split}_features.csv")) == 90
        assert len(read_csv(out / f"{split}_labels.csv")) == 90
        assert len(read_csv(out / f"{split}_metadata.csv")) == 90


def test_features_do_not_contain_labels_or_hidden_metadata(tmp_path):
    out = tmp_path / "dataset"
    generate_dataset(out, samples_per_split=90, seed=78)
    for split in ("train", "calibration", "test"):
        rows = read_csv(out / f"{split}_features.csv")
        assert rows
        columns = set(rows[0])
        assert "committed" not in columns
        assert "channel_regime" not in columns
        assert "commit_prior_setting" not in columns
        assert "scenario_name" not in columns
        assert "sample_id" in columns


def test_independent_split_seeds_and_unique_ids(tmp_path):
    out = tmp_path / "dataset"
    manifest = generate_dataset(out, samples_per_split=90, seed=79)
    seeds = [manifest["splits"][split]["simulation_seed"] for split in ("train", "calibration", "test")]
    assert len(set(seeds)) == 3
    ids = []
    for split in ("train", "calibration", "test"):
        ids += [row["sample_id"] for row in read_csv(out / f"{split}_features.csv")]
    assert len(ids) == len(set(ids))


def test_audit_passes_generated_dataset(tmp_path):
    out = tmp_path / "dataset"
    generate_dataset(out, samples_per_split=90, seed=80)
    report = audit_dataset(out)
    assert report["total_samples"] == 270
    assert all(report["checks"].values())


def test_generator_refuses_to_overwrite_nonempty_output(tmp_path):
    out = tmp_path / "dataset"
    out.mkdir()
    (out / "keep.txt").write_text("do not overwrite")
    with pytest.raises(FileExistsError):
        generate_dataset(out, samples_per_split=90, seed=81)


def test_generator_requires_minimum_samples_per_split(tmp_path):
    with pytest.raises(ValueError):
        generate_dataset(tmp_path / "dataset", samples_per_split=29, seed=82)


def test_audit_rejects_label_leakage_in_feature_file(tmp_path):
    out = tmp_path / "dataset"
    generate_dataset(out, samples_per_split=90, seed=83)
    feature_path = out / "train_features.csv"
    text = feature_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    lines[0] += ",committed"
    lines[1] += ",1"
    feature_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Feature schema mismatch"):
        audit_dataset(out)
