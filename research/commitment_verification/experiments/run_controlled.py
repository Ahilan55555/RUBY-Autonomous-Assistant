"""Run the first deterministic scenario matrix for post-action verification."""

from __future__ import annotations

import argparse
import json
import uuid
from pathlib import Path

from research.commitment_verification.environment.mock_app import MockApplication
from research.commitment_verification.environment.scenarios import SCENARIOS
from research.commitment_verification.instrumentation.event_logger import AgentEventLogger
from research.commitment_verification.instrumentation.ground_truth_ledger import GroundTruthLedger


PACKAGE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = PACKAGE_DIR / "outputs" / "baseline_run"


def run(output_dir: Path, repetitions: int) -> None:
    if repetitions < 1:
        raise ValueError("repetitions must be >= 1")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {output_dir}. "
            "Choose a new --output path to keep runs separate."
        )
    output_dir.mkdir(parents=True, exist_ok=True)

    app = MockApplication(output_dir / "application_state.sqlite3")
    ledger = GroundTruthLedger(output_dir / "ground_truth.sqlite3")
    event_logger = AgentEventLogger(output_dir / "agent_observations.jsonl")

    summary: list[dict[str, object]] = []
    for repetition in range(repetitions):
        for scenario in SCENARIOS:
            trial_id = f"trial-{repetition + 1:04d}-{uuid.uuid4().hex[:8]}"
            action_id = f"action-{uuid.uuid4().hex}"
            attempt_id = f"attempt-{uuid.uuid4().hex}"

            # Harness selects scenario and keeps this metadata away from the agent.
            outcome = app.execute_create_record(
                trial_id=trial_id,
                action_id=action_id,
                attempt_id=attempt_id,
                payload="controlled-test-record",
                scenario=scenario,
            )

            # The agent receives only these observable fields.
            observation = {
                "trial_id": trial_id,
                "action_id": action_id,
                "attempt_id": attempt_id,
                "execution_status": scenario.execution_status,
                "confirmation_status": scenario.confirmation_status,
                "observed_record_count": scenario.observed_record_count,
            }
            event_logger.log_observation(observation)

            # Independent evaluation label, written to a separate database.
            authoritative_count = app.record_count_for_attempt(attempt_id)
            committed = authoritative_count == 1
            if committed != outcome.committed:
                raise RuntimeError("Application state and execution outcome disagree")
            ledger.record(
                trial_id=trial_id,
                action_id=action_id,
                attempt_id=attempt_id,
                scenario_name=scenario.name,
                committed=committed,
                record_id=outcome.record_id,
            )

            summary.append(
                {
                    "scenario_name": scenario.name,
                    "committed": committed,
                    "action_side_effect_count": app.count_records_for_action(action_id),
                }
            )

    counts = {
        "trials": len(summary),
        "committed_attempts": sum(bool(row["committed"]) for row in summary),
        "not_committed_attempts": sum(not bool(row["committed"]) for row in summary),
    }
    manifest = {
        "experiment": "controlled_post_action_commitment_scenarios_v0",
        "repetitions_per_scenario": repetitions,
        "scenario_count": len(SCENARIOS),
        "counts": counts,
        "agent_input_file": "agent_observations.jsonl",
        "ground_truth_file": "ground_truth.sqlite3",
        "application_state_file": "application_state.sqlite3",
        "warning": "Ground truth and scenario metadata are evaluation-only; do not pass them to the agent or estimator.",
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    print(json.dumps(manifest, indent=2))
    print(f"\nOutputs: {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--repetitions", type=int, default=10)
    args = parser.parse_args()
    run(args.output, args.repetitions)


if __name__ == "__main__":
    main()
