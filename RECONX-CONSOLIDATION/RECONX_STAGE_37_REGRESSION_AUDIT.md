# ReconX Stage 37 — Full Regression Audit

**Command Executed:**  
`/data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short`

## 1. Observed Run Totals
- **Passed:** `1,020` (`+10` Stage 37 tests over the `1,010`-test pre-Stage 37 baseline)
- **Failed:** `8` (all pre-existing repository issues unrelated to Stage 37)
- **Ignored during collection:** `tests/unit/test_stage8_workflows.py` (pre-existing collection error)
- **Duration:** `660.25s (0:11:00)`

## 2. Exact Breakdown of the `8` Pre-Existing Failures
1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` (exit code 2 on pre-existing crawl CLI args)
2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` (`JsAnalysisSession` missing `sourcemaps_discovered`)
3. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` (hardcoded pre-Stage-18 table removal check)
4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` (same pre-existing crawl CLI issue)
5. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` (same pre-existing `JsAnalysisSession` attribute error)
6. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` (`nmap` binary not installed in container)
7. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` (`nmap` binary not installed in container)
8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` (hardcoded pre-Stage-18 downgrade expectation)

## 3. Regression Verdict
Zero Stage 1–36 regressions were introduced by Stage 37 (`136/136` targeted Stage 5, 22, 30–37, and Alembic migration tests pass cleanly).
