# ReconX Stage 38 — Boolean Toggle Audit

## 1. Tri-State Semantics (`ConfigValueSource`)
Every boolean parameter resolves unambiguously across three explicit states:
1. `explicitly_on` — caller passed `True` (or `--flag`)
2. `explicitly_off` — caller passed `False` (or `--no-flag`)
3. `inherited_default` — omitted by caller; inherited from active preset profile or `passive_standard` baseline.

## 2. Verification Matrix Across All 41 Booleans
- **37 Configurable Feature / Category / Output Booleans:** Verified in `test_stage38_parameter_schema_profiles_tristate_and_guards` across all `37` non-guard booleans (`f_on[bp] -> True / EXPLICITLY_ON`, `f_off[bp] -> False / EXPLICITLY_OFF`), plus CLI tri-state `--flag/--no-flag` flags in `src/reconx/cli/tech_intel.py`.
- **Master Toggle Execution Proof:** `enable_tech_fingerprinting=False` tested in `test_stage38_master_disable_switch_and_taxonomy_coverage` -> session finishes with `status="disabled"` and `0` detections.
- **4 Mandatory Privacy Guards (`redact_sensitive_headers`, `redact_cookie_values`, `redact_secrets`, `redact_exports`):**
  - Passing `False` via Python override, REST `explicit_options`, or CLI `--no-redact-secrets` keeps the flag coerced to `True`, emits warning messages on `session.warnings`, and triggers `MANDATORY_GUARDS` toast/clamp behavior in Dashboard V2 `toggleToolParam()`.
