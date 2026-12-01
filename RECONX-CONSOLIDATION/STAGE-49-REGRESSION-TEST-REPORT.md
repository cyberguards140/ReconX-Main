# STAGE 49 — Full Regression Test Report

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Latest Observed Verification Evidence

- **Stage 49 Dedicated Suite:** `6 passed, 0 failed in 15.35s` (`tests/unit/test_stage49_workflows_e2e.py`, `tests/unit/test_stage49_ai_evidence_reporting_security.py`)
- **Cross-Stage & Migration Suite (uncontended):** `133 passed, 0 failed in 155.36s` (Stages `5`, `37`, `40`–`49`, `test_remediation_verification.py`, `tests/database/test_migrations.py`)
- **Full Regression Suite (`tests/unit` + `tests/database`, ignoring broken legacy `test_stage8_workflows.py`):** `1,139 passed, 8 pre-existing unrelated failures in 562.05s (0:09:22)` (`0` Stage 49 failures; prior baseline `1,133 passed, 8 failed`)
- **Legacy `tests/unit/test_stage8_workflows.py` Note:** Collection error pre-existed Stage 49 (`ModuleNotFoundError: No module named 'reconx.core.workflow.queue'`), explicitly logged in baseline audit and regression report
- **Stage 49 Scale & Memory Benchmark (`40` evidence artifacts + synthesis + report):** `258.62 ms` elapsed, `432.0 KB` peak traced RAM (`tracemalloc`)
- **Live `reconx.db` Copy Verification:** `sync_cross_stage_evidence` indexed `100` Stage 7 evidence links; `comprehensive_intelligence_workflow` (`demo.testfire.net`) completed `100.0%` (`14` steps, `13` newly indexed evidence artifacts); synthesis summarized `25` domains/subdomains & `105` web URLs; Markdown Executive Report `rep49_96417b894329` (`1,952` bytes, `sha256: 98fd60c990a9c2f9...`) generated cleanly on copy DB
- **Alembic Migration `p400_40`:** Verified `upgrade head -> downgrade p400_39 -> upgrade head` on copy DB; live `alembic current` reports `p400_40 (head)` (`10` `wf49_*` tables, `web_endpoints` preserved at `259` rows)
- **Universal Parameter Registry & Dashboard V2:** `23` external CLI tools (`272` params / `144` booleans) + `15` internal subsystem engines = **`38` total schemas (`1,144` parameters / `734` booleans)**; `unified_workflow` schema holds **`76` parameters (`52` booleans incl. `5` locked mandatory guards, `24` non-booleans)**; Dashboard V2 JS (`826,900` chars) `node --check` exit `0`
- **Diagnostics (`./reconx doctor`):** `28 passed, 0 failed, 18 warnings (Total: 46)`

## 2. Documented Pre-Existing Failures (`8` Failed Tests + `1` Ignored Legacy File)

- `tests/unit/test_stage8_workflows.py` excluded via `--ignore` because it fails collection with pre-existing `ModuleNotFoundError: No module named 'reconx.core.workflow.queue'`.
- All `8` failures in `task-6476` pre-existed Stage 49 cleanly (zero tests removed, skipped, or relaxed):

| # | Test Node | Pre-Existing Observed Failure | Stage 49 Impact |
|---|---|---|---|
| 1 | `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` | `SystemExit(2)` | Pre-existing unrelated |
| 2 | `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` | `AttributeError: 'JsAnalysisSession' object has no attribute 'sourcemaps_discovered'` | Pre-existing unrelated |
| 3 | `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | `assert 'unified_observations' not in tables` | Pre-existing unrelated |
| 4 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` | `SystemExit(2)` | Pre-existing unrelated |
| 5 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` | `AttributeError: 'JsAnalysisSession' object has no attribute 'sourcemaps_discovered'` | Pre-existing unrelated |
| 6 | `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` | Host `nmap` absent | Pre-existing unrelated |
| 7 | `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` | Host `nmap` absent | Pre-existing unrelated |
| 8 | `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | `assert 'scan_configuration_snapshots' not in tables` | Pre-existing unrelated |
