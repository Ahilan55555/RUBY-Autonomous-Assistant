"""Expected-cost calculations for commitment verification decisions."""

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class CostProfile:
    """Normalized costs used by the decision policy."""

    false_success: float = 10.0
    duplicate_side_effect: float = 20.0
    recovery_attempt: float = 1.0
    failed_recovery: float = 8.0
    abstention: float = 6.0

    def __post_init__(self):
        for name, value in self.__dict__.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must be numeric")

            if not math.isfinite(value) or value < 0:
                raise ValueError(
                    f"{name} must be finite and non-negative"
                )


DEFAULT_COST_PROFILE = CostProfile()


def _validate_probability(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")

    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")


def expected_costs(
    commit_probability: float,
    recovery_success_probability: float,
    costs: CostProfile = DEFAULT_COST_PROFILE,
) -> dict[str, float]:
    """
    Calculate expected costs for accept, recover, and abstain.

    Assumption:
        Recovery success probability is independent of the original
        commitment outcome.
    """

    _validate_probability("commit_probability", commit_probability)
    _validate_probability(
        "recovery_success_probability",
        recovery_success_probability,
    )

    p = commit_probability
    q = recovery_success_probability

    accept = (1.0 - p) * costs.false_success

    recover = (
        costs.recovery_attempt
        + p * q * costs.duplicate_side_effect
        + (1.0 - p) * (1.0 - q) * costs.failed_recovery
    )

    abstain = costs.abstention

    return {
        "accept": accept,
        "recover": recover,
        "abstain": abstain,
    }
