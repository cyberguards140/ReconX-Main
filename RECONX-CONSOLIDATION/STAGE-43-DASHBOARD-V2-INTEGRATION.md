# STAGE 43 — Dashboard V2 Integration (`Deduplication`)

**Frontend:** [reconx-dashboard-v2.html](file:///data/home/Downloads/ReconX/src/reconx/dashboard/reconx-dashboard-v2.html) (`node --check` exit code `0`).

- **Navigation & View:** Preserves existing navigation structure while adding `#tab-dedup` (`🧬 Deduplication`) and `#view-dedup` (`#stage43DedupSection`).
- **Database-Backed KPI Tiles (`stage43KpiRow`):** Live counts from `/api/v1/dedup/overview` (Canonical Entities, Raw Observations, Dup Associations, Pending Candidates, Unresolved Records, Open Conflicts, Failed Norm, Last Reconcile).
- **Operational Sub-Tabs & Controls:** `Canonical Entities` (+ inspect drawer with original observations, aliases, decisions & `Rollback Merge`), `Duplicate Candidates` (`Preview Merge`, `Confirm Reversible Merge`, `Keep Distinct`), `Identity Conflicts`, `Unresolved Records`, `Reconciliation Jobs` (`Dry-Run Preview`, `Run Reconcile`, `Cancel Job`), `Config & Toggles` (`TOOL_PARAMETER_CATALOG['deduplication']`, all `52` parameters / `38` booleans).
