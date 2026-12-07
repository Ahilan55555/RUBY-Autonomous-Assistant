import pytest

from research.commitment_verification.policy.cost_model import (
    CostProfile,
    expected_costs,
)


def test_default_costs():
    result = expected_costs(0.5, 0.75)

    assert result["accept"] == pytest.approx(5.0)
    assert result["recover"] == pytest.approx(9.5)
    assert result["abstain"] == pytest.approx(6.0)


def test_recovery_cost_when_original_action_did_not_commit():
    result = expected_costs(0.0, 0.75)

    assert result["recover"] == pytest.approx(3.0)


def test_recovery_cost_when_original_action_committed():
    result = expected_costs(1.0, 0.75)

    assert result["recover"] == pytest.approx(16.0)


@pytest.mark.parametrize("p", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_commit_probability(p):
    with pytest.raises(ValueError):
        expected_costs(p, 0.75)


@pytest.mark.parametrize("q", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_recovery_probability(q):
    with pytest.raises(ValueError):
        expected_costs(0.5, q)


def test_negative_cost_rejected():
    with pytest.raises(ValueError):
        CostProfile(duplicate_side_effect=-1)


def test_non_finite_cost_rejected():
    with pytest.raises(ValueError):
        CostProfile(abstention=float("inf"))


def test_custom_cost_profile():
    costs = CostProfile(
        false_success=12,
        duplicate_side_effect=30,
        recovery_attempt=2,
        failed_recovery=10,
        abstention=5,
    )

    result = expected_costs(0.5, 0.5, costs)

    assert result["accept"] == pytest.approx(6.0)
    assert result["recover"] == pytest.approx(12.0)
    assert result["abstain"] == pytest.approx(5.0)
