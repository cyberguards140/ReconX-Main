# STAGE 43 — GUI Boolean Toggle & Precedence Audit (`38` Toggles)

- Every one of the **`38`** boolean parameters in `TOOL_PARAMETER_CATALOG['deduplication']` renders a live toggle control inside `#view-dedup` (`Config & Toggles`).
- Precedence order verified: `explicit_overrides > profile > saved_config > system_default > mandatory_guard`.
- **5 Locked Guards (`MANDATORY_GUARDS` in JS & `MANDATORY_DEDUP_GUARDS` in Python):** `require_manual_merge_confirmation`, `forbid_destructive_obs_deletion`, `preserve_source_provenance`, `enforce_workspace_isolation`, `redact_secrets_in_keys` — cannot be toggled off client-side or server-side (`ValueError` on `False` override).
- Verified OFF vs ON execution effect in `test_stage43_parameter_registry_52_booleans_precedence_and_execution` (`auto_associate_exact=False` routes exact hit cleanly into `provisional` instead of merging).
