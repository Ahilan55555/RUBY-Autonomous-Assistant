import pytest

from research.commitment_verification.policy.decision_policy import (
    Decision,
    select_decision,
)
from research.commitment_verification.policy.recovery_safety import (
    RecoveryPath,
    Replayability,
    assess_recovery_safety,
)


def test_idempotent_action_allows_automatic_retry():
    result = assess_recovery_safety(Replayability.IDEMPOTENT)

    assert result.automatic_retry_allowed is True
    assert result.recovery_path is RecoveryPath.AUTOMATIC_RETRY
    assert Decision.RECOVER in result.allowed_decisions
    assert result.idempotency_key_to_reuse is None


def test_key_protected_action_allows_retry_with_same_key():
    stable_key = "operation-123"
    result = assess_recovery_safety(
        Replayability.IDEMPOTENCY_KEY_PROTECTED,
        idempotency_key=stable_key,
    )

    assert result.automatic_retry_allowed is True
    assert result.idempotency_key_to_reuse == stable_key
    assert Decision.RECOVER in result.allowed_decisions
    assert "same key" in result.reason


def test_key_protected_action_without_key_blocks_retry():
    result = assess_recovery_safety(Replayability.IDEMPOTENCY_KEY_PROTECTED)

    assert result.automatic_retry_allowed is False
    assert Decision.RECOVER not in result.allowed_decisions
    assert result.recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION


def test_key_protected_action_with_blank_key_blocks_retry():
    result = assess_recovery_safety(
        Replayability.IDEMPOTENCY_KEY_PROTECTED,
        idempotency_key="   ",
    )

    assert result.automatic_retry_allowed is False
    assert Decision.RECOVER not in result.allowed_decisions


def test_unprotected_non_idempotent_action_blocks_retry():
    result = assess_recovery_safety(Replayability.NON_IDEMPOTENT_UNPROTECTED)

    assert result.automatic_retry_allowed is False
    assert result.allowed_decisions == (Decision.ACCEPT, Decision.ABSTAIN)
    assert result.recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION


def test_unknown_replayability_fails_closed():
    result = assess_recovery_safety(Replayability.UNKNOWN)

    assert result.automatic_retry_allowed is False
    assert Decision.RECOVER not in result.allowed_decisions
    assert result.recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION


def test_compensation_is_selected_when_reconciliation_is_unavailable():
    result = assess_recovery_safety(
        Replayability.NON_IDEMPOTENT_UNPROTECTED,
        safe_reconciliation_available=False,
        safe_compensation_available=True,
    )

    assert result.recovery_path is (
        RecoveryPath.COMPENSATION_REQUIRES_SEPARATE_AUTHORIZATION
    )
    assert result.automatic_retry_allowed is False


def test_human_supervision_is_selected_when_no_safe_path_exists():
    result = assess_recovery_safety(
        Replayability.NON_IDEMPOTENT_UNPROTECTED,
        safe_reconciliation_available=False,
        safe_compensation_available=False,
    )

    assert result.recovery_path is RecoveryPath.HUMAN_SUPERVISION
    assert result.automatic_retry_allowed is False


def test_reconciliation_has_priority_over_compensation():
    result = assess_recovery_safety(
        Replayability.NON_IDEMPOTENT_UNPROTECTED,
        safe_reconciliation_available=True,
        safe_compensation_available=True,
    )

    assert result.recovery_path is RecoveryPath.READ_ONLY_RECONCILIATION


def test_safety_result_can_be_passed_to_decision_selector():
    safety = assess_recovery_safety(Replayability.NON_IDEMPOTENT_UNPROTECTED)
    result = select_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        allowed_decisions=safety.allowed_decisions,
    )

    assert result.decision is Decision.ABSTAIN
    assert Decision.RECOVER not in result.allowed_decisions


def test_idempotent_safety_allows_cost_model_to_choose_recovery():
    safety = assess_recovery_safety(Replayability.IDEMPOTENT)
    result = select_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        allowed_decisions=safety.allowed_decisions,
    )

    assert result.decision is Decision.RECOVER


@pytest.mark.parametrize("value", ["idempotent", "unknown", None, 1])
def test_invalid_replayability_value_is_rejected(value):
    with pytest.raises(ValueError, match="Replayability"):
        assess_recovery_safety(value)


@pytest.mark.parametrize("value", [1, "yes", None])
def test_reconciliation_flag_must_be_boolean(value):
    with pytest.raises(ValueError, match="safe_reconciliation_available"):
        assess_recovery_safety(
            Replayability.NON_IDEMPOTENT_UNPROTECTED,
            safe_reconciliation_available=value,
        )


@pytest.mark.parametrize("value", [1, "yes", None])
def test_compensation_flag_must_be_boolean(value):
    with pytest.raises(ValueError, match="safe_compensation_available"):
        assess_recovery_safety(
            Replayability.NON_IDEMPOTENT_UNPROTECTED,
            safe_compensation_available=value,
        )


def test_idempotency_key_must_be_string_or_none():
    with pytest.raises(ValueError, match="idempotency_key"):
        assess_recovery_safety(
            Replayability.IDEMPOTENCY_KEY_PROTECTED,
            idempotency_key=123,
        )
