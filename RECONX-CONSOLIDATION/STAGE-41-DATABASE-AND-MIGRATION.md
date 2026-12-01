# STAGE 41 — Database Schema & Alembic Migration (`p400_32`)

**Audit Date:** 2026-11-29  
**Migration:** [p400_32_stage41_tech_lifecycle_version_intelligence.py](file:///data/home/Downloads/ReconX/migrations/versions/p400_32_stage41_tech_lifecycle_version_intelligence.py) (`308` lines)  
**Repository Layer:** [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/persistence.py) (`855` lines)

---

## 1. Alembic Chain & Live Migration Verification

- **`revision`:** `p400_32`
- **`down_revision`:** `p400_31` (Stage 40)
- **Live Canonical DB (`reconx.db`):** Verified at `p400_32 (head)` via `/data/home/.venv/bin/alembic current` (`2026-11-29`) and `./reconx doctor` (`Database connection: PASS`).
- **Round-Trip Upgrade/Downgrade:** Tested clean `upgrade head` -> `downgrade p400_31` -> `upgrade head` in `tests/database/test_migrations.py` (`test_alembic_migrations_lifecycle`) and temporary copy DB checks.

## 2. 12 Relational Tables & Indexes (`tl_*`)

| # | Table Name | Primary Key | Key Relationships / Cascade / Indexes |
|---|---|---|---|
| 1 | `tl_sessions` | `session_id` | `ix_tl_sessions_target`; parent of session-scoped children |
| 2 | `tl_vendors_products` | `product_id` | `ix_tl_vp_cat`, `ix_tl_vp_vendor` |
| 3 | `tl_release_records` | `release_rec_id` | FK `product_id -> tl_vendors_products.product_id (ON DELETE CASCADE)`, `ix_tl_rel_product` |
| 4 | `tl_lifecycle_policies` | `policy_id` | FK `product_id -> tl_vendors_products.product_id (ON DELETE CASCADE)`, `ix_tl_pol_product` |
| 5 | `tl_version_observations` | `obs_id` | FK `session_id -> tl_sessions.session_id (ON DELETE CASCADE)`, `ix_tl_obs_session` |
| 6 | `tl_lifecycle_evaluations` | `eval_id` | FK `session_id -> tl_sessions.session_id (ON DELETE CASCADE)`, `ix_tl_eval_session` |
| 7 | `tl_source_provenance` | `prov_id` | FK `session_id -> tl_sessions.session_id (ON DELETE CASCADE)`, `ix_tl_prov_session` |
| 8 | `tl_conflicts` | `conflict_id` | FK `session_id -> tl_sessions.session_id (ON DELETE CASCADE)`, `ix_tl_conf_session` |
| 9 | `tl_snapshots` | `snapshot_id` | FK `session_id -> tl_sessions.session_id (ON DELETE CASCADE)`, `ix_tl_snap_session` |
| 10 | `tl_historical_changes` | `change_id` | `ix_tl_chg_target` |
| 11 | `tl_refresh_history` | `refresh_id` | `ix_tl_ref_source` |
| 12 | `tl_dataset_imports` | `import_id` | Records SHA-256 dataset import provenance |

## 3. Foreign-Key Cascade Enforcement (`PRAGMA foreign_keys=ON`)

`TechLifecycleRepository` attaches an SQLAlchemy `"connect"` listener (`_enable_sqlite_fk`) executing `PRAGMA foreign_keys=ON` on every SQLite connection. Verified directly by `test_stage41_sqlite_fk_cascade_under_pragma_on`: deleting a `tl_sessions` row atomically cascades zero residual rows across `tl_version_observations`, `tl_lifecycle_evaluations`, `tl_source_provenance`, `tl_conflicts`, and `tl_snapshots`.
