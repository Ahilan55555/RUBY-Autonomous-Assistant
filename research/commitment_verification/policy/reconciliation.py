"""Read-only reconciliation evidence and fail-closed retry authorization.

This module models a lookup of a unique operation identity after the original
operation's consistency window. It does not perform database or GUI access and
does not execute retries. A NOT_FOUND result permits a retry only when the
protocol explicitly guarantees that the lookup is read-only, uniquely scoped,
authoritative, and past its consistency window.

Sensor fault rates are simulator parameters. Non-zero false-negative rates in
an otherwise authoritative profile are deliberate contract-violation fault
injections, not valid guarantees for deployment.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Iterable

import numpy as np

from .cost_model import DEFAULT_COST_PROFILE, CostProfile
from .decision_policy import Decision, DecisionResult, select_decision


class ReconciliationStatus(str, Enum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    INDETERMINATE = "indeterminate"


@dataclass(frozen=True)
class ReconciliationProtocol:
    """Claims describing the semantics of a read-only reconciliation query."""

    read_only: bool = True
    operation_identity_available: bool = True
    operation_identity_unique: bool = True
    action_scope_matches: bool = True
    authoritative: bool = True
    consistency_window_elapsed: bool = True
    operation_settled: bool = True

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if not isinstance(value, bool):
                raise ValueError(f"{name} must be a boolean")

    @property
    def permits_retry_after_not_found(self) -> bool:
        """Whether NOT_FOUND is a sufficient negative certificate for replay."""
        return all((
            self.read_only,
            self.operation_identity_available,
            self.operation_identity_unique,
            self.action_scope_matches,
            self.authoritative,
            self.consistency_window_elapsed,
            self.operation_settled,
        ))


@dataclass(frozen=True)
class ReconciliationSensor:
    """Synthetic query behavior; rates are assumptions, not measured facts."""

    availability: float = 0.98
    false_negative_rate: float = 0.0
    false_positive_rate: float = 0.0

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be numeric")
            if not math.isfinite(value) or not 0.0 <= float(value) <= 1.0:
                raise ValueError(f"{name} must be finite and in [0, 1]")


@dataclass(frozen=True)
class ReconciliationDecision:
    """Decision plus updated probability and evidence/safety diagnostics."""

    decision_result: DecisionResult
    posterior_commit_probability: float
    retry_authorized_by_protocol: bool
    evidence_conflict: bool

    @property
    def decision(self) -> Decision:
        return self.decision_result.decision


def _validate_probability(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")


def simulate_reconciliation(
    first_attempt_committed: Iterable[int | bool],
    availability_uniforms: Iterable[float],
    false_negative_uniforms: Iterable[float],
    false_positive_uniforms: Iterable[float],
    sensor: ReconciliationSensor,
) -> np.ndarray:
    """Generate FOUND/NOT_FOUND/INDETERMINATE results from evaluator truth.

    Inputs carrying first-attempt commitment are evaluator-side only. The
    returned statuses are the only reconciliation evidence a policy receives.
    Common random numbers can be supplied across profiles for paired studies.
    """
    committed = np.asarray(list(first_attempt_committed), dtype=int)
    availability = np.asarray(list(availability_uniforms), dtype=float)
    false_negative = np.asarray(list(false_negative_uniforms), dtype=float)
    false_positive = np.asarray(list(false_positive_uniforms), dtype=float)
    arrays = (committed, availability, false_negative, false_positive)
    if any(array.ndim != 1 for array in arrays):
        raise ValueError("all reconciliation simulation inputs must be one-dimensional")
    if len(committed) == 0 or any(len(array) != len(committed) for array in arrays[1:]):
        raise ValueError("reconciliation simulation inputs must have equal non-zero lengths")
    if not set(np.unique(committed)).issubset({0, 1}):
        raise ValueError("first_attempt_committed must contain only binary values")
    for name, values in (("availability_uniforms", availability),
                         ("false_negative_uniforms", false_negative),
                         ("false_positive_uniforms", false_positive)):
        if not np.isfinite(values).all() or np.any((values < 0.0) | (values >= 1.0)):
            raise ValueError(f"{name} must contain finite values in [0, 1)")

    statuses = np.full(len(committed), ReconciliationStatus.INDETERMINATE.value, dtype=object)
    available = availability < sensor.availability
    committed_mask = committed.astype(bool)
    found_if_committed = committed_mask & available & (false_negative >= sensor.false_negative_rate)
    not_found_if_committed = committed_mask & available & (false_negative < sensor.false_negative_rate)
    found_if_not_committed = (~committed_mask) & available & (false_positive < sensor.false_positive_rate)
    not_found_if_not_committed = (~committed_mask) & available & (false_positive >= sensor.false_positive_rate)

    statuses[found_if_committed | found_if_not_committed] = ReconciliationStatus.FOUND.value
    statuses[not_found_if_committed | not_found_if_not_committed] = ReconciliationStatus.NOT_FOUND.value
    return statuses


def update_commit_probability(
    prior_probability: float,
    status: ReconciliationStatus,
    sensor: ReconciliationSensor,
) -> tuple[float, bool]:
    """Bayesian update using declared sensor likelihoods.

    Returns ``(posterior, evidence_conflict)``. If the observed status has zero
    probability under the prior and sensor model, the result is flagged as a
    conflict and leaves the prior unchanged; the caller must abstain.
    """
    _validate_probability("prior_probability", prior_probability)
    if not isinstance(status, ReconciliationStatus):
        raise ValueError("status must be a ReconciliationStatus value")
    if status is ReconciliationStatus.INDETERMINATE:
        return float(prior_probability), False

    p = float(prior_probability)
    if status is ReconciliationStatus.FOUND:
        likelihood_committed = 1.0 - sensor.false_negative_rate
        likelihood_not_committed = sensor.false_positive_rate
    else:
        likelihood_committed = sensor.false_negative_rate
        likelihood_not_committed = 1.0 - sensor.false_positive_rate

    numerator = p * likelihood_committed
    denominator = numerator + (1.0 - p) * likelihood_not_committed
    if denominator <= 0.0 or not math.isfinite(denominator):
        return p, True
    posterior = numerator / denominator
    return min(1.0, max(0.0, posterior)), False


def select_reconciliation_decision(
    prior_commit_probability: float,
    status: ReconciliationStatus,
    recovery_success_probability: float,
    protocol: ReconciliationProtocol,
    sensor: ReconciliationSensor,
    *,
    costs: CostProfile = DEFAULT_COST_PROFILE,
) -> ReconciliationDecision:
    """Select accept/recover/abstain after applying reconciliation semantics.

    RECOVER is considered only for NOT_FOUND plus a complete authoritative
    protocol. FOUND never authorizes replay. INDETERMINATE and protocol-incomplete
    NOT_FOUND results are restricted to ACCEPT/ABSTAIN. A zero-likelihood
    evidence conflict forces ABSTAIN.
    """
    _validate_probability("recovery_success_probability", recovery_success_probability)
    if not isinstance(protocol, ReconciliationProtocol):
        raise ValueError("protocol must be a ReconciliationProtocol")
    if not isinstance(sensor, ReconciliationSensor):
        raise ValueError("sensor must be a ReconciliationSensor")

    posterior, conflict = update_commit_probability(prior_commit_probability, status, sensor)
    retry_authorized = (
        status is ReconciliationStatus.NOT_FOUND
        and protocol.permits_retry_after_not_found
    )
    if conflict:
        allowed = (Decision.ABSTAIN,)
    elif retry_authorized:
        allowed = (Decision.ACCEPT, Decision.RECOVER, Decision.ABSTAIN)
    else:
        allowed = (Decision.ACCEPT, Decision.ABSTAIN)

    result = select_decision(
        posterior,
        recovery_success_probability,
        costs=costs,
        allowed_decisions=allowed,
    )
    if result.decision is Decision.RECOVER and not retry_authorized:
        raise RuntimeError("Safety invariant violated: reconciliation did not authorize retry")
    return ReconciliationDecision(
        decision_result=result,
        posterior_commit_probability=posterior,
        retry_authorized_by_protocol=retry_authorized,
        evidence_conflict=conflict,
    )
