"""Feature and label schema for the evidence dataset.

Only FEATURES may be supplied to an online commitment estimator. LABELS and
METADATA are evaluation/training artefacts and must remain separate at runtime.
"""

FEATURES = (
    "execution_status",
    "confirmation_status",
    "postcondition_state",
    "observation_age_ms",
    "time_since_action_ms",
    "evidence_source",
)

LABELS = ("committed",)

METADATA = (
    "split",
    "simulation_seed",
    "channel_regime",
    "commit_prior_setting",
    "action_type",
)

SPLITS = ("train", "calibration", "test")
