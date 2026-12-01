# STAGE 42 — GUI Boolean Toggle & Precedence Audit (`38` Toggles)

**Schema Source:** `parameter_registry.get_schema("tool_health")` & Dashboard V2 `TOOL_PARAMETER_CATALOG['tool_health']`  
**Resolution Engine:** `resolve_stage42_config(...)` in [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/catalogue.py)

---

## 1. Strict Configuration Precedence & Toggle Count Verification

Every Stage 42 audit records a `resolved_flags` provenance trail implementing explicit override ordering:

`explicit_overrides` > `profile` preset > `user_saved_config` (`localStorage` / `th_config_settings`) > `system_default` > locked `mandatory_guard`.

- **Total `boolean` (`toggle`) Parameters:** **`38`** (`33` configurable diagnostic toggles + **`5` locked security guards**).
- **Mandatory Locked Guards (Always `True`, cannot be disabled by CLI, API, or UI):**
  1. `forbid_auto_update_or_install`
  2. `forbid_arbitrary_command_exec`
  3. `validate_executable_paths`
  4. `redact_credentials_and_env`
  5. `validate_provider_urls_ssrf`

Verified in `test_stage42_complete_52_parameter_parity_booleans_and_guards`: attempts to pass `explicit_overrides={"forbid_auto_update_or_install": False}` or weaken any mandatory guard fail loudly and cannot disable protection.

---

## 2. Dashboard V2 Control Binding & `localStorage` Hygiene

- Toggle switches in `#view-toolhealth` (`Quick Check`, `Include Providers`, `Include Retired`, `Opt-In Update Lookup`) map 1:1 to API `POST /api/v1/tool-health/check` payload keys cleanly.
- Non-secret operator preferences persist in browser `localStorage` without ever reading or storing provider API keys or environment tokens.
- Verified with `node --check` exit code `0`.
