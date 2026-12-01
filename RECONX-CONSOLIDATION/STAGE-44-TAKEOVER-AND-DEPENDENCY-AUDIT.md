# STAGE 44 — Takeover & Dependency Audit

**Audit Date:** 2026-11-29  
**Repository:** `/data/home/Downloads/ReconX`  
**Preceding Head Revision:** `p400_34` (Stage 43 — Universal Deduplication & Intelligence Record Identity Management)  
**Target Migration Revision:** `p400_35` (`down_revision = "p400_34"`)

---

## 1. Repository & Database Baseline Verification

Before designing Stage 44, the canonical ReconX workspace and SQLite database (`reconx.db`, `990` existing tables prior to `p400_35`) were directly inspected:
- Stage 43 (`src/reconx/core/deduplication/`), Stage 42 (`src/reconx/core/tool_health/`), Stage 41 (`src/reconx/core/tech_lifecycle/`), Stage 40 (`src/reconx/core/external_intel/`), Stage 39 (`src/reconx/core/infra_intel/`), Stage 38 (`src/reconx/core/tech_intel/`), Stage 37 (`src/reconx/core/app_communication/`), Stage 36 (`src/reconx/core/api_parameters/`), Stage 35 (`src/reconx/core/api_schema/`), Stage 34 (`src/reconx/core/api_intelligence/`), Stage 32 (`src/reconx/core/js_discovery/`), Stage 33 (`src/reconx/core/js_endpoints/`), Stage 30 (`src/reconx/core/app_structure/`), Stage 22 (`src/reconx/core/topology/`), and Stage 7 (`src/reconx/core/intelligence/`) are present in source and Alembic migrations `p400_07`–`p400_34`.
- Non-empty live data tables verified in `reconx.db` at takeover included:
  - `assets` (`664` rows), `asset_relationships` (`54` rows)
  - `attack_surface_nodes` (`1,423` rows), `attack_surface_edges` (`1,037` rows)
  - `http_observations` (`275`), `crawl_tasks` (`275`), `web_origins` (`20`), `web_endpoints` (`259`), `web_forms` (`63`), `web_parameters` (`197`)
  - `api_schema_documents` (`101`), `api_schema_operations` (`301`), `api_schema_correlations` (`301`)
  - `api_param_records` (`4,229`), `api_param_correlations` (`4,204`), `api_param_conflicts` (`8,043`)
  - `app_comm_relationships` (`37`)
  - `tech_intel_detections` (`102` using columns `canonical_name`, `vendor`, `application`, `version_summary`), `tech_intel_versions` (`58`), `tech_intel_associations` (`123`), `tech_intel_conflicts` (`1`+ present)
  - `infra_intel_classifications` (`38`), `infra_intel_dns_chains` (`25`), `infra_intel_asn_ip` (`25`), `infra_intel_evidence` (`114`)
  - `th_tool_records` (`1`), `th_health_checks` (`4`), `th_provider_health` (`35`)
- Empty-on-host (schema present, `0` rows populated yet in `reconx.db`) tables: `unified_observations`, `applications`, `app_pages`, `js_inventory_assets`, `api_endpoints`, `ext_intel_records`, `tl_lifecycle_evaluations`, `dedup_canonical_entities`.

---

## 2. Stage 44 Dependency Matrix

| Dependency | Required Verification | Classification | Evidence & Integration Handling |
|---|---|---|---|
| **Stage 7** | Unified observation, provenance (`UnifiedProvenanceRecord`) & `AttackSurfaceGraph` | **Verified implemented** | `src/reconx/core/intelligence/{models,provenance,graph,query}.py`; `assets` & `attack_surface_*` active; `unified_observations` populated dynamically at scan ingestion. Stage 44 reads both and adds `search_unified_with_stage44` + `sync_to_stage7_attack_surface`. |
| **Stage 22** | Existing graph (`TopologyGraphEngine`) and network relationships (`TopologyRelationshipType`) | **Verified implemented** | `src/reconx/core/topology/{models,types,graph,history,service}.py`; bridges via `TopologyIntelligenceService.correlate_stage22_topology`. |
| **Stages 30–37** | Application, frontend JS, API endpoints, OpenAPI schema, parameters & app-comm mapping | **Verified implemented** (partial live rows) | Modules and `p400_21`–`p400_28` schemas complete. Schema/param/app-comm tables hold live rows; JS inventory/extracted endpoints have schema present (`0` rows until JS scans run), handled cleanly without fabrication. |
| **Stages 38–39** | Technology fingerprinting (`tech_intel_*`) and WAF/CDN/hosting infrastructure (`infra_intel_*`) | **Verified implemented** | Active detections (`102`) and infra ASN/DNS/evidence (`25`/`114`) verified and ingested via exact inspected columns (`canonical_name`, `infra_intel_asn_ip`). |
| **Stage 40** | External intelligence source provenance (`ext_intel_*`) | **Verified implemented** (0 rows in live DB) | Complete schema & service in `src/reconx/core/external_intel/`; handled cleanly with `missing_external_observation` / fixture tests when local DB has no provider cache rows. |
| **Stage 41** | Technology lifecycle context (`tl_*`) | **Verified implemented** (0 rows in live DB) | Schema `p400_32` & `src/reconx/core/tech_lifecycle/` verified; Stage 44 preserves non-vulnerability awareness constraint. |
| **Stage 42** | Tool and provider health reliability (`th_*`) | **Verified implemented** | Active rows in `th_tool_records`, `th_health_checks`, `th_provider_health`; ingested into segregated Tool & Evidence relationship family. |
| **Stage 43** | Canonical entity IDs (`dedup_canonical_entities`) & deduplication associations | **Verified implemented** | `p400_34` & `src/reconx/core/deduplication/` reused directly via deterministic canonical ID keys & `dedup_canonical_entities` lookups. |
| **History** | Time-aware observations and snapshot deltas | **Verified implemented** | Extends Stage 22 `TopologyHistoryTracker` with persistent `corr_historical_states` and `corr_graph_snapshots`. |
| **UI/API/CLI** | FastAPI auth/routes, Typer CLI, Parameter Registry (`list_schemas()==23`) & Dashboard V2 | **Verified implemented** | Dual-prefix FastAPI mounts, Typer CLI sub-app, `_subsystem_schemas` lazy registration, and Dashboard V2 `#tab-correlation` panel follow exact host conventions. |
