import numpy as np
import pytest

from research.commitment_verification.experiments.run_reconciliation_miscalibration import (
    evaluate_miscalibration_cell,
    miscalibration_direction,
    validate_probability_grid,
)
from research.commitment_verification.policy.reconciliation import (
    ReconciliationProtocol,
    ReconciliationSensor,
    ReconciliationStatus,
    simulate_reconciliation,
)


def test_probability_grid_validates_and_preserves_order():
    assert validate_probability_grid("rates", [0, 0.01, 0.1]) == (0.0, 0.01, 0.1)


@pytest.mark.parametrize("values", [[], [0.1, 0.1], [-0.1], [1.1], [float("nan")], [0.2, 0.1]])
def test_probability_grid_rejects_invalid_values(values):
    with pytest.raises(ValueError):
        validate_probability_grid("rates", values)


def test_miscalibration_direction():
    assert miscalibration_direction(0.05, 0.01) == "underestimated"
    assert miscalibration_direction(0.05, 0.05) == "matched"
    assert miscalibration_direction(0.05, 0.10) == "overestimated"


def test_invalid_miscalibration_direction_rejected():
    with pytest.raises(ValueError):
        miscalibration_direction(1.1, 0.1)


def test_actual_sensor_generates_status_but_does_not_set_policy_assumption():
    committed = [1, 1]
    availability = [0.1, 0.1]
    fn_draws = [0.2, 0.8]
    fp_draws = [0.5, 0.5]
    actual_sensor = ReconciliationSensor(availability=1.0, false_negative_rate=0.5)
    statuses = simulate_reconciliation(committed, availability, fn_draws, fp_draws, actual_sensor)
    assert list(statuses) == ["not_found", "found"]


def test_underestimated_rate_can_authorize_recovery_after_false_not_found():
    # The status is a false NOT_FOUND for a committed action, generated using
    # an actual FNR of 100%; policy is incorrectly told that FNR is zero.
    result = evaluate_miscalibration_cell(
        probabilities=[0.9],
        labels=[1],
        statuses=[ReconciliationStatus.NOT_FOUND.value],
        retry_uniforms=[0.0],
        recovery_success_probability=1.0,
        assumed_sensor=ReconciliationSensor(availability=1.0, false_negative_rate=0.0),
        protocol=ReconciliationProtocol(),
    )
    assert result["decisions"][0] == "recover"
    assert result["metrics"]["actions_with_duplicate_side_effects"] == 1
    assert result["metrics"]["post_reconciliation_brier_score"] == pytest.approx(1.0)


def test_overestimated_rate_can_avoid_duplicate_but_cause_false_success():
    # The action did not commit and NOT_FOUND is correct, but the policy has a
    # high prior and overestimates sensor FNR. It underweights negative evidence
    # and accepts a genuinely uncommitted action.
    result = evaluate_miscalibration_cell(
        probabilities=[0.9],
        labels=[0],
        statuses=[ReconciliationStatus.NOT_FOUND.value],
        retry_uniforms=[0.0],
        recovery_success_probability=1.0,
        assumed_sensor=ReconciliationSensor(availability=1.0, false_negative_rate=0.10),
        protocol=ReconciliationProtocol(),
    )
    assert result["decisions"][0] == "accept"
    assert result["metrics"]["actions_with_duplicate_side_effects"] == 0
    assert result["metrics"]["false_success_accepts"] == 1


def test_protocol_still_blocks_recovery_for_non_authoritative_lookup():
    result = evaluate_miscalibration_cell(
        probabilities=[0.01],
        labels=[0],
        statuses=[ReconciliationStatus.NOT_FOUND.value],
        retry_uniforms=[0.0],
        recovery_success_probability=1.0,
        assumed_sensor=ReconciliationSensor(availability=1.0, false_negative_rate=0.01),
        protocol=ReconciliationProtocol(authoritative=False),
    )
    assert result["decisions"][0] != "recover"
    assert not bool(result["authorized"][0])
