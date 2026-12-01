# ReconX Stage 35 — Cross-Stage Regression Audit

## 1. Combined Repository Regression Run

**Command Executed:**
```bash
/data/home/.venv/bin/pytest tests/unit tests/database/test_migrations.py tests/database/test_database.py --ignore=tests/unit/test_stage8_workflows.py --ignore=tests/unit/test_db_hardening.py -q
```
**Observed Result:** **996 passed, 6 failed, 143 warnings in 391.42s (0:06:31)** (exit code `1` due to 6 pre-existing failures outside Stage 35).

## 2. Exact Breakdown of the 6 Pre-Existing Non-Stage-35 Failures & Exclusions

1. **`tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands`** — Pre-existing consolidation drift (`crawl start` exits `2` on `--max-pages`).
2. **`tests/unit/test_cli_comprehensive.py::test_cli_js_commands`** — Pre-existing consolidation drift (`AttributeError: 'JsAnalysisSession' object has no attribute 'sourcemaps_discovered'`).
3. **`tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands`** — Same pre-existing Stage 25 CLI test copy.
4. **`tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands`** — Same pre-existing Stage 26 CLI test copy.
5. **`tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host`** — Host environment lacks optional `nmap` binary (`is_installed == False`).
6. **`tests/unit/test_tool_registry.py::test_tool_registry_installed_status`** — Host environment lacks optional `nmap` binary (`metadata.installed == False`).
7. *Excluded pre-existing module (`--ignore=tests/unit/test_stage8_workflows.py`)* — Fails pytest collection with pre-existing `ModuleNotFoundError: No module named 'reconx.core.workflow.queue'` (moved to `reconx.core.workflows.priority_queue`).
8. *Run separately (`tests/database/test_database_hardening.py` + `tests/unit/test_db_hardening.py`)* — **4 passed, 2 failed** (only the two hardcoded `p400_07`/`p400_08` head `downgrade -1` assertions fail under `p400_26`).

## 3. Verified Non-Regression of Core Subsystems

- **Stage 5 Universal Parameter Registry & Dashboard V2 Matrix (`tests/unit/test_stage5_parameters.py`)**: PASSED (`23` binary tool count, `272` parameters, `144` booleans, and Dashboard V2 DOM hooks preserved).
- **Stage 22 Topology Graph (`tests/unit/test_stage22_topology.py`)**: PASSED (`37` `TopologyRelationshipType` entries and catalog preserved).
- **Stage 33 JS Endpoints (`tests/unit/test_stage33_js_endpoints.py`) & Stage 34 API Endpoint Intelligence (`tests/unit/test_stage34_api_intelligence.py`)**: All tests PASSED without modification to Stage 33/34 behavior.
- **Database Migration Lifecycle (`tests/database/test_migrations.py`) & ORM CRUD (`tests/database/test_database.py`)**: All tests PASSED cleanly.
