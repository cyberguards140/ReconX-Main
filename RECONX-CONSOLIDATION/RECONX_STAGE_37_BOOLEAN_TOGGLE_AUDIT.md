# ReconX Stage 37 — Boolean Toggle Audit

## 1. Tri-State Semantics Verification
Every one of the **`34` boolean parameters** in `AppCommConfig` initializes to `None` until `resolve_stage37_config()` resolves it into `(value: bool, source: ConfigValueSource)`:
- `INHERITED_DEFAULT`: Parameter omitted -> resolved from active profile (`STAGE37_PROFILES`) or parameter default.
- `EXPLICITLY_OFF`: Caller passed `False` (or `--no-<flag>` in CLI or unchecked toggle in Dashboard V2) -> honored across discovery, matching, graph, and output toggles.
- `EXPLICITLY_ON`: Caller passed `True` (or `--<flag>`) OR mandatory privacy guard forced ON with explicit warning.

## 2. Non-Overridable Mandatory Privacy Guards (`4`)
Attempting to pass `False` / `--no-*` for any of:
1. `redact_secrets`
2. `redact_dashboard_previews`
3. `redact_exports`
4. `safe_source_excerpts`

is intercepted in:
- `catalogue.resolve_stage37_config()` (forces `True`, logs `Mandatory privacy safeguard '<flag>' cannot be disabled; enforced ON.`), AND
- Dashboard V2 `toggleToolParam()` (`MANDATORY_GUARDS` re-adds `'on'` CSS class and shows toast warning).
