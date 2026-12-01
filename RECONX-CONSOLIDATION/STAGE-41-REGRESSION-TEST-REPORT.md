# STAGE 41 — Full Regression Test Report

**Execution Date:** 2026-11-29  
**Command (`task-4000`):**  
`PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short --junitxml=/tmp/stage41_full_regression_junit.xml`

---

## 1. Observed Full-Suite Results

- **Collected & Executed Tests:** **1,079** (`tests/unit` + `tests/database`, excluding `tests/unit/test_stage8_workflows.py`)
- **Passed:** **1,071**
- **Failed:** **8** (all pre-existing repository or host-environment assertions outside Stage 41; **0** Stage 41 failures, **0** Stages 20/22/37/38/39/40 regressions)
- **Errors / Skipped:** **0 / 0**
- **Total Wall-Clock Duration:** **`640.98s`** (`0:10:40`)
- **Machine-Readable Artifact:** [STAGE-41-EVIDENCE.json](file:///data/home/Downloads/ReconX/RECONX-CONSOLIDATION/STAGE-41-EVIDENCE.json)

## 2. Targeted Pre-Stage / Cross-Stage Suite (`task-3994`)

`test_migrations.py`, `test_core_modules.py`, `test_zero_coverage_modules.py`, `test_stage5_parameters.py`, `test_stage20*.py`, `test_stage22_topology.py`, `test_stage37*.py`, `test_stage38*.py`, `test_stage39*.py`, `test_stage40*.py`, `test_stage41*.py`:
- **Result:** **`166 passed, 0 failed in 62.84s`**

## 3. Exact Inventory of the 8 Pre-Existing / Host Failures

| # | Test Case | Root Cause (Unrelated to Stage 41) |
|---|---|---|
| 1 | `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` | Pre-existing CLI exit code `2` option mismatch on `crawl`. |
| 2 | `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` | Pre-existing `JsAnalysisSession` missing `sourcemaps_discovered` attribute. |
| 3 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` | Duplicate pre-existing crawl CLI option test failure (`exit_code == 2`). |
| 4 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` | Duplicate pre-existing `JsAnalysisSession` missing attribute failure. |
| 5 | `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded table expectation (`unified_observations` not dropped in `downgrade -1` from current later Alembic head). |
| 6 | `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded table expectation (`scan_configuration_snapshots` not dropped in `downgrade -1` from current later Alembic head). |
| 7 | `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` | Host binary `nmap` not installed in container environment (confirmed by `./reconx doctor` WARN). |
| 8 | `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` | Host binary `nmap` not installed in container environment. |
