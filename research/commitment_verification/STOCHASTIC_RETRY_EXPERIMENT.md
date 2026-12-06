# Stochastic retry probability sweep (v1)

## Why this follows the deterministic retry experiment

The deterministic retry experiment assumed every retry commits. That is useful for isolating the duplicate-versus-recovery mechanism, but it is optimistic and cannot show how policy outcomes change when retries also fail.

This experiment varies the retry-attempt commitment probability `q` over `0.25, 0.50, 0.75, 1.00`.

## Design

- Each repetition contains each of the six first-attempt scenarios exactly once, in a seeded shuffled order (stratified scenario design).
- A seeded random draw, independent of the first-attempt scenario, determines whether a retry commits.
- The same first-attempt scenario schedule and retry random draws are reused across all policies and all q values (paired/common-random-number design).
- The four existing observation-only policies are compared without receiving scenario names, hidden retry draws, or ground truth.
- At most one retry is allowed.
- Each policy/q combination has its own application database, ground-truth ledger, and agent-observation log.

## Explicit assumptions

1. The first-attempt scenario mix is equally weighted by design. This is a balanced stress-test matrix, not an estimate of real-world scenario prevalence.
2. Retry commitment is independent of first-attempt commitment and observation in this version. Real failures may be correlated; later experiments must relax this assumption.
3. A retry commits with probability q and otherwise fails before commitment. Retry success/failure is fully observable after the retry, and no third attempt occurs.
4. The create-record operation is non-idempotent: two committed attempts produce two records.

## Run

```bash
python -m research.commitment_verification.experiments.run_stochastic_retry \
  --repetitions 100 \
  --seed 20261206 \
  --retry-success-probabilities 0.25,0.50,0.75,1.00
```

Each policy/q cell contains `repetitions * 6` logical actions. With 100 repetitions, that is 600 per policy per q. Increase repetitions only after checking runtime and verifying the smaller run.

Outputs are written to `outputs/stochastic_retry_sweep/` (ignored by Git). The runner refuses to overwrite a non-empty output directory; use `--output` for another location.

## Metrics

The summary includes task completion, duplicate-action rate, duplicate record count, retries, retry success/failure, recovery after first-attempt non-commit, and Wilson 95% intervals for completion and duplicate-action proportions.

These are descriptive intervals conditional on the simulator's sampling design. They do not account for model uncertainty or establish real-world generalization.

## Interpretation boundary

This is a stochastic simulator sensitivity analysis for transparent retry baselines. It is not a trained commitment estimator, calibration evaluation, or real-world estimate of retry reliability. The q setting is an experimental control, not a probability learned by the agent.
