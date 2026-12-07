# Confirmatory Evaluation Runner

## Purpose

`confirmatory/run_confirmatory_evaluation.py` runs the preregistered ten-seed evaluation against the already prepared `confirmatory_datasets_v1` bundle.

It reuses the frozen `run_reconciliation_miscalibration.run_experiment` implementation. It does **not** modify the dataset generator, estimators, calibrators, cost profile, reconciliation model, decision policy, or per-action simulation logic. It adds orchestration, status/provenance normalization, predictive metrics, and paired seed-level inference.

The source runner labels every execution as exploratory because it was originally written for development data. This wrapper changes only those descriptive status and test-split provenance strings after invocation. It preserves the original status in `source_runner_declared_status`; numerical CSV values, predictions, models, and policy outcomes are not changed.

## Install

From the repository root, extract the package and run the focused test:

```bash
unzip -o ~/Downloads/confirmatory_evaluation_runner_package.zip -d ~/ruby

PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  research/commitment_verification/tests/test_confirmatory_evaluation.py
```

Run the full suite as well. The previous baseline was 191 tests; this package adds 7 focused tests.

## Commit before evaluation

The runner refuses to execute with a dirty Git working tree. Review and commit the orchestration code, tests, and this document before evaluating any confirmatory test split:

```bash
git add research/commitment_verification/confirmatory/run_confirmatory_evaluation.py
git add research/commitment_verification/tests/test_confirmatory_evaluation.py
git add research/commitment_verification/CONFIRMATORY_EVALUATION.md

git diff --cached --check
git diff --cached --stat
```

Commit and push on `research/calibrated-post-action-verification`. Do not modify the frozen generator, estimator, cost, or policy source files.

## Run

```bash
python -m research.commitment_verification.confirmatory.run_confirmatory_evaluation \
  --dataset-root research/commitment_verification/outputs/confirmatory_datasets_v1 \
  --output research/commitment_verification/outputs/confirmatory_evaluation_v1
```

The runner will:

1. Require a clean Git tree and record the evaluation commit.
2. Re-run the ten-dataset audit, including source and file hash verification.
3. Verify that all frozen model/policy source hashes still match the preparation manifest.
4. Run each registered seed using `runner_seed = base_seed + 20000`, 400 trees, all preregistered `q` values, the actual and assumed FNR grids, 98% query availability, and 0% false-positive rate.
5. Use the fixed 5% assumed FNR for the primary operational comparisons; retain the full actual-by-assumed grid as secondary robustness analysis.
6. Compute Claim A prediction metrics from evaluator-only predictions and test labels.
7. Compute Claim B policy metrics and paired comparisons using the dataset seed as the replicate unit (`n=10`).
8. Calculate 10,000 paired bootstrap intervals over seed clusters and paired t intervals. Apply Holm adjustment within secondary test families.

## Outputs

The output root contains one private directory per seed, including the frozen runner's metrics, evaluator-only predictions, model artifact, report, and per-seed manifest. The root also contains:

- `predictive_metrics_by_seed.csv`
- `predictive_paired_inference.csv`
- `policy_metrics_by_seed.csv`
- `policy_paired_differences_by_seed.csv`
- `policy_paired_inference.csv`
- `confirmatory_evaluation_manifest.json`

The evaluator-only prediction CSVs contain commitment labels, hidden metadata, and simulation state. Keep the entire output directory private and do not commit those CSVs or fitted model artifacts. Only appropriately reviewed aggregate tables and reports may be considered for version control.

## Comparisons and interpretation

### Claim A

The primary comparison is the per-seed Brier difference:

`soft_mixture_raw - global_lr_raw`

Negative values favor the soft mixture. Log loss, ROC-AUC, average precision, ECE, and Platt-calibrated variants are secondary.

### Claim B

For each `q × actual FNR` condition, the primary assumed sensor FNR is fixed at 5%. The runner reports per-seed paired differences for:

- proposed policy versus the same estimator's no-reconciliation/abstention baseline;
- soft mixture policy versus global-LR policy.

Primary outcomes are realized cost, duplicate-action rate, and task-completion rate. False-success acceptance, abstention, acceptance, recovery, and expected model cost are secondary. Interpret duplicate rate together with completion, false-success acceptance, and abstention.

The inference unit is the dataset seed, not each of the 60,000 test rows treated as an independent replicate. Condition-specific intervals are reported; do not pool all actions and claim `n=60000` independent replications.

The bootstrap settings (`bootstrap_replicates` and `bootstrap_seed`) are top-level registry fields; the runner reads them from those exact locations. The per-experiment parameters such as `calibration_bins` remain under `confirmatory_parameters`.

## Resuming after an interruption

If the process is interrupted after one or more complete seeds, preserve the output directory and logs. Re-run the same command with `--resume` only if completed seed markers and hashes validate:

```bash
python -m research.commitment_verification.confirmatory.run_confirmatory_evaluation \
  --dataset-root research/commitment_verification/outputs/confirmatory_datasets_v1 \
  --output research/commitment_verification/outputs/confirmatory_evaluation_v1 \
  --resume
```

An incomplete seed directory causes a fail-closed error. Do not delete it blindly; inspect and preserve the failure record before deciding how to rerun that seed.

## Scope limitation

This is confirmatory evaluation under the preregistered synthetic generator only. It does not establish external validity for live reconciliation services or real GUI agents. Real Ruby validation remains a separate study phase.
