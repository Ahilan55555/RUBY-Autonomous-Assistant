"""Compare simple retry baselines under paired controlled scenarios.

Each policy receives the same six first-attempt scenarios. If a policy retries,
the second attempt is configured to commit successfully. This intentionally
isolates the trade-off between recovering from a non-commit and duplicating an
already-committed action. It is an optimistic, deterministic mechanism study,
not a realistic model of retry success probabilities.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from research.commitment_verification.analysis.retry_metrics import summarize_trials
from research.commitment_verification.environment.mock_app import MockApplication
from research.commitment_verification.environment.scenarios import SCENARIOS, get_scenario
from research.commitment_verification.instrumentation.event_logger import AgentEventLogger
from research.commitment_verification.instrumentation.ground_truth_ledger import GroundTruthLedger
from research.commitment_verification.policies.retry_policies import POLICIES, RetryPolicy


PACKAGE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PACKAGE_DIR / "outputs" / "retry_policy_run"


def _observation(
    *, trial_id: str, action_id: str, attempt_id: str, scenario: Any
) -> dict[str, object]:
    """Construct the agent-visible observation; excludes all scenario labels."""
    return {
        "trial_id": trial_id,
        "action_id": action_id,
        "attempt_id": attempt_id,
        "execution_status": scenario.execution_status,
        "confirmation_status": scenario.confirmation_status,
        "observed_record_count": scenario.observed_record_count,
    }


def _record_attempt(
    *,
    app: MockApplication,
    ledger: GroundTruthLedger,
    logger: AgentEventLogger,
    trial_id: str,
    action_id: str,
    attempt_id: str,
    scenario: Any,
    payload: str,
) -> bool:
    """Execute one attempt and write separately scoped observation/label data."""
    outcome = app.execute_create_record(
        trial_id=trial_id,
        action_id=action_id,
        attempt_id=attempt_id,
        payload=payload,
        scenario=scenario,
    )
    logger.log_observation(
        _observation(
            trial_id=trial_id,
            action_id=action_id,
            attempt_id=attempt_id,
            scenario=scenario,
        )
    )

    # The following validation and ledger write are evaluator-only operations.
    actual_count = app.record_count_for_attempt(attempt_id)
    actual_committed = actual_count == 1
    if actual_committed != outcome.committed:
        raise RuntimeError("Application state and execution outcome disagree")
    ledger.record(
        trial_id=trial_id,
        action_id=action_id,
        attempt_id=attempt_id,
        scenario_name=scenario.name,
        committed=actual_committed,
        record_id=outcome.record_id,
    )
    return actual_committed


def _run_policy(policy: RetryPolicy, output_dir: Path, repetitions: int) -> dict[str, object]:
    policy_dir = output_dir / policy.name
    policy_dir.mkdir(parents=True, exist_ok=True)

    app = MockApplication(policy_dir / "application_state.sqlite3")
    ledger = GroundTruthLedger(policy_dir / "ground_truth.sqlite3")
    logger = AgentEventLogger(policy_dir / "agent_observations.jsonl")
    evaluation_rows: list[dict[str, object]] = []

    for repetition in range(repetitions):
        for scenario_index, first_scenario in enumerate(SCENARIOS, start=1):
            # Identifiers are deterministic for reproducibility and isolated per policy DB.
            trial_id = f"trial-r{repetition + 1:04d}-s{scenario_index:02d}"
            action_id = f"action-r{repetition + 1:04d}-s{scenario_index:02d}"
            first_attempt_id = f"{action_id}-attempt-1"

            first_committed = _record_attempt(
                app=app,
                ledger=ledger,
                logger=logger,
                trial_id=trial_id,
                action_id=action_id,
                attempt_id=first_attempt_id,
                scenario=first_scenario,
                payload="controlled-retry-test-record",
            )
            first_observation = _observation(
                trial_id=trial_id,
                action_id=action_id,
                attempt_id=first_attempt_id,
                scenario=first_scenario,
            )

            # Policy sees only the observation, never scenario metadata or the label.
            retry_attempted = policy.should_retry(first_observation)
            retry_committed = False
            attempt_count = 1

            if retry_attempted:
                attempt_count = 2
                second_attempt_id = f"{action_id}-attempt-2"
                # Fixed successful retry isolates duplicate-vs-recovery consequences.
                retry_committed = _record_attempt(
                    app=app,
                    ledger=ledger,
                    logger=logger,
                    trial_id=trial_id,
                    action_id=action_id,
                    attempt_id=second_attempt_id,
                    scenario=get_scenario("normal_commit"),
                    payload="controlled-retry-test-record",
                )

            # Evaluation-only fields are written after the agent's decision.
            side_effect_count = app.count_records_for_action(action_id)
            evaluation_rows.append(
                {
                    "trial_id": trial_id,
                    "action_id": action_id,
                    "first_scenario_name": first_scenario.name,
                    "first_attempt_committed": first_committed,
                    "retry_attempted": retry_attempted,
                    "retry_committed": retry_committed,
                    "attempt_count": attempt_count,
                    "final_side_effect_count": side_effect_count,
                    "task_completed": side_effect_count >= 1,
                    "duplicate_records": max(0, side_effect_count - 1),
                    "unnecessary_retry": retry_attempted and first_committed,
                    "recovered_after_noncommit": (
                        (not first_committed) and retry_attempted and side_effect_count >= 1
                    ),
                }
            )

    summary: dict[str, object] = {
        "policy": policy.name,
        "description": policy.description,
        **summarize_trials(evaluation_rows),
    }

    (policy_dir / "evaluation_results.jsonl").write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in evaluation_rows),
        encoding="utf-8",
    )
    (policy_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def run(output_dir: Path, repetitions: int) -> list[dict[str, object]]:
    if repetitions < 1:
        raise ValueError("repetitions must be >= 1")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {output_dir}. "
            "Choose a new --output path to preserve previous runs."
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    summaries = [_run_policy(policy, output_dir, repetitions) for policy in POLICIES]
    comparison = {
        "experiment": "controlled_retry_policy_comparison_v1",
        "repetitions_per_scenario": repetitions,
        "scenario_count": len(SCENARIOS),
        "logical_actions_per_policy": repetitions * len(SCENARIOS),
        "maximum_retries_per_logical_action": 1,
        "retry_attempt_outcome": "A retry, when made, always commits successfully in this version.",
        "interpretation_warning": (
            "This deterministic optimistic-retry experiment isolates duplicate-versus-recovery "
            "trade-offs. It does not model real retry success probabilities or establish "
            "the performance of a calibrated estimator."
        ),
        "policies": summaries,
    }

    (output_dir / "policy_comparison.json").write_text(
        json.dumps(comparison, indent=2) + "\n", encoding="utf-8"
    )
    csv_path = output_dir / "policy_comparison.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = list(summaries[0].keys())
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summaries)

    print(json.dumps(comparison, indent=2))
    print(f"\nOutputs: {output_dir}")
    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--repetitions", type=int, default=10)
    args = parser.parse_args()
    run(args.output, args.repetitions)


if __name__ == "__main__":
    main()
