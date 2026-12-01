# STAGE 46 — Regression Test Report

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Full Repository Regression (`task-5614`)

Command: `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q`
Observed Result: **`1,120 passed, 8 failed, 329 warnings in 613.83s (0:10:13)`** (`test_stage8_workflows.py` excluded per invocation filter; **`0` Stage 46 failures**).

**Pre-Existing Baseline Failures Observed (8 total, unrelated to Stage 46):**
1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands`
2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands`
3. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` (asserts legacy head `scan_configuration_snapshots`)
4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands`
5. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands`
6. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host`
7. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status`
8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` (asserts legacy head `scan_configuration_snapshots`)

**Diagnostics:** `./reconx doctor` -> `28 passed, 0 failed, 18 warnings (Total: 46)`; `alembic current` -> `p400_37 (head)`; `node --check` on Dashboard V2 JS -> exit `0`.
