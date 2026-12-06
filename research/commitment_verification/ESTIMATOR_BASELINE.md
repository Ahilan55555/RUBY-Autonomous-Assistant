# Commitment estimator baseline v1

## Objective

Estimate the probability that a non-idempotent create-record action committed,
using only the six agent-visible evidence features in `dataset.schema.FEATURES`.
The ground-truth `committed` label and hidden simulation metadata are evaluator
artifacts, never model inputs.

## Data protocol

- `train_features.csv` + `train_labels.csv`: fit the base estimator.
- `calibration_features.csv` + `calibration_labels.csv`: fit the probability
  calibration map from held-out base-model predictions.
- `test_features.csv` + `test_labels.csv`: final evaluation only.
- Metadata CSVs are loaded separately and used only for evaluator subgroup
  reporting after predictions have been generated.

The dataset generator uses independent seeds for the three splits. This avoids
row-level duplication from a single generated sample set, but all splits still
come from the same synthetic data-generating mechanism. It is not a test of
out-of-distribution generalization.

## Models

1. **Prior-only baseline:** constant probability equal to training-set label
   prevalence. This is a no-feature reference.
2. **Raw logistic regression:** one-hot encode categorical evidence, standardize
   timing features, then fit logistic regression on the training split.
3. **Platt-calibrated logistic regression:** fit the same base model, then fit a
   one-dimensional logistic mapping from base-model logits to labels using only
   the separate calibration split.

The calibrator is not fitted on test labels. Test metrics are final held-out
metrics; calibration-split metrics after fitting the Platt map are explicitly
labelled as in-sample diagnostics.

## Metrics

- Discrimination: ROC-AUC and average precision (PR-AUC).
- Probability quality: Brier score and log loss.
- Calibration: 10-bin equal-width expected calibration error (ECE) and
  reliability-bin summaries.
- Decision-threshold summaries: accuracy and balanced accuracy at 0.5. These
  are descriptive only; the action policy and abstention thresholds are not
  selected in this experiment.

Results are also reported by hidden commitment-prior setting and channel
regime. Those fields are evaluator-only and must never be fed to the model.
Subgroup metrics are descriptive; small subgroups and ECE binning can be noisy.

## Reproducibility

Run the experiment with the same dataset directory and seed to reproduce the
same pipeline and predictions, assuming compatible versions of Python,
NumPy, pandas, and scikit-learn. The fitted base estimator, calibrator,
`test_predictions.csv`, full report, and run manifest are saved in the output
folder.

## Interpretation limits

This is a synthetic baseline for one action type. Performance measures how well
logistic regression learns the assumptions encoded in the generator; it does
not show real-world GUI-agent performance. The hidden prior is balanced across
splits, so the test evaluates interpolation across the same three prior strata,
not deployment under a novel prior or channel. The generator's shared latent
channel creates dependence among evidence streams, but its exact dependency
structure is still a simulation assumption.

A high ROC-AUC does not imply calibrated probabilities. Calibration is assessed
separately with Brier score, log loss, ECE, reliability summaries, and subgroup
metrics. A single pooled ECE must not be used to conceal subgroup miscalibration.

This experiment does not implement abstention, recovery, or retry decisions.
Those are subsequent policy-evaluation stages and must be evaluated without
using test labels for threshold tuning.
