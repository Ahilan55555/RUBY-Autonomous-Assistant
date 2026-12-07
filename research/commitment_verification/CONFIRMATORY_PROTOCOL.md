# Confirmatory Experimental Protocol v1.0

**Study:** Calibrated Post-Action Verification with Abstention for Safer Recovery in Desktop GUI Agents

**Status:** Protocol proposal; must be committed before confirmatory data are generated or evaluated.
**Scope:** Controlled synthetic evaluation only. Real desktop-agent validation is a separate subsequent study phase.

## 1. Confirmatory questions

### Claim A — commitment estimation

Does the soft mixture of experts estimate action commitment more accurately and with better probability quality than the global logistic-regression baseline on independently generated datasets?

### Claim B — safer recovery

When combined with a reliability-aware reconciliation policy and abstention, do commitment estimates reduce duplicate side effects and expected decision cost while maintaining task completion compared with the preregistered baselines?

The claims are evaluated separately. A positive result for Claim B does not imply that the soft mixture is superior to the global estimator; reconciliation may account for most of the system-level benefit.

## 2. Confirmatory datasets

Use the existing `evidence_dataset_v2_age_overlap` generator without changing its data-generating logic. Generate ten independent dataset replicates using the ten base seeds in `confirmatory/seed_registry.json` (20261220–20261229).

Each replicate contains 6,000 training, 6,000 calibration, and 6,000 test observations (18,000 total). Across ten replicates this yields 180,000 synthetic observations, including 60,000 test observations.

For base seed `s`, the existing generator uses split RNG seeds `s+101` (train), `s+202` (calibration), and `s+303` (test). The reconciliation-miscalibration runner uses one root runner seed `s+20,000`; the runner internally derives distinct deterministic random-number streams for reconciliation availability, false-negative events, false-positive events, and recovery outcomes. Development seeds 20261206–20261210 are explicitly excluded.

All replicates retain the v2 design assumptions: synthetic non-idempotent create-record actions; shared channel-independent observation-age range; hidden observation regimes; and hidden commitment-prior strata. This is a controlled simulator, not empirical evidence about real GUI agents or services.

## 3. Split discipline and leakage controls

- Fit estimators using only the training split.
- Fit gate temperature and probability calibrators using only the calibration split, following the existing estimator implementations.
- Use test features once for frozen-model predictions and policy evaluation.
- Test labels and metadata are evaluator-only. Do not use test metadata for fitting, calibration, routing, threshold selection, or policy decisions.
- The soft-mixture gate may use hidden channel labels as training targets as specified by its existing implementation; hidden channel values must not be model input features at inference.
- Keep evaluator-only prediction tables out of estimator inputs and public result summaries.
- Do not change the generator, estimators, cost profile, policy, or metric definitions after inspecting confirmatory test results. Any change requires a versioned protocol amendment and new unused seeds.

## 4. Estimators

Primary comparison:

1. `soft_mixture_raw` — raw soft-mixture probability.
2. `global_lr_raw` — raw global logistic-regression probability.

Secondary comparisons:

- `soft_mixture_platt`.
- `global_lr_platt`.

The raw estimators are primary because earlier exploratory results did not demonstrate a consistent benefit from Platt scaling. Calibrated variants are retained as secondary analyses, not selected after looking at confirmatory test outcomes.

## 5. Decision-policy settings

Use the frozen normalized cost profile:

| Cost | Value |
|---|---:|
| False-success decision | 10 |
| Duplicate side effect | 20 |
| Recovery attempt | 1 |
| Failed recovery | 8 |
| Abstention / supervision | 6 |

Evaluate recovery-success probabilities `q = {0.25, 0.50, 0.75, 1.00}`. Evaluate actual false-NOT_FOUND rates `{0%, 0.5%, 1%, 2%, 5%, 10%}` and the same assumed-rate grid. Query availability remains 98% and false-positive rate remains 0% to isolate false-negative-rate knowledge; these are explicit simulator assumptions, not measured service properties.

**Primary operational analysis:** use an assumed false-NOT_FOUND rate of 5% for every actual-rate condition. This is a fixed conservative operating assumption selected before confirmatory evaluation. The full actual-by-assumed matrix is a secondary robustness analysis. Matched (actual=assumed) cells are oracle-informed diagnostic references, not deployable knowledge.

The `q` value is treated as known and controlled in this experiment. The confirmatory study does not claim robustness to uncertainty in `q`.

The action under study is non-idempotent. No recovery decision may automatically replay it unless the existing reconciliation safety contract authorizes recovery. Read-only reconciliation is evaluated separately from side-effecting retry. Any protocol violation is reported as a safety failure, not averaged away.

## 6. Outcomes and priorities

### Claim A — primary outcome

- Brier score: paired difference `soft_mixture_raw - global_lr_raw` per dataset replicate; lower is better.

Secondary predictive outcomes:

- Log loss.
- ROC-AUC.
- PR-AUC / average precision.
- Expected calibration error (ECE), with the same fixed bin count across all replicates.
- Prespecified subgroup results by hidden channel and commitment-prior stratum, reported as evaluator-only analyses.

### Claim B — primary outcomes

For the primary fixed 5% assumed-FNR operating condition:

- Realized normalized decision cost per action (lower is better).
- Duplicate side-effect rate (lower is better).
- Task completion rate (higher is better).

Secondary decision outcomes:

- False-success accept rate.
- Abstention rate.
- Recovery rate.
- Recovery after a false NOT_FOUND.
- Duplicate actions attributable to false NOT_FOUND.

Report all outcomes together. A lower duplicate rate is not sufficient evidence of improved safety if it is achieved by excessive abstention or false-success acceptance.

## 7. Comparators

- No-reconciliation / abstention baseline.
- Global LR with the proposed decision/reconciliation policy.
- Soft mixture with the same policy.
- Platt-calibrated variants as secondary estimator comparisons.
- The matched/oracle sensor-reliability diagonal as an evaluator-only reference.

Existing deterministic retry baselines may be reported as contextual references, but they must use the same dataset replicate and paired simulation randomness. Do not compare outcomes from unrelated seeds as though they were paired.

## 8. Statistical analysis

For every dataset seed, calculate all primary and secondary metrics for every preregistered policy condition. Use common random numbers / paired scenario schedules within each seed wherever the runner supports them, so policy comparisons share the same test actions and simulated stochastic draws.

Primary estimator comparison: calculate the per-seed paired Brier-score difference, then report its mean, standard deviation, and two-sided 95% confidence interval across the ten dataset replicates.

Primary policy comparisons: calculate paired per-seed differences in realized cost, duplicate rate, and completion rate for the preregistered comparator pairs. Report mean paired differences and two-sided 95% confidence intervals across seeds. Use a paired bootstrap over dataset-seed clusters (10,000 resamples, registry bootstrap seed) as the principal interval; include the paired t interval as a sensitivity check. The dataset seed, not each row treated independently, is the replicate unit for between-dataset generalization.

Report all ten per-seed values. Do not rely on a pooled 60,000-row estimate alone. For rare duplicate events, report raw event counts and denominators in addition to rates and intervals. Apply Holm correction within each family of secondary hypothesis tests; label exploratory subgroup analyses clearly.

No confirmatory threshold selection, model selection, or cost tuning is performed on test data.

## 9. Reproducibility and stopping rules

- Use exactly the ten registered base seeds; do not discard a seed because its results are inconvenient.
- The dataset preparation utility refuses a dirty Git working tree and records the committed revision, source hashes, registry hash, protocol hash, per-split seeds, and dataset-file hashes.
- Run the dataset audit before fitting models.
- Preserve complete raw outputs and manifests. Keep evaluator-only predictions private and do not commit them.
- If a run fails for a technical reason, preserve the failed log, document the reason, and rerun only after fixing the issue. If a code or methodology change affects outcomes, issue a protocol amendment and use a new seed registry; do not silently replace a failed replicate.
- Stop and investigate if feature/label/metadata alignment, seed uniqueness, file hashes, or safety invariants fail. Do not proceed to modeling until audits pass.

## 10. Limitations and interpretation

The datasets are synthetic and encode explicit simulator assumptions. Ten random seeds quantify variability under this generator; they do not establish external validity. Query availability, false-positive rate, and recovery success probability are controlled/known in this study. Real-service reliability estimation and real Ruby desktop-agent validation remain future work.

## 11. Frozen seed registry

The exact seed list and parameter grid are in `confirmatory/seed_registry.json`. They are part of this protocol and must not be edited after confirmatory data generation begins.
