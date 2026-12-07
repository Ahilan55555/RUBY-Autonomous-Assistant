from pathlib import Path

import numpy as np
import pytest

from research.commitment_verification.experiments.run_reconciliation_experiment import (
    default_profiles,
    _validate_q,
)
from research.commitment_verification.policy.reconciliation import ReconciliationStatus


def test_default_profiles_include_authoritative_and_non_authoritative_cases():
    profiles = {p.name: p for p in default_profiles()}
    assert profiles["authoritative_exact"].protocol.permits_retry_after_not_found
    assert profiles["authoritative_fault_injection_1pct"].protocol.permits_retry_after_not_found
    assert not profiles["eventually_consistent_replica"].protocol.permits_retry_after_not_found
    assert not profiles["missing_unique_operation_identity"].protocol.permits_retry_after_not_found


def test_q_validation():
    assert _validate_q([0.25, 0.75]) == (0.25, 0.75)
    with pytest.raises(ValueError):
        _validate_q([])
    with pytest.raises(ValueError):
        _validate_q([0.5, 0.5])
    with pytest.raises(ValueError):
        _validate_q([1.1])


def test_profile_contract_is_fail_closed_for_replica():
    profile = next(p for p in default_profiles() if p.name == "eventually_consistent_replica")
    assert not profile.protocol.permits_retry_after_not_found
    assert profile.sensor.false_negative_rate > 0


def test_profiles_have_stable_unique_names():
    names = [p.name for p in default_profiles()]
    assert len(names) == len(set(names))
