"""Cost-sensitive accept/recover/abstain decision selection.

This module selects among decisions that a caller has already determined are
permitted. Recovery safety and replayability checks belong in recovery_safety.py
and must be applied before RECOVER is included in ``allowed_decisions``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable

from .cost_model import (
    DEFAULT_COST_PROFILE,
    CostProfile,
    expected_costs,
)


class Decision(str, Enum):
    """Available outcomes of post-action commitment verification."""

    ACCEPT = "accept"
    RECOVER = "recover"
    ABSTAIN = "abstain"


ALL_DECISIONS = frozenset(Decision)

# Deterministic conservative tie-breaking:
# 1. Abstain rather than take a side-effecting action on an exact tie.
# 2. Accept rather than recover when those two have equal expected cost.
_TIE_BREAK_PRIORITY = {
    Decision.ABSTAIN: 0,
    Decision.ACCEPT: 1,
    Decision.RECOVER: 2,
}


@dataclass(frozen=True)
class DecisionResult:
    """Decision and diagnostic costs produced by the selector."""

    decision: Decision
    selected_cost: float
    expected_costs: dict[str, float]
    allowed_decisions: tuple[Decision, ...]


def select_decision(
    commit_probability: float,
    recovery_success_probability: float,
    costs: CostProfile = DEFAULT_COST_PROFILE,
    allowed_decisions: Iterable[Decision] = ALL_DECISIONS,
) -> DecisionResult:
    """Select the permitted decision with minimum expected cost.

    Args:
        commit_probability: Estimated probability that the original action
            committed, in [0, 1].
        recovery_success_probability: Probability that a recovery attempt
            succeeds, using the independence/equal-probability assumption
            documented in DECISION_POLICY_DESIGN.md.
        costs: Cost profile used for expected-cost calculations.
        allowed_decisions: Decisions permitted by the caller. A separate
            recovery-safety check must exclude RECOVER when replay is unsafe.

    Returns:
        A DecisionResult containing the selected outcome and all calculated
        costs. Costs for disallowed decisions are retained for diagnostics,
        but cannot be selected.

    Raises:
        ValueError: If no decisions are allowed or an unknown decision is
            supplied. Probability validation is performed by expected_costs.
    """

    try:
        allowed = frozenset(allowed_decisions)
    except TypeError as exc:
        raise ValueError("allowed_decisions must be an iterable of Decision values") from exc

    if not allowed:
        raise ValueError("At least one decision must be allowed")

    invalid = [item for item in allowed if not isinstance(item, Decision)]
    if invalid:
        raise ValueError(
            "allowed_decisions may contain only Decision values; "
            f"invalid entries: {invalid!r}"
        )

    calculated = expected_costs(
        commit_probability=commit_probability,
        recovery_success_probability=recovery_success_probability,
        costs=costs,
    )

    selected = min(
        allowed,
        key=lambda decision: (
            calculated[decision.value],
            _TIE_BREAK_PRIORITY[decision],
        ),
    )

    return DecisionResult(
        decision=selected,
        selected_cost=calculated[selected.value],
        expected_costs=calculated,
        allowed_decisions=tuple(
            sorted(allowed, key=lambda item: _TIE_BREAK_PRIORITY[item])
        ),
    )
