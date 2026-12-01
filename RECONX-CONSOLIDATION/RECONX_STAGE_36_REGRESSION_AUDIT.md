# ReconX Stage 36 — Regression Audit Report

## 1. Targeted Joint Stage Runs

- **Stages 25, 27, 30, 33, 34, 35 & 36 Joint Verification** (`pytest tests/unit/test_stage25_crawler.py tests/unit/test_stage27_archive.py tests/unit/test_stage30_app_structure.py tests/unit/test_stage33_js_endpoints.py tests/unit/test_stage34_api_intelligence.py tests/unit/test_stage35_api_schema.py tests/unit/test_stage35_security_and_scale.py tests/unit/test_stage36_api_parameters.py tests/unit/test_stage36_security_and_scale.py -q`, `task-2158`):
  - **Result**: **`125 passed, 0 failed, 2 warnings in 16.89s`**.
- **Stage 5 Parameter Registry + Stage 22 Topology Contract**:
  - `tests/unit/test_stage5_parameters.py` & `tests/unit/test_stage22_topology.py`: **`39 passed, 0 failed in 6.14s`** (and verified `100%` passing inside full regression).
- **Database Migration Lifecycle**:
  - `tests/database/test_migrations.py`: **`PASSED`** (`base -> p400_27 -> base -> p400_27`), confirming intact chain from Phase 0 through `p400_27`.

## 2. Full Repository Regression Suite (`task-2167`)

Command: `/data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short`

- **Observed Outcome**: **`1010 passed, 8 failed, 143 warnings in 752.43s (0:12:32)`**.
- **Exclusion Note**: `tests/unit/test_stage8_workflows.py` was excluded due to a pre-existing broken import (`reconx.core.workflow.queue` moved prior to Stage 34).
- **Root-Cause Breakdown of All 8 Pre-Existing Failures (`0` Caused by Stage 36)**:
  1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` — pre-existing Stage 25 CLI consolidation mismatch.
  2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` — pre-existing `JsAnalysisSession` attribute mismatch (`sourcemaps_discovered`).
  3. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` — duplicate pre-existing Stage 25 CLI test.
  4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` — duplicate pre-existing Stage 26 CLI test.
  5. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` — expects host `nmap` binary (`nmap` not installed in container).
  6. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` — expects host `nmap` binary (`nmap` not installed in container).
  7. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` — asserts pre-Stage-18 `p400_08` downgrade removes `unified_observations` (`downgrade -1` now drops Stage 36 `p400_27` cleanly).
  8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` — asserts pre-Stage-18 `p400_07` downgrade behavior on `downgrade -1`.

- **Health Check (`./reconx doctor`)**: **`28 passed, 0 failed, 18 warnings (Total: 46 checks)`**.
