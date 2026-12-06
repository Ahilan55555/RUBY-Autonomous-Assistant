import json
from pathlib import Path

import pandas as pd
import pytest

from research.commitment_verification.dataset.generator_v2 import (
    COMMON_AGE_RANGE_MS,
    freshness_multiplier,
    generate_dataset_v2,
)
from research.commitment_verification.dataset.schema import FEATURES


def test_freshness_multiplier_is_bounded_and_monotonically_decreasing():
    low, high = COMMON_AGE_RANGE_MS
    values = [freshness_multiplier(x) for x in (low, (low + high) // 2, high)]
    assert values[0] == pytest.approx(1.0)
    assert values[-1] == pytest.approx(0.65)
    assert values[0] > values[1] > values[2]


def test_freshness_multiplier_rejects_out_of_range_age():
    low, high = COMMON_AGE_RANGE_MS
    with pytest.raises(ValueError):
        freshness_multiplier(low - 1)
    with pytest.raises(ValueError):
        freshness_multiplier(high + 1)


def test_v2_writes_expected_schema_and_separate_labels_metadata(tmp_path: Path):
    out = tmp_path / "dataset"
    manifest = generate_dataset_v2(out, samples_per_split=300, seed=12345)
    assert manifest["total_samples"] == 900
    for split in ("train", "calibration", "test"):
        features = pd.read_csv(out / f"{split}_features.csv")
        labels = pd.read_csv(out / f"{split}_labels.csv")
        metadata = pd.read_csv(out / f"{split}_metadata.csv")
        assert list(features.columns) == ["sample_id", *FEATURES]
        assert "committed" not in features.columns
        assert "channel_regime" not in features.columns
        assert len(features) == len(labels) == len(metadata) == 300
        assert features.sample_id.is_unique
        assert features.sample_id.equals(labels.sample_id)
        assert features.sample_id.equals(metadata.sample_id)
        assert features.observation_age_ms.between(*COMMON_AGE_RANGE_MS).all()


def test_age_distribution_is_not_stratified_by_hidden_channel(tmp_path: Path):
    out = tmp_path / "dataset"
    generate_dataset_v2(out, samples_per_split=6000, seed=20261207)
    features = pd.read_csv(out / "test_features.csv")
    metadata = pd.read_csv(out / "test_metadata.csv")
    merged = features.merge(metadata, on="sample_id", validate="one_to_one")
    means = merged.groupby("channel_regime").observation_age_ms.mean()
    overall_mean = merged.observation_age_ms.mean()
    # Sampling variation is expected; a large channel-specific shift is not.
    assert (means - overall_mean).abs().max() < 1_500


def test_same_seed_produces_identical_split_files(tmp_path: Path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    generate_dataset_v2(first, samples_per_split=90, seed=6789)
    generate_dataset_v2(second, samples_per_split=90, seed=6789)
    for name in (
        "train_features.csv", "train_labels.csv", "train_metadata.csv",
        "calibration_features.csv", "calibration_labels.csv", "calibration_metadata.csv",
        "test_features.csv", "test_labels.csv", "test_metadata.csv",
        "dataset_manifest.json",
    ):
        assert (first / name).read_bytes() == (second / name).read_bytes()


def test_manifest_documents_age_design_and_limitations(tmp_path: Path):
    out = tmp_path / "dataset"
    generate_dataset_v2(out, samples_per_split=90, seed=9876)
    manifest = json.loads((out / "dataset_manifest.json").read_text())
    assert manifest["generator_version"] == "evidence_dataset_v2_age_overlap"
    assert manifest["age_design"]["channel_independent"] is True
    assert manifest["age_design"]["common_range_ms"] == list(COMMON_AGE_RANGE_MS)
    assert manifest["postcondition_design"]["hidden_channel_still_affects_baseline_reliability"] is True
