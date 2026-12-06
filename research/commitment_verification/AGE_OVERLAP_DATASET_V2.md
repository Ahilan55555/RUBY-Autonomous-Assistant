# Evidence dataset v2: overlapping observation ages

## Motivation

Dataset v1 assigns substantially different observation-age ranges to hidden communication channels. That makes age a possible shortcut for inferring the channel. The v2 diagnostic removes that channel-specific age signature while preserving the other channel-dependent evidence mechanisms.

## Design

- All hidden channels sample `observation_age_ms` from the same uniform integer range, 100–30,000 ms.
- `time_since_action_ms` is observation age plus an independent 100–1,500 ms delay.
- Postcondition correctness is still affected by the hidden channel and source, but is additionally multiplied by an explicit linear freshness factor that decreases from 1.0 at 100 ms to 0.65 at 30,000 ms.
- Execution and confirmation status distributions, channel frequencies, source frequencies, missingness probabilities, action type, and hidden commitment priors retain the v1 design.
- Train, calibration, and test use distinct RNG seeds. Labels and evaluation metadata remain in separate files.

This design asks whether age can help as an observation-freshness feature when it no longer identifies the hidden channel by its marginal distribution.

## Important interpretation limits

This is a synthetic controlled stress test. The common age range and linear freshness multiplier are explicit assumptions, not empirically measured properties of real desktop applications. The hidden channel still affects baseline postcondition accuracy, status observations, and missingness. A result on v2 therefore does not establish real-world robustness.

## Generate

```bash
python -m research.commitment_verification.dataset.generator_v2 \
  --samples-per-split 6000 \
  --seed 20261207 \
  --output research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207
```

## Run the existing age ablation

```bash
python -m research.commitment_verification.experiments.run_age_ablation \
  --dataset research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207 \
  --output research/commitment_verification/outputs/evidence_age_ablation_v2_seed_20261207 \
  --seed 20261207 \
  --trees 400
```

## Audit age-to-channel predictability

```bash
python -m research.commitment_verification.analysis.audit_age_overlap \
  --dataset research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207 \
  --output research/commitment_verification/outputs/evidence_age_ablation_v2_seed_20261207/age_channel_leakage_audit.json \
  --seed 20261207
```

The audit is evaluator-only. It uses hidden channel labels solely to test whether observation age predicts the simulated channel; it does not add channel labels to the commitment estimator.
