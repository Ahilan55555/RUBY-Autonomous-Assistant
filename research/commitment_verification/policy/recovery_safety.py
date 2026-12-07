"""Replayability checks that gate automatic recovery retries.

This module does not execute retries, reconciliation, or compensation. It
returns the permitted decision set and a safe next recovery path for a caller.
The caller must use ``allowed_decisions`` when invoking ``select_decision``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .decision_policy import Decision


class Replayability(str, Enum):
    """How safely an action can be repeated."""

    IDEMPOTENT = "idempotent"
    IDEMPOTENCY_KEY_PROTECTED = "idempotency_key_protected"
    NON_IDEMPOTENT_UNPROTECTED = "non_idempotent_unprotected"
    UNKNOWN = "unknown"


class RecoveryPath(str, Enum):
    """Safe path recommended when the decision policy requests recovery."""

    AUTOMATIC_RETRY = "automatic_retry"
    READ_ONLY_RECONCILIATION = "read_only_reconciliation"
    COMPENSATION_REQUIRES_SEPARATE_AUTHORIZATION = (
        "compensation_requires_separate_authorization"
    )
    HUMAN_SUPERVISION = "human_supervision"


@dataclass(frozen=True)
class RecoverySafetyResult:
    """Safety assessment to apply before enabling a retry decision.

    ``allowed_decisions`` is intended to be passed directly to
    ``decision_policy.select_decision``. RECOVER is present only when automatic
    retry is safe under the supplied replayability information.

    If retry is not permitted, ``recovery_path`` identifies a non-retry
    alternative. This module does not execute that alternative.
    """

    replayability: Replayability
    automatic_retry_allowed: bool
    recovery_path: RecoveryPath
    allowed_decisions: tuple[Decision, ...]
    idempotency_key_to_reuse: str | None
    reason: str


def _validate_bool(name: str, value: bool) -> None:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a boolean")


def _fallback_path(
    *,
    safe_reconciliation_available: bool,
    safe_compensation_available: bool,
) -> RecoveryPath:
    if safe_reconciliation_available:
        return RecoveryPath.READ_ONLY_RECONCILIATION
    if safe_compensation_available:
        return RecoveryPath.COMPENSATION_REQUIRES_SEPARATE_AUTHORIZATION
    return RecoveryPath.HUMAN_SUPERVISION


def assess_recovery_safety(
    replayability: Replayability,
    *,
    idempotency_key: str | None = None,
    safe_reconciliation_available: bool = True,
    safe_compensation_available: bool = False,
) -> RecoverySafetyResult:
    """Determine whether automatic retry may be included in the policy.

    Rules:
      * Idempotent actions may be retried.
      * Idempotency-key-protected actions may be retried only when a non-empty
        stable key is supplied; the exact same key must be reused.
      * Unprotected non-idempotent and unknown actions may not be retried.
      * When retry is unsafe, prefer read-only reconciliation, then a
        separately authorized compensation path, otherwise human supervision.

    The function is deliberately fail-closed for unknown replayability.
    """

    if not isinstance(replayability, Replayability):
        raise ValueError("replayability must be a Replayability value")
    _validate_bool("safe_reconciliation_available", safe_reconciliation_available)
    _validate_bool("safe_compensation_available", safe_compensation_available)

    if idempotency_key is not None and not isinstance(idempotency_key, str):
        raise ValueError("idempotency_key must be a string or None")

    if replayability is Replayability.IDEMPOTENT:
        return RecoverySafetyResult(
            replayability=replayability,
            automatic_retry_allowed=True,
            recovery_path=RecoveryPath.AUTOMATIC_RETRY,
            allowed_decisions=(Decision.ACCEPT, Decision.RECOVER, Decision.ABSTAIN),
            idempotency_key_to_reuse=None,
            reason="The action is declared idempotent and may be safely replayed.",
        )

    if replayability is Replayability.IDEMPOTENCY_KEY_PROTECTED:
        if idempotency_key is not None and idempotency_key.strip():
            return RecoverySafetyResult(
                replayability=replayability,
                automatic_retry_allowed=True,
                recovery_path=RecoveryPath.AUTOMATIC_RETRY,
                allowed_decisions=(Decision.ACCEPT, Decision.RECOVER, Decision.ABSTAIN),
                idempotency_key_to_reuse=idempotency_key,
                reason=(
                    "The action is protected by an idempotency key. Any retry "
                    "must reuse the exact same key."
                ),
            )

        reason = (
            "The action requires an idempotency key, but no non-empty stable "
            "key was supplied; automatic retry is blocked."
        )
    elif replayability is Replayability.NON_IDEMPOTENT_UNPROTECTED:
        reason = (
            "The action is non-idempotent and has no replay protection; "
            "automatic retry is blocked."
        )
    else:
        reason = (
            "Action replayability is unknown; automatic retry is blocked "
            "conservatively."
        )

    return RecoverySafetyResult(
        replayability=replayability,
        automatic_retry_allowed=False,
        recovery_path=_fallback_path(
            safe_reconciliation_available=safe_reconciliation_available,
            safe_compensation_available=safe_compensation_available,
        ),
        allowed_decisions=(Decision.ACCEPT, Decision.ABSTAIN),
        idempotency_key_to_reuse=None,
        reason=reason,
    )
