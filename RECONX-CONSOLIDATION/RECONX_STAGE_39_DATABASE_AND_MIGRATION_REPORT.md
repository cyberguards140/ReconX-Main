# ReconX Stage 39 — Database & Migration Report

**Migration Revision:** `p400_30` (`down_revision = "p400_29"`)  
**Migration Script:** [p400_30_stage39_waf_cdn_proxy_hosting_intelligence.py](file:///data/home/Downloads/ReconX/migrations/versions/p400_30_stage39_waf_cdn_proxy_hosting_intelligence.py)  
**Repository Layer:** [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/persistence.py)

## 1. Delivered Schema (`12` Tables with Foreign Keys)
1. `infra_intel_sessions` (root session record)
2. `infra_provider_catalogue`
3. `infra_provider_rules`
4. `infra_intel_classifications` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
5. `infra_intel_evidence` (`FK -> infra_intel_classifications.classification_id ON DELETE CASCADE`, `FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
6. `infra_intel_dns_chains` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
7. `infra_intel_asn_ip` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
8. `infra_intel_tls_correlations` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
9. `infra_intel_conflicts` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
10. `infra_intel_overrides` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
11. `infra_intel_snapshots` (`FK -> infra_intel_sessions.session_id ON DELETE CASCADE`)
12. `infra_intel_changes`

## 2. Verification Evidence
- Copy-DB roundtrip tested on `/tmp/reconx_p400_30_copy.db`: `upgrade head -> downgrade p400_29 -> upgrade head` succeeded cleanly preserving prior Stages 1–38 rows.
- Live canonical database `/data/home/Downloads/ReconX/reconx.db` upgraded cleanly to **`p400_30 (head)`** (`alembic current` verified).
- SQLite `PRAGMA foreign_keys=ON` `ON DELETE CASCADE` verified across `classifications`, `evidence`, `dns_chains`, and `asn_ip` in `test_stage39_redaction_xss_csv_traversal_and_fk_cascade`.
- Migration lifecycle test `tests/database/test_migrations.py` passed (`task-3338`: included in `259 passed`).

## 3. Limitations & Notes
- Caught and resolved SQLite naive/aware `created_at` sorting across reloaded session caches in `service.py:221`.
