# Confirmatory Protocol Installation and Preparation

Extract the package from the repository root:

```bash
cd ~/ruby
unzip -o ~/Downloads/confirmatory_protocol_package.zip -d ~/ruby
```

Run focused tests:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q research/commitment_verification/tests/test_confirmatory_protocol.py
```

Run the complete suite:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q research/commitment_verification/tests
```

After all current research source code, tests, this protocol, and the seed registry are committed and the Git working tree is clean, preview the plan:

```bash
python -m research.commitment_verification.confirmatory.prepare_confirmatory_datasets \
  --output-root research/commitment_verification/outputs/confirmatory_datasets_v1 \
  --dry-run
```

Generate all ten datasets:

```bash
python -m research.commitment_verification.confirmatory.prepare_confirmatory_datasets \
  --output-root research/commitment_verification/outputs/confirmatory_datasets_v1
```

Audit them:

```bash
python -m research.commitment_verification.confirmatory.audit_confirmatory_datasets \
  --input-root research/commitment_verification/outputs/confirmatory_datasets_v1
```

The preparation utility refuses a dirty Git tree and will not overwrite an existing non-empty output directory. Do not fit models until the audit reports `status: passed`.

The package prepares and audits datasets only; the confirmatory experiment orchestration and statistical analysis are the next implementation stage.
