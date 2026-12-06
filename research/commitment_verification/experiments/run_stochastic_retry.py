"""Run a paired, randomized sweep over retry-attempt success probabilities.

First-attempt scenarios are stratified: each repetition contains every one of
SCENARIOS exactly once in randomized order. For every logical action, one
uniform random draw determines whether a retry would commit. The same scenario
schedule and retry draws are reused across all policies and all probability
settings (common random numbers), supporting paired comparisons.

The retry outcome is independent of the first-attempt scenario in this version.
That assumption is explicit and should be varied in a later experiment.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import uuid
from pathlib import Path
from typing import Any

from research.commitment_verification.analysis.stochastic_retry_metrics import summarize_stochastic_trials
from research.commitment_verification.environment.mock_app import MockApplication
from research.commitment_verification.environment.scenarios import SCENARIOS, get_scenario
from research.commitment_verification.instrumentation.event_logger import AgentEventLogger
from research.commitment_verification.instrumentation.ground_truth_ledger import GroundTruthLedger
from research.commitment_verification.policies.retry_policies import POLICIES, RetryPolicy

PACKAGE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PACKAGE_DIR / "outputs" / "stochastic_retry_sweep"
DEFAULT_PROBABILITIES = (0.25, 0.50, 0.75, 1.00)


def _make_schedule(repetitions: int, seed: int) -> list[dict[str, Any]]:
    scenario_rng = random.Random(seed)
    retry_rng = random.Random(seed + 1_000_003)
    schedule: list[dict[str, Any]] = []
    serial = 0
    for rep in range(repetitions):
        scenarios = list(SCENARIOS)
        scenario_rng.shuffle(scenarios)
        for scenario in scenarios:
            serial += 1
            schedule.append({
                "trial_number": serial,
                "repetition": rep + 1,
                "scenario": scenario,
                "retry_uniform": retry_rng.random(),
            })
    return schedule


def _observation(*, trial_id: str, action_id: str, attempt_id: str, scenario: Any) -> dict[str, object]:
    return {
        "trial_id": trial_id,
        "action_id": action_id,
        "attempt_id": attempt_id,
        "execution_status": scenario.execution_status,
        "confirmation_status": scenario.confirmation_status,
        "observed_record_count": scenario.observed_record_count,
    }


def _record_attempt(
    *, app: MockApplication, ledger: GroundTruthLedger, logger: AgentEventLogger,
    trial_id: str, action_id: str, attempt_id: str, scenario: Any,
) -> bool:
    outcome = app.execute_create_record(
        trial_id=trial_id, action_id=action_id, attempt_id=attempt_id,
        payload="stochastic-retry-test-record", scenario=scenario,
    )
    logger.log_observation(_observation(
        trial_id=trial_id, action_id=action_id, attempt_id=attempt_id, scenario=scenario,
    ))
    # Evaluator-only consistency check and label write.
    committed = app.record_count_for_attempt(attempt_id) == 1
    if committed != outcome.committed:
        raise RuntimeError("Application state and ground-truth outcome disagree")
    ledger.record(
        trial_id=trial_id, action_id=action_id, attempt_id=attempt_id,
        scenario_name=scenario.name, committed=committed, record_id=outcome.record_id,
    )
    return committed


def _run_policy_at_probability(
    *, policy: RetryPolicy, output_dir: Path, schedule: list[dict[str, Any]],
    retry_success_probability: float,
) -> dict[str, object]:
    policy_dir = output_dir / f"q_{retry_success_probability:.2f}" / policy.name
    policy_dir.mkdir(parents=True, exist_ok=True)
    app = MockApplication(policy_dir / "application_state.sqlite3")
    ledger = GroundTruthLedger(policy_dir / "ground_truth.sqlite3")
    logger = AgentEventLogger(policy_dir / "agent_observations.jsonl")
    evaluation_rows: list[dict[str, object]] = []

    for item in schedule:
        serial = int(item["trial_number"])
        trial_id = f"trial-{serial:07d}"
        action_id = f"action-{serial:07d}"
        first_attempt_id = f"{action_id}-attempt-1"
        first_scenario = item["scenario"]
        first_committed = _record_attempt(
            app=app, ledger=ledger, logger=logger, trial_id=trial_id,
            action_id=action_id, attempt_id=first_attempt_id, scenario=first_scenario,
        )
        first_observation = _observation(
            trial_id=trial_id, action_id=action_id,
            attempt_id=first_attempt_id, scenario=first_scenario,
        )
        # Policy receives only agent-visible fields.
        retry_attempted = policy.should_retry(first_observation)
        retry_committed = False
        attempt_count = 1

        if retry_attempted:
            attempt_count = 2
            second_attempt_id = f"{action_id}-attempt-2"
            retry_succeeds = float(item["retry_uniform"]) < retry_success_probability
            retry_scenario = get_scenario("normal_commit" if retry_succeeds else "pre_commit_failure")
            retry_committed = _record_attempt(
                app=app, ledger=ledger, logger=logger, trial_id=trial_id,
                action_id=action_id, attempt_id=second_attempt_id, scenario=retry_scenario,
            )

        side_effect_count = app.count_records_for_action(action_id)
        evaluation_rows.append({
            "trial_id": trial_id,
            "action_id": action_id,
            "first_attempt_committed": first_committed,
            "retry_attempted": retry_attempted,
            "retry_committed": retry_committed,
            "attempt_count": attempt_count,
            "final_side_effect_count": side_effect_count,
            "task_completed": side_effect_count >= 1,
            "duplicate_records": max(0, side_effect_count - 1),
            "unnecessary_retry": retry_attempted and first_committed,
            "recovered_after_noncommit": (not first_committed) and retry_attempted and retry_committed,
        })

    summary = {
        "policy": policy.name,
        "description": policy.description,
        **summarize_stochastic_trials(
            evaluation_rows, retry_success_probability=retry_success_probability,
        ),
    }
    (policy_dir / "evaluation_results.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in evaluation_rows),
        encoding="utf-8",
    )
    (policy_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def run(
    output_dir: Path, *, repetitions: int = 100, seed: int = 20261206,
    retry_success_probabilities: tuple[float, ...] = DEFAULT_PROBABILITIES,
) -> list[dict[str, object]]:
    if repetitions < 1:
        raise ValueError("repetitions must be >= 1")
    if not retry_success_probabilities:
        raise ValueError("At least one retry success probability is required")
    if len(set(retry_success_probabilities)) != len(retry_success_probabilities):
        raise ValueError("Retry success probabilities must be unique")
    if any(not 0.0 <= p <= 1.0 for p in retry_success_probabilities):
        raise ValueError("Retry success probabilities must be between 0 and 1")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}. Choose a new --output path.")
    output_dir.mkdir(parents=True, exist_ok=True)

    schedule = _make_schedule(repetitions, seed)
    summaries: list[dict[str, object]] = []
    for probability in retry_success_probabilities:
        for policy in POLICIES:
            summaries.append(_run_policy_at_probability(
                policy=policy, output_dir=output_dir, schedule=schedule,
                retry_success_probability=probability,
            ))

    manifest = {
        "experiment": "stratified_stochastic_retry_probability_sweep_v1",
        "seed": seed,
        "repetitions_per_scenario": repetitions,
        "scenario_count": len(SCENARIOS),
        "logical_actions_per_policy_per_probability": repetitions * len(SCENARIOS),
        "retry_success_probabilities": list(retry_success_probabilities),
        "maximum_retries_per_logical_action": 1,
        "first_attempt_design": "Each of the six scenarios appears once per repetition; order is seeded and shuffled.",
        "retry_outcome_design": "A seeded uniform draw, independent of the first-attempt scenario, determines retry commitment.",
        "pairing": "The same first-attempt scenario schedule and retry random draws are reused across all policies and probability settings.",
        "agent_information": "Policies receive only agent-visible observation fields. Scenario labels, retry random draws, and ground-truth labels remain evaluator-only.",
        "interpretation_warning": "This is a stochastic simulator sensitivity analysis, not a real-world retry success estimate or a calibrated estimator evaluation. The retry outcome is assumed independent of the first attempt; this assumption requires later sensitivity analysis.",
        "policies": summaries,
    }
    (output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (output_dir / "policy_comparison.json").write_text(json.dumps({"policies": summaries}, indent=2) + "\n", encoding="utf-8")
    with (output_dir / "policy_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summaries[0].keys()))
        writer.writeheader()
        writer.writerows(summaries)
    print(json.dumps(manifest, indent=2))
    print(f"\nOutputs: {output_dir}")
    return summaries


def _parse_probabilities(value: str) -> tuple[float, ...]:
    try:
        return tuple(float(part.strip()) for part in value.split(",") if part.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Probabilities must be comma-separated numbers") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--repetitions", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--retry-success-probabilities", type=_parse_probabilities, default=DEFAULT_PROBABILITIES)
    args = parser.parse_args()
    run(args.output, repetitions=args.repetitions, seed=args.seed,
        retry_success_probabilities=args.retry_success_probabilities)


if __name__ == "__main__":
    main()
