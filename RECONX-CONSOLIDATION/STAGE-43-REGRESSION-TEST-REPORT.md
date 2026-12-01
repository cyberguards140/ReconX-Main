# STAGE 43 — Full Regression Test Report

**Execution Date:** 2026-11-29  
**Command (`task-4802`):**  
`PATH="/data/home/.venv/bin:$PATH" PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short --junitxml=/tmp/stage43_full_regression_junit.xml`

---

## 1. Observed Full-Suite Results

- **Collected & Executed Tests:** **`1,103`** (`tests/unit` + `tests/database`, excluding `tests/unit/test_stage8_workflows.py`)
- **Passed:** **`1,095`**
- **Failed:** **`8`** (`0` Stage 43 failures; `0` Stages 4/5/6/7/20/22/34/37/38/39/40/41/42 regressions)
- **Errors / Skipped:** **`0 / 0`**
- **Total Wall-Clock Duration:** **`576.38s`** (`0:09:36`)
- **Machine-Readable Artifact:** [STAGE-43-EVIDENCE.json](file:///data/home/Downloads/ReconX/RECONX-CONSOLIDATION/STAGE-43-EVIDENCE.json)

---

## 2. Targeted Stage 43 & Cross-Stage Results

- **Stage 43 Suite (`task-4796`):** `test_stage43_deduplication.py` + `test_stage43_security_and_scale.py` -> **`12 passed, 0 failed in 19.27s`**
- **Cross-Stage + Migrations + Stage 7 + Stage 22 (`task-4801`):** **`181 passed, 0 failed in 101.71s`**
- **`./reconx doctor` & Alembic (`task-4801`):** **`28 passed, 0 failed, 18 warnings`**; `alembic current` -> **`p400_34 (head)`**

---

## 3. Exact Inventory of the 8 Pre-Existing / Host Failures

| # | Test Case | Root Cause (Unrelated to Stage 43) |
|---:|---|---|
| 1 | `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` | Pre-existing `crawl` CLI option mismatch (`exit_code == 2`) |
| 2 | `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` | Pre-existing `JsAnalysisSession` missing `sourcemaps_discovered` attribute |
| 3 | `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded early table assertion (`unified_observations` not dropped in `downgrade -1`) |
| 4 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` | Duplicate pre-existing `crawl` CLI option failure (`exit_code == 2`) |
| 5 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` | Duplicate pre-existing `JsAnalysisSession` missing attribute failure |
| 6 | `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` | Optional host binary `nmap` not installed in container environment |
| 7 | `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` | Optional host binary `nmap` not installed in container environment |
| 8 | `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded early table assertion (`scan_configuration_snapshots` not dropped in `downgrade -1`) |
