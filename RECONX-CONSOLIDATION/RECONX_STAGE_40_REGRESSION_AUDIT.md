# ReconX Stage 40 — Cross-Stage & Repository Regression Audit

---

## 1. Cross-Stage, Migration & Health Run (`task-3744` — Exit Code `0`)
- **Command:**
  `PATH="/data/home/.venv/bin:$PATH" PYTHONPATH=src /data/home/.venv/bin/pytest tests/database/test_migrations.py tests/unit/test_core_modules.py tests/unit/test_zero_coverage_modules.py tests/unit/test_stage5_parameters.py tests/unit/test_stage9_domains.py tests/unit/test_stage10_subdomains.py tests/unit/test_stage14_network.py tests/unit/test_stage17_certificates.py tests/unit/test_stage22_topology.py tests/unit/test_stage27_archive.py tests/unit/test_stage38_tech_intel.py tests/unit/test_stage38_security_and_scale.py tests/unit/test_stage39_infra_intel.py tests/unit/test_stage39_security_and_scale.py tests/unit/test_stage40_external_intel.py tests/unit/test_stage40_security_and_scale.py -q --tb=short`
- **Result:** **`210 passed, 0 failed` (`78.70s`)**
- **`./reconx doctor`:** **`28 passed, 0 failed, 18 warnings (Total: 46)`**
- **`alembic current`:** **`p400_31 (head)`**

---

## 2. Full Repository Unit + Database Regression Run (`task-3748`)
- **Command:** `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q --tb=short`
- **Exclusion Scope:** `tests/unit/test_stage8_workflows.py` excluded identically to Stage 39 baseline.
- **Measured Result:** **`1,057 passed, 8 failed` (`882.62s`)** — compared against Stage 39 baseline (`1,041 passed, 8 failed`), **`+16` new Stage 40 tests passed** and **ZERO new regressions** were introduced.

### Exact 8 Pre-Existing Non-Stage-40 Failures (Unchanged Since Stage 39 Baseline)
1. `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands`
2. `tests/unit/test_cli_comprehensive.py::test_cli_js_commands`
3. `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade`
4. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands`
5. `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands`
6. `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` (`nmap` binary not installed in host container)
7. `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` (`nmap` binary not installed in host container)
8. `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade`
