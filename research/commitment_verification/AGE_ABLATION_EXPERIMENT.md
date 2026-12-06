# Evidence age ablation experiment v1

## Purpose

Test whether observation age contributes useful predictive information, whether
its interaction with categorical evidence helps, and whether the effect depends
on row-aligned freshness information.

## Models

1. `global_lr_all`: existing global logistic regression using all six features.
2. `global_lr_no_age`: logistic regression using the four categorical evidence
   features only.
3. `global_lr_age_interactions`: logistic regression using one-hot categorical
   evidence, standardized log ages, and categorical-evidence-by-age interaction
   terms.
4. `global_lr_age_interactions_shuffled_age`: same interaction model, but the
   observation-age/time-since-action pairs are independently permuted across
   rows in train and test. This preserves the age-pair marginal distribution
   but removes alignment with each action's evidence and label.
5. `global_random_forest`: random forest using all six observable features.

## Leakage and interpretation

Hidden channel/prior metadata is only used by the evaluator to report subgroup
metrics. It is never passed to model fitting or prediction. The predictions
CSV is evaluator-only because it includes labels and hidden subgroup metadata.

The existing v1 test set has already been repeatedly inspected and used to guide
model design. These results are exploratory development diagnostics, not a
confirmatory final test. Use a newly generated independent dataset seed for the
final locked evaluation after selecting the methodology.

This experiment does not establish real-world generalization. The generator's
age distributions are synthetic design assumptions. A follow-on robustness
experiment should vary/overlap age distributions across channels.
