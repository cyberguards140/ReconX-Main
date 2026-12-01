# ReconX Stage 40 — Database & Alembic Migration Report (`p400_31`)

**Migration File:** [p400_31_stage40_external_intelligence_integration.py](file:///data/home/Downloads/ReconX/migrations/versions/p400_31_stage40_external_intelligence_integration.py)  
**Repository Layer:** [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/persistence.py)  
**Revision Chain:** `p400_30` (Stage 39) -> **`p400_31 (head)`**

---

## 1. Schema Inventory (14 `ext_*` Tables)
| Table | Purpose | Foreign Keys & Cascades |
|---|---|---|
| `ext_intel_sessions` | External enrichment sessions, profile, status, config & warnings | Root session entity |
| `ext_provider_registry` | Provider metadata, health status, non-secret overrides | Root provider entity |
| `ext_provider_credential_refs` | Masked previews, salt, nonce & AES-GCM ciphertext (**0 plaintext columns**) | `provider_id -> ext_provider_registry (ON DELETE CASCADE)` |
| `ext_provider_quotas` | RPM, day/month usage counters, cooldowns & circuit state | `provider_id -> ext_provider_registry (ON DELETE CASCADE)` |
| `ext_query_plans` | Planned selected/skipped providers & expected call budgets | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_query_executions` | Per-provider execution outcome, latency, attempts, redacted errors | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_intel_records` | Normalized multi-provider entities, confidence semantics & limitations | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_provider_evidence` | Provenance links & optional permitted raw excerpts | `session_id` & `result_id -> ext_intel_records (ON DELETE CASCADE)` |
| `ext_intel_correlations` | Cross-stage Stages 9–39 corroboration & enrichment links | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_intel_conflicts` | All 8 conflict types preserved explicitly | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_intel_cache` | Bounded TTL response cache & retention purge boundary | Standalone transient cache |
| `ext_privacy_disclosures` | Pre-transmit audit record of submitted targets & opt-in confirmation | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_intel_snapshots` | Deterministic SHA-256 snapshot digest per session/target | `session_id -> ext_intel_sessions (ON DELETE CASCADE)` |
| `ext_intel_changes` | Cross-snapshot temporal deltas (`ext_intel_changes`) | Baseline & current snapshot references |

## 2. Migration & FK Cascade Verification
- **Copy-DB Upgrade / Downgrade / Re-Upgrade:** Executed cleanly with exit code `0`; canonical DB `alembic current` confirmed **`p400_31 (head)`**.
- **Repository Lifecycle Tests:** `tests/database/test_migrations.py` PASSED inside cross-stage suite (`210 passed`).
- **SQLite `PRAGMA foreign_keys=ON` Cascade Verification:** `test_stage40_sqlite_fk_cascade_under_pragma_on` (`PASSED`) verified deleting an `ext_intel_sessions` row cascades cleanly to zero remaining child rows across all `8` FK-bound session child tables.
