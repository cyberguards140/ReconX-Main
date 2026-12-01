# STAGE 42 — Database Persistence & Alembic Migration (`p400_33`)

**Migration:** [p400_33_stage42_tool_health_compatibility_update_intel.py](file:///data/home/Downloads/ReconX/migrations/versions/p400_33_stage42_tool_health_compatibility_update_intel.py)  
**Repository:** [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/persistence.py) (`1,054` lines)

---

## 1. Alembic Revision Chain & Lifecycle Verification

- **Revision:** `p400_33`
- **Down Revision:** `p400_32` (Stage 41)
- **Live SQLite Database:** `/data/home/Downloads/ReconX/reconx.db` -> **`p400_33 (head)`**
- **Verified Lifecycle:** Copy-DB `upgrade head -> downgrade p400_32 -> upgrade head` (`exit 0`) and `tests/database/test_migrations.py` (`PASSED`).

---

## 2. The 15 SQLite `th_*` Tables & Cascade Integrity

| Table | Purpose | FK / Cascade Behavior |
|---|---|---|
| `th_sessions` | Health audit run metadata, profile, config JSON, metrics | Root parent (`ON DELETE CASCADE`) |
| `th_tool_records` | Unified per-tool summary row per session (`tool_id`, `overall_health`, `readiness`, `detected_version`) | Child of `th_sessions` |
| `th_executable_candidates` | Every candidate binary discovered across PATH/Go/venv/custom | Child of `th_sessions` |
| `th_version_observations` | Raw/normalized version tokens, parser scheme, `identity_verified` | Child of `th_sessions` |
| `th_health_dimensions` | 12 explicit dimensions per evaluated tool per session | Child of `th_sessions` |
| `th_health_checks` | Harmless diagnostic probe records, timings, exit codes | Child of `th_sessions` |
| `th_compatibility_policies` | Declarative version windows, deprecated/changed arg metadata per tool | Standalone keyed on `tool_id` |
| `th_adapter_compat_records` | Per-session adapter compatibility evaluations & flag warnings | Child of `th_sessions` |
| `th_capability_states` | 6-axis capability availability matrix (`tool_supports`..`currently_executable`) | Child of `th_sessions` |
| `th_dependency_records` | Python runtime, packages, CA certs, wordlist health rows | Child of `th_sessions` |
| `th_update_advisories` | Manual update state, Stage 41 lifecycle status, `target_vuln_assessed` | Child of `th_sessions` |
| `th_provider_health` | Stage 40/41 provider auth, quota, circuit breaker, connectivity | Child of `th_sessions` |
| `th_health_changes` | Longitudinal diff records between `baseline_session_id` and `current_session_id` | Longitudinal diff store |
| `th_diagnostic_evidence` | Secret-redacted, byte-bounded stdout/stderr excerpts + SHA-256 hash | Child of `th_sessions` |
| `th_config_settings` | Persistent per-tool path override, custom dirs & `user_enabled` toggle | Standalone keyed on `tool_id` |

Under SQLite `PRAGMA foreign_keys=ON`, `test_stage42_sqlite_fk_cascade_under_pragma_on` verified `delete_session(sid)` atomically deletes every child row (`== 0` across all 11 child tables).
