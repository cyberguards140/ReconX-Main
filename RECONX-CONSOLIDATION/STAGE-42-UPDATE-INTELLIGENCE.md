# STAGE 42 — Consent-Gated Update Intelligence (Manual Guidance Only)

**Implementation:** [updates.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/updates.py) (`UpdateAndAdvisoryIntelligence`) & [security.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/security.py)

---

## 1. Non-Negotiable No-Auto-Update Guarantee

Stage 42 strictly forbids autonomous installation, package mutation, binary replacement, or `$PATH` editing:
- `MANDATORY_TOOL_HEALTH_GUARDS` includes locked guard `forbid_auto_update_or_install = True`.
- Calling `svc.attempt_auto_update(tool_id)` or `POST /api/v1/tool-health/auto-update` invokes `reject_auto_update_attempt(...)`, which raises `PermissionError` (mapped cleanly to HTTP `403 Forbidden` with explicit manual-guidance policy explanation).
- Verified directly in `test_stage42_security_paths_injection_timeout_redaction_and_no_auto_update` and API route tests.

---

## 2. Strict Two-Flag Consent Gate for External Release Lookups

By default (`quick_local_health`), **zero external release lookups occur** (`enable_update_intelligence = False`, `confirm_external_release_lookup = False`). Even if `enable_update_intelligence = True`, `UpdateAndAdvisoryIntelligence.evaluate_update(...)` refuses outbound queries unless **both** flags are `True`:

```python
allow_remote = config.enable_update_intelligence and config.confirm_external_release_lookup
```

Verified cleanly in `test_stage42_update_intelligence_consent_gate_and_lifecycle_separation`:
- With `confirm_external_release_lookup = False`: `http_fetcher` receives **`0`** calls (`UpdateAvailabilityState.LATEST_UNAVAILABLE`, `source_name = "offline_local_metadata"`).
- With `confirm_external_release_lookup = True`: `http_fetcher` queries official SSRF-validated GitHub/PyPI/Node.js feeds (`2.10.0` vs `v2.16.0` -> `UpdateAvailabilityState.UPDATE_AVAILABLE`) and attaches manual command guidance (`go install ...`) without touching binaries.

---

## 3. Clean Separation from Stage 41 Lifecycle & Vulnerability Claims

1. `update_state` (`up_to_date`, `update_available`, `major_update_available`) is tracked separately from Stage 41 `lifecycle_status` (`current`, `supported`, `end_of_life`).
2. Example observed on live host: `node` (`20.19.2`) reports `lifecycle_status = "end_of_life"` -> `overall_health = unsupported_version` even offline without triggering update checks!
3. Every `UpdateAdvisoryRecord` sets **`target_vuln_assessed = False`**: tool update status never implies a target vulnerability or exploitability finding.
