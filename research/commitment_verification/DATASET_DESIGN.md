# Synthetic commitment-evidence dataset v1

## Purpose

This dataset is a controlled development resource for training and evaluating an initial estimator of whether a non-idempotent create-record action committed. It is **synthetic** and is not a measurement of real desktop-agent reliability.

## Observation/label separation

The generator writes three files per split:

- `*_features.csv`: only agent-observable evidence plus `sample_id` as a join key.
- `*_labels.csv`: the evaluator's binary `committed` label.
- `*_metadata.csv`: evaluator-only simulation metadata, including the hidden channel regime and prior setting.

`sample_id` is never a model feature. The online estimator must receive only the six columns listed in `dataset_manifest.json` under `feature_columns`. Labels and metadata must not be included in inference requests.

## Evidence features

| Feature | Meaning |
|---|---|
| `execution_status` | Agent-visible execution result: success, failed, unknown, or pending. |
| `confirmation_status` | Agent-visible confirmation: success, failure, missing, or pending. |
| `postcondition_state` | Observed state: present, absent, or unavailable. |
| `observation_age_ms` | Age of the UI/postcondition observation when read. |
| `time_since_action_ms` | Elapsed time since the action was issued. |
| `evidence_source` | Source of the postcondition observation. |

## Correlated evidence

A hidden shared channel regime (healthy, degraded, outage, or stale) affects execution status, confirmation status, postcondition availability/accuracy, and observation age. This deliberately avoids assuming that all evidence channels are conditionally independent. The regime is kept in metadata and must never become a model input unless a future experiment explicitly makes an equivalent observable variable available to the agent.

## Splits and reproducibility

The generator produces independent train, calibration, and test splits using separate deterministic seeds derived from the base seed. Each split balances three hidden commitment-prior settings (0.30, 0.50, 0.70). These settings are evaluation metadata, not features. The calibration split is reserved for probability calibration and threshold selection; the test split must remain untouched until model and calibration choices are fixed.

Default size: 6,000 samples per split (18,000 total). Each run writes a manifest containing the seeds, counts, schema, assumptions, and limitations. The output directory must be new or empty; choose a different directory to preserve previous runs.

## Commands

Generate:

```bash
python -m research.commitment_verification.dataset.generator \
  --samples-per-split 6000 \
  --seed 20261206 \
  --output research/commitment_verification/outputs/evidence_dataset_v1
```

Audit:

```bash
python -m research.commitment_verification.dataset.audit \
  --input research/commitment_verification/outputs/evidence_dataset_v1
```

## Limitations

1. The observation and channel probabilities are design assumptions; they require sensitivity analysis.
2. Only one non-idempotent create-record action type is represented.
3. The dataset is generated from a specified synthetic process. Good held-out performance does not establish real-world validity.
4. The class-prior mixture is controlled and may not match deployment prevalence. Report results by hidden prior stratum as well as overall.
5. The test split is a fixed-seed holdout from the same generator family, not an external-domain test.

Before fitting a model, inspect class balance, feature distributions, evidence-pattern diversity, and calibration/test separation. Do not randomly split repeated rows after generation; use the provided splits.
