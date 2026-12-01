# STAGE 41 — CLI, REST API & Dashboard V2 Parity Report

**Audit Date:** 2026-11-29  
**Parameter Schema:** `"tech_lifecycle"` (`52` total parameters: `38` boolean, `14` non-boolean, `7` groups, `5` profiles, `5` locked guards)

---

## 1. Surface Parity Verification Matrix

| Capability | Core Service (`service.py`) | CLI (`tech-lifecycle` / `eol`) | REST API (`/api/v1/tech-lifecycle`) | Dashboard V2 (`#stage41LifecycleSection`) |
|---|---|---|---|---|
| List Profiles & 52 Params | `STAGE41_PROFILES` | `profiles --json-out` | `GET /profiles` | `TOOL_PARAMETER_CATALOG['tech_lifecycle']` |
| Browse/Search Catalogue | `list_products()`, `get_product_detail()` | `catalogue`, `product`, `releases` | `GET /catalogue`, `GET /catalogue/{id}` | `catalogue` tab |
| Import Local Dataset JSON | `import_local_dataset()` | `import-dataset` | `POST /import-dataset` | Inline textarea + `stage41ImportDataset()` |
| List / Refresh External Feeds | `list_lifecycle_providers()`, `refresh_external_sources()` | `providers`, `refresh`, `refresh-history` | `GET /providers`, `POST /refresh`, `GET /refresh-history` | `providers` tab + consent toggle + `stage41ToggleProvider()` |
| Version Comparison | `LifecycleVersionEngine.compare_versions()` | `compare-versions` | `POST /compare-versions` | Exposed via evaluation outcome & detail view |
| Dry-Run / Evaluate | `evaluate_target_async()` | `evaluate` (`--no-graph`, flags) | `POST /dry-run`, `POST /evaluate` | `runStage41Evaluation(true/false)` |
| Sessions / Cancel | `list_sessions()`, `get_session()`, `cancel_session()` | `sessions`, `status`, `cancel` | `GET /sessions`, `GET /sessions/{id}`, `POST /sessions/{id}/cancel` | `history` tab + KPI bar |
| Conflicts / Unknowns / Provenance | `LifecycleEvaluation`, `conflicts`, `provenance` | `conflicts`, `unknowns`, `provenance` | `GET .../conflicts`, `.../unknowns`, `.../provenance` | Dedicated `conflicts` & `provenance` tabs |
| Timeline Milestones | Evaluation date fields | `status` + JSON/Markdown | `GET /sessions/{id}/timeline` | `timeline` tab |
| Historical Snapshot Diff | `diff_sessions()` | `diff <base> <cur>` | `POST /diff` | `stage41DiffRecentSessions()` |
| Multi-Format Export | `export_session()` | `export --fmt --report-kind --out` | `GET /sessions/{id}/export` | `exportStage41Report()` |
| Non-Secret Persistence & Guards | `resolve_stage41_config()` | Explicit CLI flags | Explicit `explicit_options` JSON | `saveNonSecretToolConfigToStorage` & 5 locked `MANDATORY_GUARDS` |
