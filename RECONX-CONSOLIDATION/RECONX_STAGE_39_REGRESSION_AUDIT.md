# ReconX Stage 39 — Regression Audit Report

**Run ID:** `task-3343`  
**Command:**
```bash
PATH="/data/home/.venv/bin:$PATH" PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short
```
**Observed Outcome:** **`8 failed, 1041 passed, 143 warnings in 842.58s (0:14:02)`**

---

## 1. Stage 38 Baseline vs Stage 39 Post-Implementation Comparison
| Metric | Stage 38 Certified Baseline | Stage 39 Current Run (`task-3343`) | Delta |
|---|---:|---:|---:|
| Passed Tests | `1,031` | **`1,041`** | **`+10`** (10 new Stage 39 tests) |
| Failures | `8` pre-existing | **`8`** identical pre-existing | **`0` new failures** |
| Excluded Collection File | `test_stage8_workflows.py` | `test_stage8_workflows.py` | Unchanged |

## 2. Verification of the `8` Pre-Existing Unrelated Failures
Every single failing test in `task-3343` matches the known pre-existing container/repository baseline:
1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` — pre-existing Typer exit code `2`.
2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` — pre-existing `AttributeError: 'JsAnalysisSession' object has no attribute 'sourcemaps_discovered'`.
3. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` — pre-existing downgrade assertion on `unified_observations`.
4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` — pre-existing Typer exit code `2`.
5. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` — pre-existing `AttributeError` (`sourcemaps_discovered`).
6. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` — external `nmap` binary missing in container (`is_installed=False`).
7. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` — external `nmap` binary missing in container (`installed=False`).
8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` — pre-existing downgrade assertion on `scan_configuration_snapshots`.

## 3. Conclusion
- Stage 39 introduced **0 regressions** across Stages 1–38 (`1,041` passing tests verified).
- **Pre-existing out-of-scope remediation items** remain outside Stage 39 scope (`nmap` installation, Stage 8 workflow collection error, pre-existing JS CLI `sourcemaps_discovered`, and early-stage downgrade assertions).
