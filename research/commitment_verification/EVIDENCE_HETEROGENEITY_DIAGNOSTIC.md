# Evidence heterogeneity diagnostic v1

## Purpose

Investigate why the v1 global commitment estimator has poor performance in the
synthetic outage subgroup. This experiment compares a global model, a model
without postcondition evidence, a global model with observable age interactions,
a nonlinear random-forest baseline, and channel-conditioned diagnostic models.

## Models

- `global_lr_all`: existing global logistic regression on the six observable features.
- `global_lr_no_postcondition`: removes `postcondition_state`.
- `global_lr_age_interactions`: adds training-derived observation-age quantile bands
  and interactions with postcondition, execution, and confirmation status.
- `global_random_forest`: nonlinear model using the six observable features.
- `oracle_conditioned_lr:<channel>`: trains one model within each hidden channel
  subset. Hidden channel metadata is used only by the evaluator to select rows;
  it is not included as a predictive feature. This is a diagnostic oracle, not a
  deployable model unless a separate channel detector is developed and validated.

## Important evaluation caveat

The v1 test split has already been inspected in earlier diagnostics and model
comparisons. It is therefore a development diagnostic set, not an untouched final
holdout. Results from this script are exploratory and must not be presented as
final confirmatory performance. After model design is frozen, create a new
independent dataset seed for final evaluation.

## Run

```bash
python -m research.commitment_verification.experiments.diagnose_evidence_heterogeneity \
  --dataset research/commitment_verification/outputs/evidence_dataset_v1_seed_20261206 \
  --output research/commitment_verification/outputs/evidence_heterogeneity_diagnostic_v1 \
  --seed 20261206 \
  --trees 400
```

The age-interaction cut points are fitted from training observations only. The
hidden channel is never passed to any model as a predictive feature.

## Outputs

- `diagnostic_report.json`: complete experiment metadata and metrics.
- `diagnostic_metrics.csv`: overall, channel subgroup, and oracle-conditioned metrics.
- `test_predictions_diagnostic.csv`: development-set predictions for reproducible inspection.
- `run_manifest.json`: software version and input-file SHA-256 hashes.

The experiment evaluates raw probability outputs. It does not calibrate them.
