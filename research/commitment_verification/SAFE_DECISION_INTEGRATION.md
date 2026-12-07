# Safe Decision Integration

This component connects the cost-sensitive decision selector to the recovery-
safety gate. It is a research policy component only; it does not execute any
retry, reconciliation, or compensation operation.

## Integration rule

`select_safe_decision(...)` first calls `assess_recovery_safety(...)`, then
passes that result's `allowed_decisions` to `select_decision(...)`.

Automatic replay is available only for:

- Actions declared idempotent.
- Actions protected by an idempotency key, when the exact non-empty key is
  supplied for reuse.

Unknown replayability and unprotected non-idempotent actions fail closed. In
those cases `RECOVER` is excluded. If the selector abstains,
`blocked_recovery_path` reports the safe alternative: read-only reconciliation,
compensation requiring separate authorization, or human supervision.

## Important interpretation

In this prototype, `Decision.RECOVER` means **automatic replay**. Non-retry
reconciliation/compensation/supervision are represented as separately reported
fallback paths, not as automatic operations. The function never performs them.

## Install and test

Extract the ZIP at the repository root, preserving the paths. Then run:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  research/commitment_verification/tests/test_cost_model.py \
  research/commitment_verification/tests/test_decision_policy.py \
  research/commitment_verification/tests/test_recovery_safety.py \
  research/commitment_verification/tests/test_safe_decision.py
```
