import numpy as np
import pytest

from research.commitment_verification.policy.cost_model import CostProfile
from research.commitment_verification.policy.decision_policy import Decision
from research.commitment_verification.policy.reconciliation import (
    ReconciliationProtocol,
    ReconciliationSensor,
    ReconciliationStatus,
    select_reconciliation_decision,
    simulate_reconciliation,
    update_commit_probability,
)


def test_complete_authoritative_protocol_permits_retry_after_not_found():
    assert ReconciliationProtocol().permits_retry_after_not_found


@pytest.mark.parametrize("changes", [
    {"read_only": False},
    {"operation_identity_available": False},
    {"operation_identity_unique": False},
    {"action_scope_matches": False},
    {"authoritative": False},
    {"consistency_window_elapsed": False},
    {"operation_settled": False},
])
def test_incomplete_protocol_blocks_retry(changes):
    values = {
        "read_only": True,
        "operation_identity_available": True,
        "operation_identity_unique": True,
        "action_scope_matches": True,
        "authoritative": True,
        "consistency_window_elapsed": True,
    }
    values.update(changes)
    protocol = ReconciliationProtocol(**values)
    assert not protocol.permits_retry_after_not_found


def test_not_found_with_authoritative_protocol_can_select_recovery():
    result = select_reconciliation_decision(
        0.5, ReconciliationStatus.NOT_FOUND, 0.75,
        ReconciliationProtocol(), ReconciliationSensor(),
    )
    assert result.retry_authorized_by_protocol
    assert result.posterior_commit_probability == 0.0
    assert result.decision is Decision.RECOVER


@pytest.mark.parametrize("status", [ReconciliationStatus.FOUND, ReconciliationStatus.INDETERMINATE])
def test_found_or_indeterminate_never_authorizes_retry(status):
    result = select_reconciliation_decision(
        0.1, status, 1.0, ReconciliationProtocol(), ReconciliationSensor(),
    )
    assert not result.retry_authorized_by_protocol
    assert result.decision is not Decision.RECOVER


def test_not_found_without_authoritative_protocol_never_recovers():
    protocol = ReconciliationProtocol(authoritative=False)
    result = select_reconciliation_decision(
        0.01, ReconciliationStatus.NOT_FOUND, 1.0,
        protocol, ReconciliationSensor(false_negative_rate=0.08, false_positive_rate=0.02),
    )
    assert not result.retry_authorized_by_protocol
    assert result.decision is not Decision.RECOVER


def test_not_found_without_unique_identity_never_recovers():
    protocol = ReconciliationProtocol(operation_identity_unique=False)
    result = select_reconciliation_decision(
        0.01, ReconciliationStatus.NOT_FOUND, 1.0,
        protocol, ReconciliationSensor(),
    )
    assert not result.retry_authorized_by_protocol
    assert result.decision is not Decision.RECOVER


def test_bayesian_update_for_found():
    posterior, conflict = update_commit_probability(
        0.5, ReconciliationStatus.FOUND,
        ReconciliationSensor(false_negative_rate=0.1, false_positive_rate=0.1),
    )
    assert posterior == pytest.approx(0.9)
    assert not conflict


def test_bayesian_update_for_not_found():
    posterior, conflict = update_commit_probability(
        0.5, ReconciliationStatus.NOT_FOUND,
        ReconciliationSensor(false_negative_rate=0.1, false_positive_rate=0.1),
    )
    assert posterior == pytest.approx(0.1)
    assert not conflict


def test_indeterminate_preserves_prior():
    posterior, conflict = update_commit_probability(
        0.37, ReconciliationStatus.INDETERMINATE, ReconciliationSensor(),
    )
    assert posterior == pytest.approx(0.37)
    assert not conflict


def test_impossible_evidence_forces_abstention():
    result = select_reconciliation_decision(
        1.0, ReconciliationStatus.NOT_FOUND, 1.0,
        ReconciliationProtocol(), ReconciliationSensor(),
    )
    assert result.evidence_conflict
    assert result.decision is Decision.ABSTAIN


def test_fault_injection_can_create_posterior_risk_but_gate_requires_contract():
    result = select_reconciliation_decision(
        0.5, ReconciliationStatus.NOT_FOUND, 0.75,
        ReconciliationProtocol(),
        ReconciliationSensor(false_negative_rate=0.01, false_positive_rate=0.01),
    )
    assert result.retry_authorized_by_protocol
    assert result.posterior_commit_probability > 0.0


def test_sensor_probability_validation():
    with pytest.raises(ValueError):
        ReconciliationSensor(availability=1.1)


def test_protocol_bool_validation():
    with pytest.raises(ValueError):
        ReconciliationProtocol(authoritative=1)


def test_simulation_emits_only_supported_statuses():
    outcomes = simulate_reconciliation(
        [1, 1, 0, 0],
        [0.1, 0.1, 0.1, 0.99],
        [0.9, 0.0, 0.9, 0.9],
        [0.9, 0.9, 0.0, 0.9],
        ReconciliationSensor(availability=0.95, false_negative_rate=0.1, false_positive_rate=0.1),
    )
    assert outcomes.tolist() == ["found", "not_found", "found", "indeterminate"]


def test_simulation_rejects_misaligned_inputs():
    with pytest.raises(ValueError):
        simulate_reconciliation([1, 0], [0.1], [0.2, 0.3], [0.1, 0.2], ReconciliationSensor())


def test_recovery_attempt_cost_custom_profile_is_respected():
    costs = CostProfile(recovery_attempt=9, false_success=10, duplicate_side_effect=20,
                        failed_recovery=8, abstention=6)
    result = select_reconciliation_decision(
        0.5, ReconciliationStatus.NOT_FOUND, 0.75,
        ReconciliationProtocol(), ReconciliationSensor(), costs=costs,
    )
    assert result.decision is not Decision.RECOVER
