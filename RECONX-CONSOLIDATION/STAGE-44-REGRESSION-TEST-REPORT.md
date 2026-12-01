# STAGE 44 — Full Regression Test Report

**Execution Date:** 2026-11-29  
**Command (`task-5130`):**  
`PATH="/data/home/.venv/bin:$PATH" PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short --junitxml=/tmp/stage44_full_regression_junit.xml`

---

## 1. Observed Full-Suite Results

- **Collected & Executed Tests:** **`1,114`** (`tests/unit` + `tests/database`, excluding `tests/unit/test_stage8_workflows.py`)
- **Passed:** **`1,106`**
- **Failed:** **`8`** (`0` Stage 44 failures; `0` Stages 5/7/22/38–43 regressions)
- **Errors / Skipped:** **`0 / 0`**
- **Total Wall-Clock Duration:** **`634.77s`** (`0:10:34`)
- **Machine-Readable Bundle:** [STAGE-44-EVIDENCE.json](file:///data/home/Downloads/ReconX/RECONX-CONSOLIDATION/STAGE-44-EVIDENCE.json)

---

## 2. Targeted Stage 44 & Cross-Stage Runs

- **Stage 44 Suite (`task-5091`):** `test_stage44_correlation.py` + `test_stage44_security_and_scale.py` -> **`11 passed, 0 failed, 0 skipped in 24.87s`**
- **Cross-Stage + Migrations Suite (`task-5095`):** **`129 passed, 0 failed, 0 skipped in 113.27s`**
- **`./reconx doctor` & Alembic (`task-5091`):** **`28 passed, 0 failed, 18 warnings (Total: 46)`**; `alembic current` -> **`p400_35 (head)`**

---

## 3. Exact Inventory of the 8 Pre-Existing / Host Environment Failures

| # | Test Case | Root Cause (Unrelated to Stage 44) |
|---:|---|---|
| 1 | `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` | Pre-existing `crawl` CLI option mismatch (`exit_code == 2`) |
| 2 | `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` | Pre-existing `JsAnalysisSession` missing `sourcemaps_discovered` attribute |
| 3 | `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded early table assertion (`unified_observations` not dropped in `downgrade -1` from head) |
| 4 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` | Pre-existing `crawl` CLI option mismatch (`exit_code == 2`) |
| 5 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` | Pre-existing `JsAnalysisSession` missing attribute failure |
| 6 | `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` | Optional host binary `nmap` not installed in container environment |
| 7 | `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` | Optional host binary `nmap` not installed in container environment |
| 8 | `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded early table assertion (`scan_configuration_snapshots` not dropped in `downgrade -1`) |
