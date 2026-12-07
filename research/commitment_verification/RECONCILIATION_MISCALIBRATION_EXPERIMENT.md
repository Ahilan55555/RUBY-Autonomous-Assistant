# Reconciliation Reliability Miscalibration Experiment

## Objective

Measure how read-only reconciliation decisions change when the policy's assumed false-NOT_FOUND rate differs from the simulator's actual false-NOT_FOUND rate.

The simulator has two deliberately separate values:

- **Actual FNR (evaluator-only):** controls whether an actually committed operation is reported as `NOT_FOUND`.
- **Assumed FNR (policy input):** controls the Bayesian likelihood update applied after observing `FOUND`, `NOT_FOUND`, or `INDETERMINATE`.

The actual FNR must never be passed to the decision policy.

## Default design

- Existing synthetic Dataset v2 age-overlap test split: 6,000 actions.
- Actual FNR grid: 0%, 0.1%, 0.5%, 1%, 2%, 5%, 10%.
- Assumed FNR grid: 0%, 0.1%, 0.5%, 1%, 2%, 5%, 10%.
- Recovery success probabilities: 0.25, 0.50, 0.75, 1.00.
- Estimators: global logistic regression and soft mixture of experts; raw and Platt variants.
- Query availability fixed at 98%; false-positive rate fixed at 0%.
- Common random numbers are shared across the rate matrix, q values, and estimator variants.

Expected metric rows:

\[
4\;q\text{-values}\times4\;prediction\text{-variants}\times(7\times7\;rate\text{-pairs}+1\;baseline)=800.
\]

## Interpretation

- **Underestimated:** assumed FNR < actual FNR. The Bayesian update is more confident in a negative lookup than the real sensor warrants.
- **Matched:** assumed FNR = actual FNR. This diagonal is an oracle-informed reference, not a realistic guarantee that a deployed agent knows its sensor error rate.
- **Overestimated:** assumed FNR > actual FNR. The policy is more conservative about treating `NOT_FOUND` as evidence of non-commitment.

A false `NOT_FOUND` is not itself a duplicate. A duplicate occurs only if the policy selects `RECOVER` and the simulated recovery succeeds after the original operation actually committed. Conversely, overestimating FNR can suppress duplicates while increasing false-success accepts; these outcomes must be considered together.

## Outputs

- `reconciliation_miscalibration_metrics.csv`: all aggregate rows, including baseline rows.
- `reconciliation_miscalibration_evaluator_only.csv`: labels, hidden metadata, random draws, and actual query outcomes. Evaluator-only; never use as model input or commit as public result.
- `reconciliation_miscalibration_models.joblib`: fitted estimators and calibrators.
- `reconciliation_miscalibration_report.json`: experiment results and limitations.
- `run_manifest.json`: seeds, versions, dataset hashes, and data-role separation.

Run the summarizer after the experiment. It writes two CSVs and a Markdown report under `summary/`.

## Research limitations

1. This run reuses the previously inspected Dataset v2 test split. It is exploratory development evidence, not confirmatory evidence.
2. Reconciliation behavior is synthetic and not measured from real services.
3. Only FNR knowledge is miscalibrated. Query availability and false-positive rate are assumed known and fixed to isolate one source of uncertainty.
4. The protocol is still declared authoritative while actual FNR is fault-injected. Non-zero actual FNRs represent hidden contract/reliability failures.
5. Only one unprotected non-idempotent create-record action type and at most one simulated recovery are represented.
6. No confidence intervals are calculated. Confirmatory evaluation requires fresh independent datasets, frozen policy parameters, and paired bootstrap uncertainty estimates.

## Run

```bash
python -m research.commitment_verification.experiments.run_reconciliation_miscalibration \
  --dataset research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207 \
  --output research/commitment_verification/outputs/reconciliation_miscalibration_exploratory_v1_seed_20261210 \
  --seed 20261210 \
  --trees 400 \
  --q-values 0.25,0.50,0.75,1.00 \
  --actual-fnr-rates 0,0.001,0.005,0.01,0.02,0.05,0.10 \
  --assumed-fnr-rates 0,0.001,0.005,0.01,0.02,0.05,0.10
```

Then summarize:

```bash
python -m research.commitment_verification.analysis.summarize_reconciliation_miscalibration \
  --input research/commitment_verification/outputs/reconciliation_miscalibration_exploratory_v1_seed_20261210
```
