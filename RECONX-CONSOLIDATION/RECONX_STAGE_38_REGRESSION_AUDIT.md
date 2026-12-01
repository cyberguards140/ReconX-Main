# ReconX Stage 38 — Regression Audit

## 1. Full Repository Run (`task-2941`)

```bash
/data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short
```
**Observed Outcome:** **`1031 passed, 8 failed, 143 warnings in 725.66s (0:12:05)`**  
*(Excluded file: `tests/unit/test_stage8_workflows.py` due to pre-existing `ImportError` collection issue present before Stage 38.)*

## 2. Comparison Against Stage 37 Baseline

| Metric | Pre-Stage 38 Baseline (Stage 37 Certified) | Post-Stage 38 Run | Delta |
|---|---:|---:|---:|
| Passed Tests (`--ignore=test_stage8_workflows.py`) | 1,020 | 1,031 | **+11** (Stage 38 suite) |
| Failed Tests | 8 | 8 | **0 new regressions** |

### Pre-Existing Failures Unchanged (Non-Stage-38)
1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands`
2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands`
3. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade`
4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands`
5. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands`
6. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` (`nmap` not installed in container)
7. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` (`nmap` not installed in container)
8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade`

**Conclusion:** Stage 38 introduces **zero** regressions across Stages 1–37, universal parameters, Stage 22 topology, database migrations, or existing API/UI routes.
