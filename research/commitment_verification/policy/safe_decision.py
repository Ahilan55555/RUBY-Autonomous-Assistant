"""Integrate commitment decisions with fail-closed recovery-safety checks.

This module selects a decision but never executes retries, reconciliation, or
compensation. Callers must still treat an automatic retry as an operation to
be executed by a separately controlled executor.
"""

from __future__ import annotations

from dataclasses import dataclass

from .cost_model import DEFAULT_COST_PROFILE, CostProfile
from .decision_policy import Decision, DecisionResult, select_decision
from .recovery_safety import (
    RecoveryPath,
    RecoverySafetyResult,
    Replayability,
    assess_recovery_safety,
)


@dataclass(frozen=True)
class SafeDecisionResult:
    """Decision plus the safety assessment that constrained the decision."""

    decision_result: DecisionResult
    recovery_safety: RecoverySafetyResult

    @property
    def decision(self) -> Decision:
        """Selected policy decision."""
        return self.decision_result.decision

    @property
    def selected_cost(self) -> float:
        return self.decision_result.selected_cost

    @property
    def expected_costs(self) -> dict[str, float]:
        return self.decision_result.expected_costs

    @property
    def automatic_retry_authorized(self) -> bool:
        """True only when RECOVER was selected and safety permits replay."""
        return (
            self.decision is Decision.RECOVER
            and self.recovery_safety.automatic_retry_allowed
        )

    @property
    def blocked_recovery_path(self) -> RecoveryPath | None:
        """Safe non-retry route when automatic retry is blocked and abstained.

        This is a recommendation only. The module does not perform the route.
        """
        if (
            self.decision is Decision.ABSTAIN
            and not self.recovery_safety.automatic_retry_allowed
        ):
            return self.recovery_safety.recovery_path
        return None


def select_safe_decision(
    commit_probability: float,
    recovery_success_probability: float,
    replayability: Replayability,
    *,
    costs: CostProfile = DEFAULT_COST_PROFILE,
    idempotency_key: str | None = None,
    safe_reconciliation_available: bool = True,
    safe_compensation_available: bool = False,
) -> SafeDecisionResult:
    """Select accept/recover/abstain after applying recovery-safety gating.

    Recovery is interpreted as automatic replay in this controlled policy
    prototype. It is included in the permitted decision set only when the
    action is declared idempotent or is protected by a non-empty idempotency
    key. Unknown and unprotected non-idempotent actions fail closed.

    For blocked replay, the policy can still ACCEPT or ABSTAIN. If it abstains,
    ``blocked_recovery_path`` exposes the safe alternative recommended by the
    safety assessment (read-only reconciliation, separately authorized
    compensation, or human supervision).

    No side-effecting operation is executed by this function.
    """
    safety = assess_recovery_safety(
        replayability,
        idempotency_key=idempotency_key,
        safe_reconciliation_available=safe_reconciliation_available,
        safe_compensation_available=safe_compensation_available,
    )

    decision_result = select_decision(
        commit_probability=commit_probability,
        recovery_success_probability=recovery_success_probability,
        costs=costs,
        allowed_decisions=safety.allowed_decisions,
    )

    # Defensive invariant: a future change to either component must not allow
    # a RECOVER decision to escape without explicit safety authorization.
    if decision_result.decision is Decision.RECOVER and not safety.automatic_retry_allowed:
        raise RuntimeError(
            "Safety invariant violated: RECOVER selected while automatic retry is blocked"
        )

    return SafeDecisionResult(
        decision_result=decision_result,
        recovery_safety=safety,
    )
