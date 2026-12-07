import pytest

from research.commitment_verification.policy.decision_policy import Decision
from research.commitment_verification.policy.recovery_safety import (
    RecoveryPath,
    Replayability,
)
from research.commitment_verification.policy.safe_decision import (
    select_safe_decision,
)


def test_idempotent_action_can_select_automatic_recovery():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.IDEMPOTENT,
    )

    assert result.decision is Decision.RECOVER
    assert result.automatic_retry_authorized is True
    assert result.recovery_safety.recovery_path is RecoveryPath.AUTOMATIC_RETRY
    assert result.blocked_recovery_path is None


def test_protected_action_can_recover_with_stable_key():
    key = "operation-abc-123"
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.IDEMPOTENCY_KEY_PROTECTED,
        idempotency_key=key,
    )

    assert result.decision is Decision.RECOVER
    assert result.automatic_retry_authorized is True
    assert result.recovery_safety.idempotency_key_to_reuse == key


def test_protected_action_without_key_cannot_recover():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.IDEMPOTENCY_KEY_PROTECTED,
    )

    assert result.decision is Decision.ABSTAIN
    assert result.automatic_retry_authorized is False
    assert result.blocked_recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION
    assert Decision.RECOVER not in result.decision_result.allowed_decisions


def test_unprotected_non_idempotent_action_cannot_recover():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.NON_IDEMPOTENT_UNPROTECTED,
    )

    assert result.decision is Decision.ABSTAIN
    assert result.automatic_retry_authorized is False
    assert result.blocked_recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION
    assert Decision.RECOVER not in result.decision_result.allowed_decisions


def test_unknown_replayability_fails_closed():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.UNKNOWN,
    )

    assert result.decision is Decision.ABSTAIN
    assert result.automatic_retry_authorized is False
    assert result.blocked_recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION


def test_unprotected_action_can_recommend_separately_authorized_compensation():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.NON_IDEMPOTENT_UNPROTECTED,
        safe_reconciliation_available=False,
        safe_compensation_available=True,
    )

    assert result.decision is Decision.ABSTAIN
    assert result.blocked_recovery_path is RecoveryPath.COMPENSATION_REQUIRES_SEPARATE_AUTHORIZATION


def test_unprotected_action_falls_back_to_human_supervision():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.NON_IDEMPOTENT_UNPROTECTED,
        safe_reconciliation_available=False,
        safe_compensation_available=False,
    )

    assert result.decision is Decision.ABSTAIN
    assert result.blocked_recovery_path is RecoveryPath.HUMAN_SUPERVISION


def test_unsafe_replayability_does_not_prevent_accepting_high_probability():
    result = select_safe_decision(
        commit_probability=0.9,
        recovery_success_probability=0.75,
        replayability=Replayability.NON_IDEMPOTENT_UNPROTECTED,
    )

    assert result.decision is Decision.ACCEPT
    assert result.automatic_retry_authorized is False
    assert result.blocked_recovery_path is None


def test_idempotent_action_can_still_abstain_when_costs_favour_abstention():
    result = select_safe_decision(
        commit_probability=0.3,
        recovery_success_probability=0.75,
        replayability=Replayability.IDEMPOTENT,
    )

    assert result.decision is Decision.ABSTAIN
    assert result.automatic_retry_authorized is False


def test_whitespace_idempotency_key_is_rejected_for_retry():
    result = select_safe_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        replayability=Replayability.IDEMPOTENCY_KEY_PROTECTED,
        idempotency_key="   ",
    )

    assert result.decision is Decision.ABSTAIN
    assert result.automatic_retry_authorized is False


def test_invalid_replayability_is_rejected():
    with pytest.raises(ValueError, match="Replayability"):
        select_safe_decision(0.5, 0.75, "unknown")


def test_invalid_probability_is_rejected_even_when_recovery_is_blocked():
    with pytest.raises(ValueError):
        select_safe_decision(
            commit_probability=1.2,
            recovery_success_probability=0.75,
            replayability=Replayability.NON_IDEMPOTENT_UNPROTECTED,
        )
