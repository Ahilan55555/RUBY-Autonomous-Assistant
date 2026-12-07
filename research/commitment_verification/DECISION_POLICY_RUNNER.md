# Unified Decision-Policy Experiment Runner

## Purpose

`experiments/run_decision_policy.py` connects the existing Dataset v2 files,
global logistic-regression estimator, soft mixture-of-experts estimator,
Platt calibration, cost model, decision selector, recovery-safety gate, and
observation-only retry baselines.

This first runner is explicitly exploratory because the Dataset v2 test split
has already been examined during model development. It is not confirmatory
validation and does not establish real-world GUI-agent performance.

## Action semantics and safety

The current v2 dataset describes `non_idempotent_create_record` without an
idempotency key. For that action type, the proposed safety-gated policy blocks
automatic retries. It can accept or abstain; when it abstains, the safety
module recommends read-only reconciliation. This runner does not execute that
reconciliation or assign it completion credit.

The following are included only as deliberately unsafe comparison baselines:

- Existing fixed retry rules (ambiguity, explicit failure, any non-success).
- Expected-cost ACCEPT/RECOVER selection with no abstention and no
  recovery-safety gate.

They must not be interpreted as deployment recommendations for the
non-idempotent create-record action.

## Estimator and leakage protocol

- Global logistic regression and soft mixture models are fitted on `train`.
- Gate temperature and separate Platt maps are fitted on `calibration`.
- Prediction functions receive only the six declared observation features.
- `channel_regime` is used as the supervised gate target during fit and
  calibration, but is not an input feature at inference.
- Test labels and hidden metadata are loaded only for evaluator-side metrics
  and simulator outcomes after predictions have been generated.
- Oracle mixture predictions are not used by this runner.

## Outcome simulation

For each test action, the original commit outcome comes from the evaluator-only
`committed` label. A seeded uniform random number is generated per action and
reused for every policy and every recovery-success setting (`q`) to support
paired comparisons. A policy that selects RECOVER receives one retry. The
retry succeeds exactly when the action's uniform draw is below `q`.

Because this action is non-idempotent and unprotected, a successful retry after
an original commit creates one duplicate record. A successful retry after an
original non-commit completes the action. At most one retry is simulated.

## Metrics

The output includes task completion, duplicate side effects, retry and
abstention rates, unnecessary retries, recovery success after initial
non-commit, false-success accepts, unresolved actions, model-expected decision
cost, and realized simulated cost.

`test_predictions_evaluator_only.csv` contains hidden labels/metadata and is
for evaluator use only. Do not provide it to an estimator or policy and do not
commit it as a public source artifact.

## Install and run

Extract the ZIP archive into the repository root. Then run the tests and
experiment using the commands in `INSTALL.txt`.
