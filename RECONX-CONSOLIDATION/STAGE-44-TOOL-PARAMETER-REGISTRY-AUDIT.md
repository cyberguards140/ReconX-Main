# STAGE 44 — Tool Parameter Registry Audit

Verified in [src/reconx/core/correlation/catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/catalogue.py) and [src/reconx/core/parameters/registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/registry.py):
- Subsystem ID: **`correlation`** (registered in `_subsystem_schemas` without perturbing the `23` binary tool schemas invariant in `parameter_registry.list_schemas()`).
- Total parameters: **`67`** (`46` boolean toggles + `21` string/enum/integer/decimal parameters across `7` groups: `general`, `discovery`, `filter`, `probe`, `timing`, `output`, `advanced`).
- Preserves three-state provenance (`default`/`system_default`, `profile`, `persisted_config`, `explicit_override`) so omitted, explicit `False`, and explicit `True` remain distinct.
- Enforces `5` locked mandatory safety guards (`require_evidence_for_relationship`, `forbid_auto_ownership_inference`, `forbid_destructive_obs_modification`, `enforce_workspace_and_scope_limits`, `redact_secrets_in_explanations`): explicit override `False` raises `ValueError` in backend resolution and is locked in Dashboard V2.
- 100% parameter parity verified automatically between Python schema and Dashboard V2 `TOOL_PARAMETER_CATALOG['correlation']` in `test_parameter_registry_dashboard_parity_and_cli`.
