# ReconX Stage 37 — Database & Migration Report

**Migration:** `migrations/versions/p400_28_stage37_app_comm_intelligence.py` (`345` lines)  
**Revision Chain:** `revision = "p400_28"`, `down_revision = "p400_27"`  
**Repository (`src/reconx/core/app_communication/persistence.py`, `610` lines):** `AppCommunicationRepository`

## 1. Schema Tables Created (`12`)
`app_comm_sessions`, `app_comm_applications`, `app_comm_pages`, `app_comm_assets`, `app_comm_clients`, `app_comm_call_sites`, `app_comm_relationships`, `app_comm_group_associations`, `app_comm_parameter_flows`, `app_comm_unmatched_orphans`, `app_comm_snapshots`, `app_comm_changes`.

## 2. Foreign Key & Cascade Integrity
- Child records reference `app_comm_sessions.session_id` (plus parent `app_comm_applications.app_id`, `app_comm_assets.asset_id`, `app_comm_relationships.relationship_id`) with `ON DELETE CASCADE`.
- `AppCommunicationRepository.save_session()` validates valid `app_ids`, `asset_ids`, and `rel_ids` sets before batched `conn.execute(table.insert(), rows)` and clears prior session children deterministically.
- Explicitly tested under SQLite `PRAGMA foreign_keys=ON` across temporary test DBs and live `reconx.db` (`911` total SQLite tables, `alembic current` == `p400_28`).
- Full lifecycle `tests/database/test_migrations.py::test_alembic_migrations_lifecycle` passed (`upgrade` -> `downgrade` -> `upgrade`).
