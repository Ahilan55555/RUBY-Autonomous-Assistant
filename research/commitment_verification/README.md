# Post-action commitment verification: controlled environment and retry study

This package is an isolated research scaffold for **Calibrated Post-Action Verification with Abstention for Safer Recovery in Desktop GUI Agents**. It does not modify Ruby's production modules.

## 1. Information separation

- `application_state.sqlite3` stores the mock application's authoritative records.
- `ground_truth.sqlite3` stores privileged evaluation labels.
- `agent_observations.jsonl` contains only the evidence available to an agent.
- `evaluation_results.jsonl` is created after each policy decision and is for offline analysis only.
- Scenario names, commitment labels, record IDs, and evaluator queries must never be passed to an agent or estimator during a trial.

The logger applies an allowlist to agent-visible fields. The experiment runner separately checks application state and writes labels to the ground-truth ledger.

## 2. Initial controlled scenario matrix

| Scenario | Commits? | Execution | Confirmation | Purpose |
|---|---:|---|---|---|
| `normal_commit` | Yes | success | success | Normal operation |
| `pre_commit_failure` | No | failed | failure | Clear failure |
| `commit_confirmation_lost` | Yes | unknown | missing | Ambiguous success |
| `no_commit_confirmation_lost` | No | unknown | missing | Same evidence, different truth |
| `commit_confirmation_delayed` | Yes | pending | pending | Delayed evidence at decision time |
| `stale_success_observation_no_commit` | No | unknown | missing | Misleading stale observation |

Run the initial mechanism-validation experiment:

```bash
python -m research.commitment_verification.experiments.run_controlled --repetitions 10
```

Default output: `research/commitment_verification/outputs/baseline_run/`.

## 3. Retry-policy comparison (v1)

Run the paired retry experiment:

```bash
python -m research.commitment_verification.experiments.run_retry --repetitions 10
```

Four transparent baselines are compared on the same first-attempt scenario matrix:

1. `no_retry`: never retries.
2. `retry_on_ambiguous_confirmation`: retries once when execution is unknown/pending and confirmation is missing/pending. This deliberately status-only rule ignores observed record count.
3. `retry_on_explicit_failure`: retries once only on explicit failure evidence.
4. `retry_on_any_non_success`: retries once whenever the first observation is not a clear success.

A retry, when made, is configured to commit successfully. This is intentionally optimistic and deterministic: it isolates the trade-off between recovering an operation that did not commit and duplicating an operation that already committed. It does **not** model real retry success probabilities and should not be interpreted as a realistic performance estimate.

The same logical action ID is reused across attempts. Each committed attempt creates a record, so two committed attempts for one logical action produce one duplicate side effect.

Default output: `research/commitment_verification/outputs/retry_policy_run/`.

Each policy has its own subdirectory containing:

- `application_state.sqlite3` — mock application state.
- `ground_truth.sqlite3` — evaluation labels.
- `agent_observations.jsonl` — agent-visible evidence only.
- `evaluation_results.jsonl` — post-decision evaluator records; not agent input.
- `summary.json` — metrics for the policy.

The run root contains `policy_comparison.json` and `policy_comparison.csv`.

## 4. Metrics

- **Task completion rate:** fraction of logical actions with at least one committed record.
- **Duplicate action rate:** fraction of logical actions producing more than one record.
- **Total duplicate records:** excess committed records beyond one per logical action.
- **Retry rate:** fraction of logical actions that were retried.
- **Unnecessary retry:** a retry issued even though the first attempt had already committed (evaluator-only label).
- **Recovery rate after first-attempt non-commit:** fraction of initially non-committed actions that eventually produce a record.

All metrics must be interpreted together. High completion can coexist with unacceptable duplicate side effects.

## 5. Tests

The current environment has a third-party pytest plugin compatibility issue in some ROS-enabled environments. Run the package tests with plugin autoload disabled for this invocation:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q research/commitment_verification/tests
```

This does not uninstall or change any pytest plugins.

## 6. Current limitations and next work

- Delayed confirmation is still represented as a `pending` observation; no simulated clock or later delivery is implemented.
- Stale evidence is a controlled observation field, not a real UI screenshot or live application observation.
- The retry experiment permits at most one retry and assumes that retry commits; future experiments must vary retry outcomes and fault timing.
- The retry baselines are rules, not a learned commitment estimator.
- No probability calibration, abstention policy, or Ruby core integration has been implemented.
- The deterministic matrix validates mechanics and exposes trade-offs; it is not yet a statistically sufficient evaluation.

Next: add controlled retry outcome uncertainty and timing, then establish train/calibration/test partitions before fitting and evaluating a commitment estimator.
