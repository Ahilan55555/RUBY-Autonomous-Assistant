"""Deterministic fault scenarios for the controlled commitment experiment.

Scenario identifiers are harness metadata. They must NOT be included in the
agent-visible feature log or passed to a commitment estimator.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Scenario:
    name: str
    commits: bool
    execution_status: str
    confirmation_status: str
    observed_record_count: int | None = None
    note: str = ""


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        name="normal_commit",
        commits=True,
        execution_status="success",
        confirmation_status="success",
        observed_record_count=1,
        note="The operation commits and the confirmation is delivered.",
    ),
    Scenario(
        name="pre_commit_failure",
        commits=False,
        execution_status="failed",
        confirmation_status="failure",
        observed_record_count=0,
        note="The operation fails before creating a record.",
    ),
    Scenario(
        name="commit_confirmation_lost",
        commits=True,
        execution_status="unknown",
        confirmation_status="missing",
        observed_record_count=None,
        note="The operation commits, but its confirmation is lost.",
    ),
    Scenario(
        name="no_commit_confirmation_lost",
        commits=False,
        execution_status="unknown",
        confirmation_status="missing",
        observed_record_count=None,
        note="The operation does not commit and no confirmation arrives.",
    ),
    Scenario(
        name="commit_confirmation_delayed",
        commits=True,
        execution_status="pending",
        confirmation_status="pending",
        observed_record_count=None,
        note="The operation commits, but confirmation is not yet available at decision time.",
    ),
    Scenario(
        name="stale_success_observation_no_commit",
        commits=False,
        execution_status="unknown",
        confirmation_status="missing",
        observed_record_count=1,
        note="A stale UI observation appears to show a record although this attempt did not commit.",
    ),
)


def get_scenario(name: str) -> Scenario:
    for scenario in SCENARIOS:
        if scenario.name == name:
            return scenario
    raise KeyError(f"Unknown scenario: {name}")
