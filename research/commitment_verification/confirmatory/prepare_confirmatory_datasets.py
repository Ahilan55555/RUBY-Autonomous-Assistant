"""Prepare the preregistered independent synthetic datasets.

Run from the repository root after all confirmatory source code and the
protocol/seed registry have been committed. The utility refuses a dirty Git
working tree and never overwrites a non-empty output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from research.commitment_verification.dataset.generator_v2 import generate_dataset_v2

REGISTRY_PATH = Path("research/commitment_verification/confirmatory/seed_registry.json")
PROTOCOL_PATH = Path("research/commitment_verification/CONFIRMATORY_PROTOCOL.md")
CODE_PATHS = (
    "research/commitment_verification/dataset/schema.py",
    "research/commitment_verification/dataset/generator.py",
    "research/commitment_verification/dataset/generator_v2.py",
    "research/commitment_verification/estimation/model.py",
    "research/commitment_verification/experiments/run_decision_policy.py",
    "research/commitment_verification/experiments/run_soft_regime_mixture.py",
    "research/commitment_verification/experiments/run_reconciliation_miscalibration.py",
    "research/commitment_verification/policies/retry_policies.py",
    "research/commitment_verification/analysis/summarize_reconciliation_miscalibration.py",
    "research/commitment_verification/policy/cost_model.py",
    "research/commitment_verification/policy/decision_policy.py",
    "research/commitment_verification/policy/recovery_safety.py",
    "research/commitment_verification/policy/safe_decision.py",
    "research/commitment_verification/policy/reconciliation.py",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_registry(path: Path) -> dict[str, Any]:
    registry = json.loads(path.read_text(encoding="utf-8"))
    validate_registry(registry)
    return registry


def validate_registry(registry: dict[str, Any]) -> None:
    seeds = registry.get("base_seeds")
    if not isinstance(seeds, list) or len(seeds) != 10:
        raise ValueError("Confirmatory registry must contain exactly 10 base seeds")
    if any(isinstance(s, bool) or not isinstance(s, int) for s in seeds):
        raise ValueError("Base seeds must be integers")
    if len(set(seeds)) != len(seeds):
        raise ValueError("Base seeds must be unique integers")
    excluded = set(registry.get("development_seeds_excluded", []))
    if set(seeds) & excluded:
        raise ValueError("Confirmatory seeds overlap with development seeds")
    expected_seeds = list(range(20261220, 20261230))
    if seeds != expected_seeds:
        raise ValueError("Base seeds differ from the frozen preregistered seed list")
    offsets = registry.get("split_seed_offsets", {})
    if offsets != {"train": 101, "calibration": 202, "test": 303}:
        raise ValueError("Unexpected split-seed offsets; update protocol explicitly")
    if registry.get("runner_seed_offset") != 20000:
        raise ValueError("Unexpected runner-seed offset; amend protocol explicitly")
    if registry.get("samples_per_split") != 6000:
        raise ValueError("Confirmatory protocol requires 6,000 samples per split")
    params = registry.get("confirmatory_parameters", {})
    expected = {
        "recovery_success_probabilities": [0.25, 0.5, 0.75, 1.0],
        "actual_false_not_found_rates": [0.0, 0.005, 0.01, 0.02, 0.05, 0.10],
        "assumed_false_not_found_rates": [0.0, 0.005, 0.01, 0.02, 0.05, 0.10],
        "primary_fixed_assumed_false_not_found_rate": 0.05,
        "query_availability": 0.98,
        "false_positive_rate": 0.0,
        "random_forest_trees": 400,
        "calibration_bins": 10,
        "cost_profile": {
            "false_success": 10.0,
            "duplicate_side_effect": 20.0,
            "recovery_attempt": 1.0,
            "failed_recovery": 8.0,
            "abstention": 6.0,
        },
    }
    if params != expected:
        raise ValueError("Confirmatory parameters differ from the frozen preregistered settings")
    for key in ("recovery_success_probabilities", "actual_false_not_found_rates", "assumed_false_not_found_rates"):
        values = params.get(key)
        if not isinstance(values, list) or not values:
            raise ValueError(f"Missing confirmatory parameter list: {key}")
        if any(not isinstance(v, (int, float)) or not 0 <= v <= 1 for v in values):
            raise ValueError(f"Invalid probability in {key}")
    if params.get("primary_fixed_assumed_false_not_found_rate") not in params.get("assumed_false_not_found_rates", []):
        raise ValueError("Primary fixed assumed FNR must be in the assumed-rate grid")


def git_state(repo_root: Path) -> tuple[str, str]:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo_root, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo_root, check=True,
        capture_output=True, text=True,
    ).stdout
    return commit, status


def validate_code_freeze(repo_root: Path) -> dict[str, str]:
    missing = [relative for relative in CODE_PATHS if not (repo_root / relative).is_file()]
    if missing:
        raise FileNotFoundError("Missing frozen source files: " + ", ".join(missing))
    if not (repo_root / PROTOCOL_PATH).is_file():
        raise FileNotFoundError(f"Missing protocol document: {PROTOCOL_PATH}")
    return {relative: sha256_file(repo_root / relative) for relative in CODE_PATHS}


def build_plan(registry: dict[str, Any], output_root: Path) -> list[dict[str, Any]]:
    validate_registry(registry)
    return [
        {
            "base_seed": seed,
            "runner_seed": seed + registry["runner_seed_offset"],
            "dataset_dir": str(output_root / f"dataset_seed_{seed}"),
            "split_seeds": {
                split: seed + offset
                for split, offset in registry["split_seed_offsets"].items()
            },
        }
        for seed in registry["base_seeds"]
    ]


def prepare_datasets(
    repo_root: Path,
    output_root: Path,
    registry_path: Path = REGISTRY_PATH,
    *,
    dry_run: bool = False,
    require_clean_git: bool = True,
) -> dict[str, Any]:
    registry = load_registry(repo_root / registry_path)
    plan = build_plan(registry, output_root)
    if output_root.exists() and any(output_root.iterdir()):
        raise FileExistsError(f"Output root is not empty: {output_root}")

    commit, status = git_state(repo_root)
    if require_clean_git and status.strip():
        raise RuntimeError(
            "Refusing confirmatory preparation because Git working tree is dirty. "
            "Commit the frozen protocol and source code first."
        )
    code_hashes = validate_code_freeze(repo_root)

    if dry_run:
        return {
            "status": "dry_run",
            "git_commit": commit,
            "working_tree_clean": not bool(status.strip()),
            "planned_datasets": plan,
            "code_sha256": code_hashes,
        }

    output_root.mkdir(parents=True, exist_ok=True)
    datasets: list[dict[str, Any]] = []
    for item in plan:
        dataset_dir = Path(item["dataset_dir"])
        dataset_manifest = generate_dataset_v2(
            dataset_dir,
            samples_per_split=registry["samples_per_split"],
            seed=item["base_seed"],
        )
        file_names = [
            "dataset_manifest.json",
            "train_features.csv", "train_labels.csv", "train_metadata.csv",
            "calibration_features.csv", "calibration_labels.csv", "calibration_metadata.csv",
            "test_features.csv", "test_labels.csv", "test_metadata.csv",
        ]
        hashes = {name: sha256_file(dataset_dir / name) for name in file_names}
        datasets.append({
            **item,
            "dataset_manifest": dataset_manifest,
            "files_sha256": hashes,
        })

    record = {
        "protocol_id": registry["protocol_id"],
        "status": "prepared_not_yet_evaluated",
        "git_commit": commit,
        "working_tree_clean_at_preparation": not bool(status.strip()),
        "python_version": platform.python_version(),
        "registry_sha256": sha256_file(repo_root / registry_path),
        "protocol_sha256": sha256_file(repo_root / PROTOCOL_PATH),
        "source_code_sha256": code_hashes,
        "dataset_count": len(datasets),
        "samples_per_split": registry["samples_per_split"],
        "test_samples_total": len(datasets) * registry["samples_per_split"],
        "datasets": datasets,
    }
    (output_root / "confirmatory_dataset_registry_manifest.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--registry", type=Path, default=REGISTRY_PATH)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--allow-dirty-git", action="store_true", help="Not permitted for actual preparation; for dry-run diagnostics only")
    args = parser.parse_args()
    repo_root = Path.cwd().resolve()
    if args.allow_dirty_git and not args.dry_run:
        parser.error("--allow-dirty-git is permitted only with --dry-run")
    result = prepare_datasets(
        repo_root,
        args.output_root,
        args.registry,
        dry_run=args.dry_run,
        require_clean_git=not args.allow_dirty_git,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
