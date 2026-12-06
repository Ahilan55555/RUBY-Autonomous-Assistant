# Soft regime mixture-of-experts experiment v1

## Research question
Can observable post-action evidence support a probabilistic estimate of the latent observation regime, and does soft marginalization over regime-specific commitment experts improve commitment estimates compared with a single global estimator?

## Method
- Gate: random forest predicts one of four hidden simulator regimes from only `execution_status`, `confirmation_status`, and `postcondition_state`.
- Experts: one logistic-regression commitment model per regime, trained on training rows selected using training metadata. Each expert receives the declared six observable features.
- Soft routing: `sum_z P(C=1|X,Z=z) * P(Z=z|X)`.
- Hard routing: selects only the most likely regime; diagnostic comparator.
- Oracle routing: uses the true regime only for evaluator-side upper-bound analysis. It is not deployable.
- Calibration: fit gate temperature and a separate Platt map for each commitment strategy using the calibration split only.
- Final reporting: evaluate once on the supplied test split and stratify by true regime and prior. The existing v2 test set has already been used for exploratory development; this is not confirmatory evidence.

## Leakage rules
The true regime is not a predictor. It is used only as the gate's training target, to partition training data into experts, and for evaluator-only stratification/oracle comparison. The commitment labels are never included in model features. Test metadata is never passed to the online gate or experts; true test regime is used only to calculate the oracle comparator and subgroup metrics.

## Outputs
- `mixture_report.json`: configuration, hashes, gate diagnostics, aggregate and subgroup metrics, limitations.
- `metrics.csv`: overall, per-regime, and per-prior metrics for raw and Platt-calibrated strategies.
- `test_predictions_evaluator_only.csv`: predictions joined to hidden labels/metadata; evaluator-only, never an online input.
- `mixture_models.joblib`: fitted global model, gate, experts, and calibrators.
- `run_manifest.json`: software versions, inputs and hashes.

## Interpretation
The soft mixture is the candidate deployment-style strategy. Hard routing is a comparator. Oracle routing is an evaluator upper bound only. Better performance on this synthetic distribution does not establish real-world generalization. Inspect per-regime sample counts and metrics; in particular, the stale regime is relatively small.
