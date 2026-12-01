# ReconX Stage 35 — Takeover & Dependency Verification Report

**Generated:** 2026-11-28  
**Canonical Repository Root:** `/data/home/Downloads/ReconX`  
**Scope:** Pre-implementation verification for **Stage 35 — OpenAPI / Swagger / API Schema Discovery & Intelligence**

---

## 1. Environment, Filesystem & Git Verification

| Check | Verified Observation |
|---|---|
| `pwd` / Canonical Root | `/data/home/Downloads/ReconX` |
| Filesystem & Mounts | Ext4 on `/dev/vdb` (~14 GB free); read-write (`archivemount` is NOT active on `/data/home/Downloads/ReconX`). Legacy self-referencing symlink `/data/home/Downloads/ReconX/ReconX -> .` is gitignored; historical `/data/home/.overlay/upper/` directory exists outside the workspace. |
| Git Root & Branch | `/data/home/Downloads/ReconX`, branch `main` tracking `origin/main` at commit `f16880d` (`chore: ignore local compatibility symlink`), clean working tree prior to Stage 35 edits. Consolidation commit `55ef7dc` (`feat: complete Stages 1-34 cross-generational consolidation, API intelligence & web dashboard V2`) sits atop `a12883e`. |
| Active Python Runtime | `/data/home/.venv/bin/python` (Python 3.13.5). System `/usr/bin/python3` lacks runtime packages (`ModuleNotFoundError: fastapi`). Global CLI wrappers `/reconx` and `/usr/local/bin/reconx` invoke `/data/home/.venv/bin/python` with `PYTHONPATH=/data/home/Downloads/ReconX/ReconX/src`. Workspace `./reconx` script invokes `python3` from `PATH`. |
| Installed Packages (Verified) | `fastapi 0.165.0`, `pydantic 2.14.4`, `sqlalchemy 2.1.9`, `aiosqlite 0.22.1`, `alembic 1.20.1`, `typer 0.29.2`, `rich 15.0.0`, `httpx 0.28.1`, `requests 2.34.2`, `pyyaml 6.0.4`, `defusedxml 0.7.1`, `lxml 6.1.3`, `beautifulsoup4 4.15.0`, `pytest 9.2.0`, `pytest-asyncio 1.5.0`. `jsonschema` and `openapi-spec-validator` are **not installed**; bounded pure-Python JSON Schema & OpenAPI structural validators + `yaml.SafeLoader` will provide offline-safe Stage 35 parsing and validation. |
| Health Check (`reconx doctor`) | Executed prior to edits: **27 passed, 0 failed, 19 warnings** (18 optional external binaries absent on host + missing `.env`), exit code 0. |

---

## 2. Database & Alembic Migration Chain Audit

| Component | Verified State |
|---|---|
| Active Database | `/data/home/Downloads/ReconX/reconx.db` (SQLite 3 WAL mode, ~36.17 MB, 872 tables). |
| Current `alembic_version` | `p400_25` (confirmed directly via SQLite query). |
| Existing API Tables in DB | Phase 55 ORM tables `api_specifications`, `api_operations`, `api_drift_events` and Stage 34 tables `api_intelligence_sessions`, `api_endpoints`, `api_endpoint_groups`, `api_endpoint_parameters`, `api_endpoint_diffs` all exist in `reconx.db` with `0` rows each. |
| **Critical Finding: Broken Alembic Chain in `migrations/versions/`** | Commit `55ef7dc` left a broken revision graph in `migrations/versions/`: `98af5f1e3d81_add_intelligence_models.py` was overwritten with `revision = "p400_18"`, `down_revision = "p400_17"`; `p400_07_provenance_audit_tables.py` was overwritten with `revision = "p400_08"`, `down_revision = "p400_07"`; intermediate Stage `p400_07`..`p400_25` files are absent from `migrations/versions/` (note `/data/home/.overlay/upper/ReconX/migrations/versions/p400_25_stage34_api_endpoint_intelligence.py` exists outside the workspace). Consequently, `alembic current` raises `KeyError: '98af5f1e3d81'` and all 7 migration tests in `tests/database/test_migrations.py`, `tests/database/test_database_hardening.py`, and `tests/unit/test_db_hardening.py` fail on baseline (7 failed, 4 passed). |
| **Remediation Plan for Safe Stage 35 Integration** | Without resetting or losing data in `reconx.db`, restore the committed `98af5f1e3d81` and `p400_07` revisions (`git show a12883e:...`), cleanly restore the revision chain from `p400_07` -> ... -> `p400_25` (matching existing tables in `reconx.db`, including Stage 34's `p400_25`), and append Stage 35 migration `p400_26_stage35_api_schema_intelligence.py` (`down_revision = "p400_25"`). Verify against fresh temporary SQLite DBs AND a temporary copy of `reconx.db` before upgrading the workspace `reconx.db`. Do not mutate or drop Phase 55 (`api_specifications`) or Stage 34 tables. |

---

## 3. Baseline Test Suite Verification (Prior to Stage 35 Edits)

- `pytest tests/unit/test_stage5_parameters.py tests/unit/test_stage33_js_endpoints.py tests/unit/test_stage34_api_intelligence.py -q`: **53 passed, 2 warnings in 6.09s**.
- Stage 4–34 baseline batch (excluding `tests/unit/test_stage8_workflows.py` and database migration tests): **675 passed, 1 failed** (`tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` fails due to `nmap` binary absence on host).
- `tests/unit/test_stage8_workflows.py`: fails test collection with `ModuleNotFoundError: No module named 'reconx.core.workflow.queue'` (`WorkflowExecutionQueue` resides at `src/reconx/core/workflows/priority_queue.py`).
- `tests/database/test_migrations.py`, `tests/database/test_database_hardening.py`, `tests/unit/test_db_hardening.py`: **7 failed, 4 passed** due to the broken `migrations/versions/` chain above.

---

## 4. Stage 34 Implementation & Dependency Gap Assessment

Stage 34 (`src/reconx/core/api_intelligence/`, `src/reconx/cli/api_intel.py`, `src/reconx/api/routes/api_intel.py`, `tests/unit/test_stage34_api_intelligence.py`) provides usable endpoint normalization, method inference, grouping, validator, and in-memory session storage (`api_intel_service._sessions`). However, verification against actual source files found specific discrepancies relative to `RECONX-CONSOLIDATION/RECONX_STAGE_34_*` reports:

1. **In-Memory vs DB Persistence**: `api_intel_service` stores sessions only in `self._sessions` and does not write to `api_intelligence_sessions` / `api_endpoints` DB tables. Stage 35 will consume `api_intel_service._sessions` **and** persist/query Stage 35 records in SQLite + in-memory cache so results survive process restarts.
2. **Stage 34 Input Ingestion**: `ApiIntelligenceService.discover_endpoints()` ingests `raw_urls` and `js_endpoint_service._sessions`, but does not automatically ingest Stage 24 (`http_intelligence_service`), Stage 25 (`CrawlService`), or Stage 27 (`HistoricalIntelligenceService`) caches. Stage 35 discovery/correlation will natively consume Stage 34, Stage 33 (`js_endpoint_service`), Stage 25/30/31/27/24 services and raw files cleanly without rewriting Stage 34.
3. **API Route Authentication**: Stage 34 routes (`/api/v1/api-intel`, `/api/v1/api-endpoints`) do not enforce `Depends(get_current_user)`. Stage 35 API routes will enforce `get_current_user` / `require_operator` while respecting `RECONX_DEV_AUTO_LOGIN`.
4. **Universal Parameter Registry & Dashboard V2**: Stage 5 tests (`tests/unit/test_stage5_parameters.py`) assert exact counts on `parameter_registry.list_schemas()` (`23` tools, `272` parameters, `144` booleans). Adding a new binary entry directly to `parameter_registry._schemas` or modifying existing Dashboard V2 invariant hooks would break Stage 5 assertions. Therefore, Stage 35 will extend `UniversalParameterRegistry` with a dedicated subsystem schema registration path (keeping `list_schemas()` and `get_coverage_audit()` backward-compatible for the 23 CLI binary tools while exposing `api_schema` via `get_schema("api_schema")` / subsystem lookup) and integrate cleanly into Dashboard V2 (`#categoryToolsContainer`, `web` tab, and detail inspection modal/panel) preserving all 7 TopNav tabs and 10 Right Cockpit tabs.
5. **Report Directory & Archive Preservation**: Consolidation reports live in `/data/home/Downloads/ReconX/RECONX-CONSOLIDATION/` (`19` Stage 34 reports currently present; `reports/`, `logs/`, `outputs/` are currently empty; `data/evidence/{manifests,raw_outputs}` exist; there is no `/data/home/Downloads/ReconX/ARCHIVE/` directory on disk). Stage 35 will place all 36 reports under `/data/home/Downloads/ReconX/RECONX-CONSOLIDATION/` using `RECONX_STAGE_35_*.md` naming.

---

## 5. Summary Decision

- All prerequisites for Stage 35 are verified from the canonical `/data/home/Downloads/ReconX` repository and `/data/home/.venv` environment.
- Blocking dependency before Stage 35 DB work: **remediating the broken Alembic chain (`migrations/versions/`) safely** so `p400_26` chains on `p400_25` and passes migration tests without touching existing data in `reconx.db`.
- Stage 34 remains intact and untouched in behavior while Stage 35 bridges its models cleanly.
