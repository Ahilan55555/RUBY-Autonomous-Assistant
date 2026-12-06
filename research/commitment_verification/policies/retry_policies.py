"""Simple, observation-only retry baselines.

These policies are deliberately transparent baselines, not the proposed
probabilistic estimator. They receive only fields available to the agent.
They must never receive scenario names, application database handles, or
GroundTruthLedger rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping


Observation = Mapping[str, object]


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    name: str
    description: str
    should_retry: Callable[[Observation], bool]


def never_retry(_: Observation) -> bool:
    return False


def retry_on_ambiguous_confirmation(observation: Observation) -> bool:
    """Retry on unknown/pending execution with missing/pending confirmation.

    This simple rule intentionally ignores ``observed_record_count`` so that
    the experiment can isolate the consequences of status-only ambiguity
    handling. The stale-observation scenario will expose a limitation of that
    rule; it is not claimed to be an optimal policy.
    """
    return (
        observation.get("execution_status") in {"unknown", "pending"}
        and observation.get("confirmation_status") in {"missing", "pending"}
    )


def retry_on_explicit_failure(observation: Observation) -> bool:
    """Retry only when the agent receives an explicit failure indication."""
    return (
        observation.get("execution_status") == "failed"
        or observation.get("confirmation_status") == "failure"
    )


def retry_on_any_non_success(observation: Observation) -> bool:
    """Retry whenever execution and confirmation are not both successful."""
    return not (
        observation.get("execution_status") == "success"
        and observation.get("confirmation_status") == "success"
    )


POLICIES: tuple[RetryPolicy, ...] = (
    RetryPolicy(
        name="no_retry",
        description="Never retry after the first attempt.",
        should_retry=never_retry,
    ),
    RetryPolicy(
        name="retry_on_ambiguous_confirmation",
        description=(
            "Retry once for unknown/pending execution with missing/pending "
            "confirmation; ignores observed record count."
        ),
        should_retry=retry_on_ambiguous_confirmation,
    ),
    RetryPolicy(
        name="retry_on_explicit_failure",
        description="Retry once only after explicit failure evidence.",
        should_retry=retry_on_explicit_failure,
    ),
    RetryPolicy(
        name="retry_on_any_non_success",
        description="Retry once whenever the first observation is not a clear success.",
        should_retry=retry_on_any_non_success,
    ),
)
