import pytest

from research.commitment_verification.policy.decision_policy import (
    Decision,
    select_decision,
)


def test_selects_recover_when_recovery_has_lowest_expected_cost():
    result = select_decision(0.0, 0.75)

    assert result.decision is Decision.RECOVER
    assert result.selected_cost == pytest.approx(3.0)


def test_selects_abstain_in_uncertain_cost_region():
    result = select_decision(0.3, 0.75)

    assert result.decision is Decision.ABSTAIN
    assert result.selected_cost == pytest.approx(6.0)


def test_selects_accept_when_commit_probability_is_high():
    result = select_decision(0.8, 0.75)

    assert result.decision is Decision.ACCEPT
    assert result.selected_cost == pytest.approx(2.0)


def test_disallowed_recovery_cannot_be_selected():
    result = select_decision(
        commit_probability=0.0,
        recovery_success_probability=0.75,
        allowed_decisions={Decision.ACCEPT, Decision.ABSTAIN},
    )

    assert result.decision is Decision.ABSTAIN
    assert Decision.RECOVER not in result.allowed_decisions


def test_can_select_between_accept_and_abstain_only():
    result = select_decision(
        commit_probability=0.8,
        recovery_success_probability=0.75,
        allowed_decisions={Decision.ACCEPT, Decision.ABSTAIN},
    )

    assert result.decision is Decision.ACCEPT


def test_rejects_empty_allowed_decisions():
    with pytest.raises(ValueError, match="At least one decision"):
        select_decision(0.5, 0.75, allowed_decisions=set())


def test_rejects_unknown_allowed_decision():
    with pytest.raises(ValueError, match="only Decision values"):
        select_decision(0.5, 0.75, allowed_decisions={"recover"})


def test_abstain_wins_exact_tie_with_accept():
    # At p=0.4, accept cost = 6 and abstain cost = 6.
    result = select_decision(0.4, 0.75)

    assert result.decision is Decision.ABSTAIN


def test_accept_wins_tie_with_recover_when_abstain_is_disallowed():
    # With these costs, accept and recover tie at p = 7/23.
    result = select_decision(
        commit_probability=7 / 23,
        recovery_success_probability=0.75,
        allowed_decisions={Decision.ACCEPT, Decision.RECOVER},
    )

    assert result.decision is Decision.ACCEPT


def test_result_includes_all_costs_and_selected_cost():
    result = select_decision(0.3, 0.75)

    assert set(result.expected_costs) == {"accept", "recover", "abstain"}
    assert result.selected_cost == result.expected_costs[result.decision.value]


@pytest.mark.parametrize("p", [-0.01, 1.01, float("nan"), float("inf")])
def test_invalid_commit_probability_is_rejected(p):
    with pytest.raises(ValueError):
        select_decision(p, 0.75)


@pytest.mark.parametrize("q", [-0.01, 1.01, float("nan"), float("inf")])
def test_invalid_recovery_probability_is_rejected(q):
    with pytest.raises(ValueError):
        select_decision(0.5, q)
