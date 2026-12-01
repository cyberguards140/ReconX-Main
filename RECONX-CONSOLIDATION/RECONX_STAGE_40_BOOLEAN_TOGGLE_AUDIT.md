# ReconX Stage 40 — Boolean Toggle Audit

**Source:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/catalogue.py) (`resolve_stage40_config`) & `test_stage40_complete_75_parameter_parity_and_mandatory_guards`

---

## 1. Tri-State Resolution Semantics (`ConfigValueSource`)
Every single one of the **53** Stage 40 booleans distinguishes cleanly between:
- **`INHERITED_DEFAULT`** (CLI `None` / omitted): inherits from chosen execution profile (`STAGE40_PROFILES`) or parameter default.
- **`EXPLICITLY_ON`** (`True`): overrides profile default to ON.
- **`EXPLICITLY_OFF`** (`False`): overrides profile default to OFF (for all 47 configurable toggles).

## 2. Mandatory Guard Enforcement (`6` Immutable Security Booleans)
Attempting to disable any of these 6 guards forces `value=True`, sets `EXPLICITLY_ON`, and records a clear warning:
1. `block_credential_leakage`
2. `redact_exports`
3. `redact_logs_and_errors`
4. `validate_provider_endpoints_ssrf`
5. `no_cost_retries_only`
6. `respect_provider_retention_limits`

## 3. Public Submission Dual-Gate Verification
Setting `enable_public_submissions=True` WITHOUT BOTH `public_submission_confirmed=True` and `enable_external_disclosure=True` disables `enable_public_submissions=False` cleanly (`test_stage40_privacy_scope_and_public_submission_gating`, `PASSED`).
