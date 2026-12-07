import json
from pathlib import Path

import pytest

from research.commitment_verification.confirmatory.prepare_confirmatory_datasets import (
    build_plan,
    load_registry,
    validate_registry,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "confirmatory" / "seed_registry.json"


def test_registered_seed_list_has_ten_unique_fresh_seeds():
    registry = load_registry(REGISTRY)
    assert len(registry["base_seeds"]) == 10
    assert len(set(registry["base_seeds"])) == 10
    assert not (set(registry["base_seeds"]) & set(registry["development_seeds_excluded"]))


def test_split_model_and_evaluation_seeds_are_deterministic():
    registry = load_registry(REGISTRY)
    plan = build_plan(registry, Path("/tmp/confirmatory"))
    first = plan[0]
    assert first["split_seeds"] == {
        "train": first["base_seed"] + 101,
        "calibration": first["base_seed"] + 202,
        "test": first["base_seed"] + 303,
    }
    assert first["runner_seed"] == first["base_seed"] + 20000


def test_plan_has_unique_dataset_directories():
    registry = load_registry(REGISTRY)
    plan = build_plan(registry, Path("/tmp/confirmatory"))
    directories = [entry["dataset_dir"] for entry in plan]
    assert len(directories) == len(set(directories)) == 10


def test_registry_rejects_duplicate_seed():
    registry = load_registry(REGISTRY)
    registry["base_seeds"][1] = registry["base_seeds"][0]
    with pytest.raises(ValueError, match="unique"):
        validate_registry(registry)


def test_registry_rejects_development_seed_reuse():
    registry = load_registry(REGISTRY)
    registry["base_seeds"][0] = registry["development_seeds_excluded"][0]
    with pytest.raises(ValueError, match="overlap"):
        validate_registry(registry)


def test_registry_requires_fixed_sample_count():
    registry = load_registry(REGISTRY)
    registry["samples_per_split"] = 5000
    with pytest.raises(ValueError, match="6,000"):
        validate_registry(registry)


def test_registry_rejects_modified_parameter_grid():
    registry = load_registry(REGISTRY)
    registry["confirmatory_parameters"]["query_availability"] = 0.90
    with pytest.raises(ValueError, match="frozen preregistered settings"):
        validate_registry(registry)


def test_registry_primary_assumption_is_in_assumed_grid():
    registry = load_registry(REGISTRY)
    registry["confirmatory_parameters"]["primary_fixed_assumed_false_not_found_rate"] = 0.123
    with pytest.raises(ValueError, match="frozen preregistered settings"):
        validate_registry(registry)


def test_protocol_files_exist():
    assert REGISTRY.is_file()
    assert (ROOT / "CONFIRMATORY_PROTOCOL.md").is_file()


def test_dataset_audit_accepts_generator_output(tmp_path):
    from research.commitment_verification.confirmatory.audit_confirmatory_datasets import audit_dataset
    from research.commitment_verification.dataset.generator_v2 import generate_dataset_v2

    output = tmp_path / "dataset"
    generate_dataset_v2(output, samples_per_split=30, seed=123456)
    report = audit_dataset(output, base_seed=123456, samples_per_split=30)
    assert report["splits"]["train"]["samples"] == 30
    assert report["splits"]["calibration"]["samples"] == 30
    assert report["splits"]["test"]["samples"] == 30


def test_dataset_audit_rejects_feature_label_corruption(tmp_path):
    from research.commitment_verification.confirmatory.audit_confirmatory_datasets import audit_dataset
    from research.commitment_verification.dataset.generator_v2 import generate_dataset_v2

    output = tmp_path / "dataset"
    generate_dataset_v2(output, samples_per_split=30, seed=123457)
    feature_file = output / "test_features.csv"
    feature_file.write_text(feature_file.read_text() + "corrupt\n", encoding="utf-8")
    with pytest.raises(ValueError):
        audit_dataset(output, base_seed=123457, samples_per_split=30)
