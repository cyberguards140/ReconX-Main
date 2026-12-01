# STAGE 42 — Full Regression Test Report

**Execution Date:** 2026-11-29  
**Command (`task-4494`):**  
`PATH="/data/home/.venv/bin:$PATH" PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short --junitxml=/tmp/stage42_full_regression_junit.xml`

---

## 1. Observed Full-Suite Results

- **Collected & Executed Tests:** **`1,091`** (`tests/unit` + `tests/database`, excluding `tests/unit/test_stage8_workflows.py`)
- **Passed:** **`1,082`**
- **Failed:** **`9`** (`0` Stage 42 failures; `0` Stages 4/5/6/20/22/37/38/39/40/41 regressions)
- **Errors / Skipped:** **`0 / 0`**
- **Total Wall-Clock Duration:** **`734.44s`** (`0:12:14`)
- **Machine-Readable Artifact:** [STAGE-42-EVIDENCE.json](file:///data/home/Downloads/ReconX/RECONX-CONSOLIDATION/STAGE-42-EVIDENCE.json)

---

## 2. Targeted Stage 42 & Cross-Stage Results

- **Stage 42 Suite (`task-4482`):** `test_stage42_tool_health.py` + `test_stage42_security_and_scale.py` -> **`12 passed, 0 failed in 10.60s`**
- **Cross-Stage + Migrations + Doctor (`task-4488`):** `184 passed, 1 failed in 53.25s` (sole failure: host missing `nmap` in `test_stage23_parameters.py`)

---

## 3. Exact Inventory of the 9 Pre-Existing / Host Failures

| # | Test Case | Root Cause (Unrelated to Stage 42) |
|---:|---|---|
| 1 | `tests/unit/test_adversarial_process.py::test_sigterm_ignoring_process_killed_via_sigkill` | Container process-group signal timeout returned `-1` rather than `(-9, 137, -15)` |
| 2 | `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` | Pre-existing `crawl` CLI option mismatch (`exit_code == 2`) |
| 3 | `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` | Pre-existing `JsAnalysisSession` missing `sourcemaps_discovered` attribute |
| 4 | `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded early table assertion (`unified_observations` not dropped in `downgrade -1` from latest head) |
| 5 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` | Duplicate pre-existing `crawl` CLI option failure (`exit_code == 2`) |
| 6 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` | Duplicate pre-existing `JsAnalysisSession` missing attribute failure |
| 7 | `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` | Optional host binary `nmap` not installed in container environment |
| 8 | `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` | Optional host binary `nmap` not installed in container environment |
| 9 | `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | Hardcoded early table assertion (`scan_configuration_snapshots` not dropped in `downgrade -1`) |
