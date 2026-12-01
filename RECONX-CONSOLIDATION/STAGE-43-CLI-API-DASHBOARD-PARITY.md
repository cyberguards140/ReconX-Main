# STAGE 43 — CLI, REST API & Dashboard V2 Parity Matrix

| Capability | Core Engine | CLI (`./reconx dedup`) | REST API (`/api/v1/dedup`) | Dashboard V2 (`#view-dedup`) |
|---|---|---|---|---|
| **Profiles & 52-Param Schema** | `get_stage43_parameter_schema()` | `profiles` | `GET /profiles` | `Config & Toggles` (`TOOL_PARAMETER_CATALOG['deduplication']`) |
| **Overview KPIs** | `get_overview()` | `overview` | `GET /overview` | `stage43KpiRow` (`8` real DB-backed KPIs) |
| **Normalizer Inspect** | `inspect_normalization()` | `normalize` | `POST /normalize` | Invoked via ingestion / preview |
| **Ingest Observation** | `ingest_observation()` | `ingest` | `POST /ingest` | Triggered across ingestion/reconcile |
| **Canonical Inventory & Multi-Form Search** | `search()` | `entities`, `search` | `GET /entities` | Search/Type/Dup filters + `Canonical Entities` tab |
| **Entity Detail, Raw Obs & Aliases** | `get_entity()` | `inspect`, `observations` | `GET /entities/{id}`, `/observations`, `/aliases` | `stage43DetailDrawer` |
| **Duplicate Candidate Review** | `list_candidates()`, `reject_candidate()` | `candidates` | `GET /candidates`, `POST /candidates/{id}/reject` | `Duplicate Candidates` tab |
| **Preview, Confirmed Merge & Rollback** | `preview_manual_merge()`, `confirm_manual_merge()`, `rollback_decision()` | `preview-merge`, `merge --confirm`, `rollback` | `POST /merge/preview`, `/merge/confirm`, `/decisions/{id}/rollback` | `Preview Merge` / `Confirm Reversible Merge` / `Rollback Merge` buttons |
| **Dry-Run & Batch Reconciliation** | `run_reconciliation_async()` | `reconcile --dry-run` / `--resume`, `jobs`, `cancel` | `POST /reconcile`, `/reconcile/preview`, `GET /jobs`, `POST /jobs/{id}/cancel` | `Dry-Run Preview` / `Run Reconcile` / `Cancel Job` buttons |
| **Conflicts & Unresolved** | `list_conflicts()`, `list_unresolved()` | `conflicts`, `unresolved` | `GET /conflicts`, `GET /unresolved` | `Identity Conflicts` & `Unresolved Records` tabs |
| **Sanitized Exports** | `DedupExporter` | `export --fmt` | `GET /export?fmt=` (`nosniff`) | `Export` button (JSON/MD/HTML/CSV) |
