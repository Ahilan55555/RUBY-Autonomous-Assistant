import pytest

from experiments.gui_verification.simulator import MockGUIEnvironment
from experiments.gui_verification.verifiers import (
    AcknowledgementVerifier,
    ObservationVerifier,
    HeuristicConfidenceVerifier,
    HistogramCalibrator,
    CalibratedAbstentionVerifier,
)


def make_lost_ack_environment():
    env = MockGUIEnvironment(
        execution_faults={
            "A1": [{
                "apply_effect": True,
                "acknowledgement": "lost",
            }]
        }
    )
    return env


def test_acknowledgement_verifier_trusts_executor_response():
    env = MockGUIEnvironment()
    before = env.observe()

    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    after = env.observe()

    verification = AcknowledgementVerifier().verify_action(
        {"amount": 1}, before, after, result
    )

    assert verification["status"] == "success"


def test_observation_verifier_detects_lost_acknowledgement():
    env = make_lost_ack_environment()
    before = env.observe()

    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    after = env.observe()

    verification = ObservationVerifier().verify_action(
        {"amount": 1}, before, after, result
    )

    assert result["success"] is False
    assert verification["status"] == "success"


def test_observation_verifier_abstains_on_stale_observation():
    env = MockGUIEnvironment(
        observation_faults={"A1": ["stale"]}
    )
    before = env.observe()

    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })

    after = env.observe()

    verification = ObservationVerifier().verify_action(
        {"amount": 1}, before, after, result
    )

    assert verification["status"] == "uncertain"


def test_heuristic_score_is_not_claimed_as_calibrated():
    env = make_lost_ack_environment()
    before = env.observe()
    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })
    after = env.observe()

    verification = HeuristicConfidenceVerifier().verify_action(
        {"amount": 1}, before, after, result
    )

    assert verification["confidence_type"] == "uncalibrated_score"
    assert 0 <= verification["confidence"] <= 1


def test_histogram_calibrator_learns_empirical_bin_frequency():
    calibrator = HistogramCalibrator(
        bins=5,
        smoothing=0,
    )

    calibrator.fit([
        (0.81, 1),
        (0.82, 1),
        (0.83, 1),
        (0.84, 0),
    ])

    assert calibrator.predict(0.82) == pytest.approx(0.75)


def test_calibrator_rejects_prediction_from_unseen_bin():
    calibrator = HistogramCalibrator(bins=5, smoothing=1)
    calibrator.fit([(0.8, 1), (0.9, 0)])

    with pytest.raises(RuntimeError):
        calibrator.predict(0.1)


def test_calibrated_verifier_can_abstain():
    calibrator = HistogramCalibrator(bins=5, smoothing=0)
    calibrator.fit([
        (0.81, 1),
        (0.82, 1),
        (0.83, 1),
        (0.84, 0),
    ])

    env = make_lost_ack_environment()
    before = env.observe()
    result = env.execute({
        "action_id": "A1",
        "operation": "increment",
    })
    after = env.observe()

    verifier = CalibratedAbstentionVerifier(
        calibrator,
        success_threshold=0.80,
        failure_threshold=0.20,
    )

    verification = verifier.verify_action(
        {"amount": 1}, before, after, result
    )

    assert verification["confidence"] == pytest.approx(0.75)
    assert verification["status"] == "uncertain"
    assert verification["confidence_type"] == (
        "histogram_calibrated_probability"
    )
