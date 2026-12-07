# Reconciliation Reliability Sensitivity Experiment

## Objective

Measure how the false-NOT_FOUND error rate of a read-only reconciliation source affects recovery decisions, task completion, duplicate side effects, and realized cost.

The experiment varies the configured false-negative rate over:

`0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.10`

For each rate it evaluates recovery-success probabilities:

`0.25, 0.50, 0.75, 1.00`

It compares global logistic regression and soft mixture estimates, each as raw and Platt-calibrated probabilities. This yields 7 × 4 × 4 = 112 sensitivity rows, plus 16 matching no-reconciliation baseline rows, for 128 rows total.

## Controlled assumptions

- Query availability is fixed at 0.98 by default.
- False-positive lookup rate is fixed at 0.0 by default to isolate false-NOT_FOUND risk.
- The false-negative rate is conditional on an available query: a committed operation is returned as NOT_FOUND at that configured rate.
- The protocol is configured as authoritative with a complete consistency window and a unique operation identifier. Non-zero false-negative rates are deliberately injected to represent a violated authority contract / hidden reliability fault.
- The Bayesian reconciliation update is supplied the configured sensor rates. This is an **informed-sensor** sensitivity analysis, not a test of unknown or misspecified sensor reliability.
- Query, false-negative, false-positive, and recovery random draws are shared across the grid (common random numbers) to support paired comparisons.
- Only one unprotected non-idempotent create-record action type is represented.
- No live queries, GUI actions, or retries are executed. All actions and recovery outcomes are simulated.

## Install

Extract the ZIP from `~/Downloads` into the repository root:

```bash
cd ~/ruby
unzip -o ~/Downloads/reconciliation_sensitivity_experiment.zip -d ~/ruby
```

The package adds:

```text
research/commitment_verification/
├── analysis/
│   └── summarize_reconciliation_sensitivity.py
├── experiments/
│   └── run_reconciliation_sensitivity.py
├── tests/
│   ├── test_reconciliation_sensitivity.py
│   └── test_reconciliation_sensitivity_summary.py
└── RECONCILIATION_RELIABILITY_SENSITIVITY.md
```

It does not overwrite the existing reconciliation or decision-policy modules.

## Tests

Focused tests:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  research/commitment_verification/tests/test_reconciliation_sensitivity.py \
  research/commitment_verification/tests/test_reconciliation_sensitivity_summary.py
```

## Run the full sensitivity grid

Use the previously inspected Dataset v2 test split only for exploratory development:

```bash
python -m research.commitment_verification.experiments.run_reconciliation_sensitivity \
  --dataset research/commitment_verification/outputs/evidence_dataset_v2_age_overlap_seed_20261207 \
  --output research/commitment_verification/outputs/reconciliation_sensitivity_exploratory_v1_seed_20261209 \
  --seed 20261209 \
  --trees 400 \
  --q-values 0.25,0.50,0.75,1.00 \
  --false-negative-rates 0,0.001,0.005,0.01,0.02,0.05,0.10 \
  --query-availability 0.98 \
  --false-positive-rate 0.0
```

Expected runner summary: 6,000 test actions and 128 aggregate metric rows.

## Generate the baseline-relative summary

```bash
python -m research.commitment_verification.analysis.summarize_reconciliation_sensitivity \
  --input research/commitment_verification/outputs/reconciliation_sensitivity_exploratory_v1_seed_20261209
```

Generated summary files:

```text
outputs/reconciliation_sensitivity_exploratory_v1_seed_20261209/summary/
├── reconciliation_sensitivity_summary.csv
└── reconciliation_sensitivity_summary.md
```

The Markdown report displays raw estimator results for compact comparison; the CSV retains raw and Platt-calibrated variants, including matching no-reconciliation baselines.

## Important output handling

The runner also writes:

- `reconciliation_sensitivity_metrics.csv`
- `reconciliation_sensitivity_report.json`
- `run_manifest.json`
- `reconciliation_sensitivity_models.joblib`
- `reconciliation_sensitivity_evaluator_only.csv`

The evaluator-only CSV contains ground-truth labels, hidden metadata, and simulated query/retry draws. **Never feed it to an estimator or commit it as a public model input.** Keep outputs exploratory and do not treat the reused Dataset v2 test split as confirmatory evidence.

## Metrics and interpretation

The experiment reports:

- Query availability, FOUND, NOT_FOUND, and INDETERMINATE rates.
- Configured and observed false-NOT_FOUND rates.
- The fraction of false NOT_FOUND observations that the policy converts into a recovery decision.
- Duplicate actions caused by recovery decisions succeeding after an already committed original action.
- Task completion, recovery, abstention, and realized cost.
- Baseline-relative changes in completion, duplicate rate, and cost.

A false NOT_FOUND is not automatically a duplicate. It becomes a duplicate only if the policy selects recovery and the simulated recovery succeeds after the original action already committed.

## Limitations and next validation

The error rates and query availability are simulation assumptions, not measurements from an external service. Results are descriptive and have no confidence intervals. Confirmatory validation requires fresh independent datasets, frozen estimator/calibrator/policy choices, paired bootstrap confidence intervals, and (separately) tests where the policy's assumed sensor error rate is lower than the actual fault rate or unknown.
