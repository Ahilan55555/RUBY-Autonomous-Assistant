"""Independent verification strategies for simulated GUI actions."""


def extract_evidence(task, before, after, execution_result):
    """Extract verifier-visible evidence. Never accesses ground truth."""

    ack_success = (
        isinstance(execution_result, dict)
        and execution_result.get("success") is True
    )

    observation_available = (
        isinstance(after, dict)
        and after.get("success") is True
    )

    observation_fresh = (
        observation_available
        and isinstance(before, dict)
        and after.get("observation_sequence", -1)
        > before.get("observation_sequence", -1)
    )

    expected_delta = task.get("amount", 1)
    delta_matches = False
    delta_unchanged = False

    if observation_fresh:
        before_value = before.get("counter")
        after_value = after.get("counter")

        if (
            isinstance(before_value, int)
            and isinstance(after_value, int)
            and isinstance(expected_delta, int)
            and not isinstance(expected_delta, bool)
        ):
            delta_matches = (
                after_value == before_value + expected_delta
            )
            delta_unchanged = after_value == before_value

    return {
        "ack_success": ack_success,
        "observation_available": observation_available,
        "observation_fresh": observation_fresh,
        "delta_matches": delta_matches,
        "delta_unchanged": delta_unchanged,
    }


def heuristic_confidence(evidence):
    """Uncalibrated evidence score; not a probability estimate."""

    score = 0.50

    if evidence["ack_success"]:
        score += 0.25
    else:
        score -= 0.10

    if evidence["observation_fresh"]:
        score += 0.10

    if evidence["delta_matches"]:
        score += 0.30
    elif evidence["delta_unchanged"]:
        score -= 0.30

    return max(0.0, min(1.0, score))


class AcknowledgementVerifier:

    def verify_action(self, task, before, after, execution_result):
        if not isinstance(execution_result, dict):
            return {"status": "uncertain"}

        status = (
            "success"
            if execution_result.get("success") is True
            else "failure"
        )

        return {
            "status": status,
            "method": "acknowledgement_only",
        }


class ObservationVerifier:

    def verify_action(self, task, before, after, execution_result):
        evidence = extract_evidence(
            task, before, after, execution_result
        )

        if not evidence["observation_fresh"]:
            return {
                "status": "uncertain",
                "method": "observation_only",
                "evidence": evidence,
            }

        if evidence["delta_matches"]:
            status = "success"
        elif evidence["delta_unchanged"]:
            status = "failure"
        else:
            status = "uncertain"

        return {
            "status": status,
            "method": "observation_only",
            "evidence": evidence,
        }


class HeuristicConfidenceVerifier:

    def __init__(self, success_threshold=0.80, failure_threshold=0.20):
        if not 0 <= failure_threshold < success_threshold <= 1:
            raise ValueError("Invalid confidence thresholds.")

        self.success_threshold = success_threshold
        self.failure_threshold = failure_threshold

    def verify_action(self, task, before, after, execution_result):
        evidence = extract_evidence(
            task, before, after, execution_result
        )
        confidence = heuristic_confidence(evidence)

        if confidence >= self.success_threshold:
            status = "success"
        elif confidence <= self.failure_threshold:
            status = "failure"
        else:
            status = "uncertain"

        return {
            "status": status,
            "method": "heuristic_confidence",
            "confidence": confidence,
            "confidence_type": "uncalibrated_score",
            "evidence": evidence,
        }


class HistogramCalibrator:
    """Histogram-binning calibration fitted on a separate dataset."""

    def __init__(self, bins=5, smoothing=1.0):
        if bins < 1 or smoothing < 0:
            raise ValueError("Invalid calibration settings.")

        self.bins = bins
        self.smoothing = smoothing
        self.bin_probabilities = {}
        self.fitted = False

    def _bin(self, score):
        score = max(0.0, min(1.0, float(score)))
        return min(int(score * self.bins), self.bins - 1)

    def fit(self, samples):
        """Samples are (uncalibrated_score, ground_truth_label)."""

        counts = {}
        positives = {}

        for score, label in samples:
            if label not in (0, 1, False, True):
                raise ValueError("Labels must be binary.")

            index = self._bin(score)
            counts[index] = counts.get(index, 0) + 1
            positives[index] = positives.get(index, 0) + int(label)

        if not counts:
            raise ValueError("Calibration dataset is empty.")

        self.bin_probabilities = {}

        for index, count in counts.items():
            positive_count = positives[index]
            self.bin_probabilities[index] = (
                positive_count + self.smoothing
            ) / (count + 2 * self.smoothing)

        self.fitted = True
        return self

    def predict(self, score):
        if not self.fitted:
            raise RuntimeError("Calibrator has not been fitted.")

        index = self._bin(score)

        if index not in self.bin_probabilities:
            raise RuntimeError(
                "No calibration samples in the requested score bin."
            )

        return self.bin_probabilities[index]


class CalibratedAbstentionVerifier:

    def __init__(
        self,
        calibrator,
        success_threshold=0.80,
        failure_threshold=0.20,
    ):
        if not 0 <= failure_threshold < success_threshold <= 1:
            raise ValueError("Invalid calibrated thresholds.")

        self.calibrator = calibrator
        self.success_threshold = success_threshold
        self.failure_threshold = failure_threshold

    def verify_action(self, task, before, after, execution_result):
        evidence = extract_evidence(
            task, before, after, execution_result
        )

        raw_score = heuristic_confidence(evidence)
        probability = self.calibrator.predict(raw_score)

        if probability >= self.success_threshold:
            status = "success"
        elif probability <= self.failure_threshold:
            status = "failure"
        else:
            status = "uncertain"

        return {
            "status": status,
            "method": "calibrated_abstention",
            "raw_score": raw_score,
            "confidence": probability,
            "confidence_type": "histogram_calibrated_probability",
            "evidence": evidence,
        }
