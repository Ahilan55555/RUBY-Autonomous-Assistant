# Read-Only Reconciliation Experiment

## Purpose

Evaluate whether a desktop agent can use a read-only lookup to resolve uncertain
post-action commitment without blindly replaying an unprotected non-idempotent
create-record action.

This is a synthetic exploratory simulator. It does not query a real application,
database, browser, or GUI and does not execute retries.

## Reconciliation statuses

- `FOUND`: the unique operation identity was found.
- `NOT_FOUND`: no matching operation identity was found.
- `INDETERMINATE`: the query was unavailable or inconclusive.

## Retry authorization contract

A `NOT_FOUND` response permits a single simulated retry only when all of these
conditions hold:

1. The reconciliation query is read-only.
2. An operation identity is available.
3. The operation identity is unique.
4. The lookup scope matches the action.
5. The source is authoritative.
6. The required consistency window has elapsed.
7. The original operation is known to be settled; it is not still in flight.

`FOUND` and `INDETERMINATE` never authorize retry. A missing identity,
non-authoritative replica, or query made before the consistency window has
elapsed fails closed to ACCEPT/ABSTAIN.

## Sensor model

The sensor profile specifies availability, false-negative rate, and
false-positive rate. The simulator draws reconciliation statuses from the
hidden first-attempt outcome, but policy functions receive only the model's
prior commitment probability, the visible reconciliation status, and the
protocol contract.

The `authoritative_fault_injection_1pct` profile deliberately injects
false-negative and false-positive outcomes despite declaring an authoritative
contract. This is a robustness stress test of a violated contract, not a
legitimate authoritative service guarantee.

## Decision logic

The reconciliation result updates the estimator probability with Bayes' rule
using the declared sensor likelihoods. If an observation has zero likelihood
under the model, the policy flags an evidence conflict and abstains.

A RECOVER decision is included in the permitted action set only for NOT_FOUND
when the complete retry authorization contract is satisfied. This is a
conditional one-time authorization based on read-only reconciliation, not a
change to the underlying action's replayability.

## Profiles

- `authoritative_exact`: 98% availability, no query classification errors.
- `authoritative_fault_injection_1pct`: 98% availability, 1% false negatives and
  1% false positives despite the asserted contract.
- `eventually_consistent_replica`: 98% availability, 8% false negatives and 2%
  false positives; not authoritative and before the consistency window.
- `missing_unique_operation_identity`: 95% availability, 8% false negatives
  and 3% false positives; no unique operation identity.

These are synthetic assumptions, not measurements of an actual system.

## Evaluation

Compare the prior safety-gated policy without a reconciliation query against
the reconciliation-conditioned policy for global logistic regression and soft
mixture probabilities, raw and Platt-calibrated. Evaluate multiple retry
success probabilities using common random numbers.

Report completion, duplicate side effects, unnecessary retries, abstention,
false-success accepts, unresolved actions, expected decision cost, and query
status/authorization rates.

## Data integrity

The existing Dataset v2 test split has already been inspected during model
development; all results from this runner are exploratory, not confirmatory.
Ground-truth commitment and hidden metadata are used only to generate synthetic
query outcomes and score decisions. They are never passed to the policy
function. The evaluator-only output must not be fed into a model or committed
as a public source artifact.
