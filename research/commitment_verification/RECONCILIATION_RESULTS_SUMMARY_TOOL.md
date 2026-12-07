# Reconciliation Results Summary Tool

This utility reads the aggregate `reconciliation_metrics.csv` and writes:

- `reconciliation_summary.csv`: compact metrics and deltas against the matching no-reconciliation baseline.
- `reconciliation_summary.md`: readable result table with interpretation safeguards.

It does not read evaluator-only prediction rows, refit models, or alter original results.

## Run

```bash
python -m research.commitment_verification.analysis.summarize_reconciliation_results \
  --input research/commitment_verification/outputs/reconciliation_exploratory_v1_seed_20261208
```

By default, files are written to the `summary/` subdirectory of the input folder.

The source experiment is exploratory because it uses the previously inspected Dataset v2 test split. The summary preserves that status.
