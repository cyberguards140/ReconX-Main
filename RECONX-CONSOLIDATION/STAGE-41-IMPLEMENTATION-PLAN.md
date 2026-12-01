# STAGE 41 — Implementation Plan, Scope Prioritization & Lifecycle Data Freshness Rules

**Plan Date:** 2026-11-28  
**Scope Boundary:** **Stage 41 ONLY** (*Technology Lifecycle, Version Intelligence & Software Support Status*). Do NOT begin Stage 42.

---

## 1. Stage 41 Scope Prioritization
1. **Priority P0 (Core Accuracy & Non-Fabrication Foundations — Offline First):**
   - 18-category Technology Lifecycle Taxonomy preserving original product identities without merging distinct software (`nginx` != `openresty`, `mysql` != `mariadb`, `react` != `react-native`).
   - Reusable `LifecycleVersionEngine` parsing SemVer, 2-part partials (`5.4` strictly stays `minor`-precision without fabricating `5.4.0`), CalVer dates, channels (`stable`, `lts`, `rc`, `beta`, `alpha`, `preview`, `nightly`), distro packages, ranges (`>=18.0 <19.0`, `1.20.x`), prefixes/suffixes, and all 8 `VersionIdentificationConfidence` levels.
   - Maintainable Vendor & Product Catalogue (`VendorProductCatalogue`) + explainable 12-state Lifecycle Rules Engine (`LifecycleRuleEngine`) mapping vendor terminology accurately and preserving conflicts & unknowns without vulnerability hallucination.
2. **Priority P1 (Persistence, Stage 37–40 Integration & Provenance):**
   - Alembic migration **`p400_32`** (`12` `tl_*` tables with `PRAGMA foreign_keys=ON` cascades).
   - Direct cross-stage ingestion from Stage 38 (`tech_intel_service`), Stage 39 (`infra_intel_service`), Stage 37 (`app_communication_service`), Stage 20 (`VersionNormalizer`), Stage 22 graph projection, and historical snapshot diffing across all 12 lifecycle delta types.
3. **Priority P2 (Stage 40 External Lifecycle Source Reuse & Parity Interfaces):**
   - Register 7 documented lifecycle adapters (`endoflife_date`, `github_releases`, `nodejs_dist`, `pypi_json`, `npm_registry`, `python_devguide`, `php_releases`) cleanly onto Stage 40's `external_provider_registry` with explicit user consent gating, SSRF allowlists, and mock-transport contract tests.
   - Universal Parameter Registry registration (`"tech_lifecycle"`), full CLI (`reconx tech-lifecycle` / `lifecycle` / `eol`), authenticated REST API (`/api/v1/tech-lifecycle/*` & `/api/tech-lifecycle/*`), Dashboard V2 workbench inside `#view-tech`, multi-format safe exports, benchmarks, regression tests, and all 35 required `STAGE-41-*.md` + JSON reports.

---

## 2. Lifecycle Data Freshness Rules & Retention Policy
| Data Tier / Source Class | Default Freshness TTL (`freshness_ttl_seconds`) | Stale Behavior | Hard Purge / Expired Action | Override Controls |
|---|---|---|---|---|
| **Local Curated Vendor/Product Baseline** (`local_catalogue`) | `7 days` (`604,800s`) | Remains active offline with `freshness_state="stale_local_catalogue"` & advisory notice; never blocks local evaluation | Retained indefinitely unless superseded by newer local dataset import (`import-dataset`) | `--freshness-ttl`, `allow_stale_lifecycle_data` |
| **End-of-Life & Support Policy Feeds** (`endoflife_date`, `python_devguide`) | `24 hours` (`86,400s`) | Re-evaluated dynamically against current date (`as_of_date`); cached policy marked `stale` when upstream unavailable | Refreshed cleanly when `--refresh-external` + opt-in disclosure enabled | `--policy-ttl`, `--force-refresh` |
| **Vendor Release & Package Feeds** (`nodejs_dist`, `php_releases`, `github_releases`, `pypi_json`, `npm_registry`) | `6 hours` (`21,600s`) | Stale release metadata flagged explicitly (`UNKNOWN` latest if expired and `allow_stale_lifecycle_data=False`) | Transient external response cache honors Stage 40 retention boundary while preserving normalized history | `--release-ttl`, `--force-refresh`, `--allow-stale` |
| **Target Technology/Version Observations** (Stages 20/38/39) | Scan-session timestamp (`observed_at`) | Never deleted by cache purge; missing observation in later scan recorded as `not_observed_in_later_scan` rather than confirmed removed | Retained permanently inside longitudinal snapshots (`tl_snapshots`) | `--as-of-date`, `--history` |

---

## 3. Implementation Workstreams & Architecture
- **Database Migration (`p400_32`):** Create `tl_sessions`, `tl_vendors_products`, `tl_release_records`, `tl_lifecycle_policies`, `tl_version_observations`, `tl_lifecycle_evaluations`, `tl_source_provenance`, `tl_conflicts`, `tl_snapshots`, `tl_historical_changes`, `tl_refresh_history`, `tl_dataset_imports`.
- **Core Modules:** `src/reconx/core/tech_lifecycle/{models,version_engine,catalogue,providers,evaluator,ingestion,history,graph,security,exporter,persistence,service,__init__}.py`.
- **Registry, CLI, API & Dashboard V2:** Register `"tech_lifecycle"` in [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/registry.py), mount `tech-lifecycle` (`lifecycle`, `eol`) in [cli/main.py](file:///data/home/Downloads/ReconX/src/reconx/cli/main.py), mount `/api/v1/tech-lifecycle` & `/api/tech-lifecycle` in [api/main.py](file:///data/home/Downloads/ReconX/src/reconx/api/main.py), and embed `#stage41LifecycleSection` cleanly inside Dashboard V2 `#view-tech`.
- **Verification & Evidence:** Comprehensive unit, Stage 37–40 integration, security, parameter/boolean toggle parity, performance benchmarks, full regression, and all 35 `STAGE-41-*.md` + JSON artifacts under `RECONX-CONSOLIDATION/`.
