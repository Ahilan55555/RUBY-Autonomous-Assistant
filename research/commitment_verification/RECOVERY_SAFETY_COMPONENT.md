# Recovery Safety Component

## Purpose

`policy/recovery_safety.py` prevents the cost-sensitive decision selector from
choosing an automatic retry when replayability is not established.

## Replayability rules

- `IDEMPOTENT`: automatic retry is allowed.
- `IDEMPOTENCY_KEY_PROTECTED`: automatic retry is allowed only with a
  non-empty stable idempotency key. The exact same key must be reused.
- `NON_IDEMPOTENT_UNPROTECTED`: automatic retry is prohibited.
- `UNKNOWN`: automatic retry is prohibited (fail-closed behavior).

When automatic retry is prohibited, `RECOVER` is removed from
`RecoverySafetyResult.allowed_decisions`. A caller should pass that tuple to
`select_decision(..., allowed_decisions=...)`.

The fallback path is chosen in this order:

1. Read-only reconciliation, when available.
2. Compensation, marked as requiring separate authorization.
3. Human supervision.

This module only assesses and reports the permitted path. It does not execute
retries, reconciliation, or compensation.

## Important interpretation

In the current expected-cost model, `Decision.RECOVER` represents the
replay/retry operation whose duplicate-side-effect cost is modelled. It must
not be selected for unprotected non-idempotent operations. Non-retry recovery
paths are routed separately and are not yet assigned expected-cost values.

## Test

Run from the repository root:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  research/commitment_verification/tests/test_cost_model.py \
  research/commitment_verification/tests/test_decision_policy.py \
  research/commitment_verification/tests/test_recovery_safety.py
```
