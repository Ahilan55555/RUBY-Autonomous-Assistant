# Cost-Sensitive Decision Policy with Abstention

## 1. Objective

Develop and evaluate a decision policy that uses post-action commitment probability estimates to decide whether a desktop GUI agent should accept an action as committed, initiate recovery, or abstain.

The objective is to reduce duplicate side effects and false-success decisions while maintaining acceptable task completion.

## 2. Decision variable

Let:

\[
p=P(C=1\mid X)
\]

where C indicates whether the action committed and X represents agent-visible post-action evidence.

The decision policy selects one of three outcomes:

- Accept: treat the action as committed.
- Recover: initiate an appropriate recovery procedure.
- Abstain: avoid further side effects and gather evidence or request supervision.

## 3. Recovery safety constraint

Recovery must respect action replayability.

- Idempotent actions may be retried.
- Actions protected by reliable idempotency keys may be safely replayed using the same operation identity.
- Non-idempotent actions without replay protection must not be automatically repeated.

For unprotected non-idempotent actions, recovery must use read-only reconciliation, safe compensation, or human supervision.

A low commitment probability alone is not authorization to repeat an action.

## 4. Expected Cost Model

Let:

- \(p=P(C=1\mid X)\): estimated probability that the original action committed.
- \(q\): probability that a recovery attempt succeeds, assumed equal whether or not the original action committed: \(P(R=1\mid C=0)=P(R=1\mid C=1)=q\).
- \(C_{FS}\): false-success cost.
- \(C_D\): duplicate side-effect cost.
- \(C_R\): recovery attempt cost.
- \(C_F\): unsuccessful recovery cost.
- \(C_H\): abstention cost.

For accepting:

\[
L_A=(1-p)C_{FS}
\]

For recovery of a replayable action:

\[
L_R=C_R+pqC_D+(1-p)(1-q)C_F
\]

For abstention:

\[
L_H=C_H
\]

The policy selects the permitted decision with the lowest expected cost.

This initial model assumes that recovery success probability is independent of whether the original action committed. A recovery attempt that succeeds after an already committed non-idempotent operation produces a duplicate side effect.

For actions that cannot safely be replayed, automatic retry is excluded from the permitted action set. Such cases require read-only reconciliation, safe compensation, or human supervision.

The expected-cost model is a controlled experimental abstraction. More detailed recovery outcomes and dependencies will be investigated through sensitivity analysis.

## 5. Initial Normalized Cost Profile

| Cost | Symbol | Initial value |
|---|---|---:|
| False-success decision | \(C_{FS}\) | 10 |
| Duplicate side effect | \(C_D\) | 20 |
| Recovery attempt | \(C_R\) | 1 |
| Unsuccessful recovery | \(C_F\) | 8 |
| Abstention / supervision | \(C_H\) | 6 |

These values are provisional normalized experimental utility weights, not empirically measured real-world costs.

Recovery success probability will be evaluated at:

\[
q\in\{0.25,0.50,0.75,1.00\}
\]

Sensitivity analyses will vary the relative costs to assess whether the conclusions depend excessively on the selected cost profile.

The primary policy comparison will use the same cost profile across all estimators and policies.

## 6. Experimental comparisons

Compare:

1. No-retry policy.
2. Retry on ambiguous confirmation.
3. Retry on explicit failure.
4. Retry on any non-success.
5. Probability-threshold recovery without abstention.
6. Proposed cost-sensitive three-way policy.
7. Oracle decision policy, used only as an evaluator-side upper bound.

Compare global logistic regression and soft mixture of experts as probability estimators.

## 7. Data protocol

Use separate data for:

- Estimator training.
- Probability calibration.
- Decision threshold selection.
- Final testing.

Previously inspected Dataset v2 test data is developmental and must not be treated as confirmatory evidence.

Generate fresh independent datasets for confirmatory experiments. Freeze models, calibrators, cost profiles, and decision thresholds before evaluating each test split.

## 8. Evaluation metrics

### Prediction quality
- ROC-AUC.
- PR-AUC.
- Brier score.
- Log loss.
- Expected calibration error.

### Decision quality
- Expected decision cost.
- False-success rate.
- Duplicate side-effect rate.
- Successful recovery rate.
- Unnecessary recovery rate.
- Abstention rate.
- Task completion rate.
- Coverage-risk relationship.

Use paired bootstrap confidence intervals for principal comparisons.

## 9. Research hypotheses

H1: The soft mixture estimator improves decision quality relative to the global estimator under heterogeneous evidence conditions.

H2: Introducing abstention reduces duplicate side effects compared with policies that automatically retry ambiguous actions.

H3: Cost-sensitive decisions achieve a better trade-off between task completion and recovery risk than fixed retry rules.

H4: Explicit recovery safety constraints prevent automatic replay of unprotected non-idempotent actions.

## 10. Research integrity

Cost values and thresholds must not be selected using final test outcomes.

All experiments must preserve the separation between agent-visible evidence and evaluator-only ground truth.

Oracle policies and hidden metadata may be used for analysis but must never be available to the deployed decision policy.
