# STAGE 45 — Regression Test Report

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Full Repository Regression Result (`task-5441`)

Command: `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q`
Observed Result: **`1,114 passed, 8 failed in 588.07s`** (`test_stage8_workflows.py` excluded per invocation filter).

**Pre-Existing Non-Stage-45 Failures Observed (8 total, 0 in Stage 45):**
1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands`
2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands`
3. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` (checks legacy head table `scan_configuration_snapshots`)
4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands`
5. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands`
6. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host`
7. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status`
8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` (checks legacy head table `scan_configuration_snapshots`)

**Cross-Stage Health Checks:** `./reconx doctor` -> `28 passed, 0 failed, 18 warnings`; `alembic current` -> `p400_36 (head)`; `node --check` on Dashboard V2 JS -> exit `0`.
