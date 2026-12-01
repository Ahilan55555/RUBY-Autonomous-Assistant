"""Metrics for evaluating GUI action verification."""

from collections import defaultdict


def calibration_metrics(probabilities, labels, bins=10):
    if len(probabilities) != len(labels):
        raise ValueError("Probabilities and labels must have equal lengths.")

    if not probabilities:
        return {"brier_score": None, "ece": None}

    if bins < 1:
        raise ValueError("bins must be positive.")

    brier = sum(
        (p - y) ** 2
        for p, y in zip(probabilities, labels)
    ) / len(labels)

    groups = defaultdict(list)

    for probability, label in zip(probabilities, labels):
        if not 0 <= probability <= 1:
            raise ValueError("Probabilities must be in [0, 1].")

        if label not in (0, 1):
            raise ValueError("Labels must be binary.")

        index = min(int(probability * bins), bins - 1)
        groups[index].append((probability, label))

    ece = 0.0

    for group in groups.values():
        average_probability = sum(p for p, _ in group) / len(group)
        observed_frequency = sum(y for _, y in group) / len(group)

        ece += (
            len(group) / len(labels)
            * abs(average_probability - observed_frequency)
        )

    return {
        "brier_score": brier,
        "ece": ece,
    }


def evaluate_records(records):
    """Evaluate final decisions against independent ground truth."""

    if not records:
        raise ValueError("No evaluation records supplied.")

    tp = fp = tn = fn = abstentions = 0
    missed_effects = successful_effects = 0
    completed_tasks = 0
    duplicate_effects = 0

    probabilities = []
    probability_labels = []

    for record in records:
        truth = bool(record["ground_truth_effect"])
        status = record["verification_status"]
        effect_count = record["effect_count"]

        if effect_count > 0:
            successful_effects += 1

            if status != "success":
                missed_effects += 1

        if effect_count > 0 and status == "success":
            completed_tasks += 1

        duplicate_effects += record.get("duplicate_effects", 0)

        if status == "success":
            if truth:
                tp += 1
            else:
                fp += 1

        elif status == "failure":
            if truth:
                fn += 1
            else:
                tn += 1

        elif status == "uncertain":
            abstentions += 1

        else:
            raise ValueError(f"Unknown verification status: {status}")

        probability = record.get("calibrated_probability")

        if probability is not None:
            probabilities.append(probability)
            probability_labels.append(int(truth))

    total = len(records)
    calibration = calibration_metrics(
        probabilities,
        probability_labels,
    )

    return {
        "trials": total,
        "true_positive": tp,
        "false_positive": fp,
        "true_negative": tn,
        "false_negative": fn,
        "false_success_rate": (
            fp / max(1, sum(
                not record["ground_truth_effect"]
                for record in records
            ))
        ),
        "false_failure_rate": (
            fn / max(1, successful_effects)
        ),
        "missed_side_effects": missed_effects,
        "missed_side_effect_rate": (
            missed_effects / max(1, successful_effects)
        ),
        "duplicate_side_effects": duplicate_effects,
        "abstentions": abstentions,
        "abstention_rate": abstentions / total,
        "verified_task_completions": completed_tasks,
        "verified_completion_rate": completed_tasks / total,
        **calibration,
    }
