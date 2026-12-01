# STAGE 47 — Regression Test Report

**Stage:** Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis  
**Date:** 2026-11-29  

---

## 1. Stage 47 Dedicated Suite (`tests/unit/test_stage47_*.py`)

- **Command:** `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage47_repo_intel.py tests/unit/test_stage47_security_and_scale.py -v -s`
- **Result:** **`7 passed, 0 failed in 9.61s`**
  1. `test_multi_platform_url_normalization_and_fork_preservation` — PASSED
  2. `test_all_18_manifest_and_lockfile_formats_plus_ecosystem_isolation` — PASSED
  3. `test_discovery_classifier_enrichment_correlation_history_and_stage46_graph` — PASSED
  4. `test_secret_redaction_no_plaintext_storage_and_false_positive_filter` — PASSED
  5. `test_ssrf_xxe_traversal_and_export_injection_defenses` — PASSED
  6. `test_parameter_precedence_guards_cli_api_rbac_and_dashboard_parity` — PASSED
  7. `test_scale_and_memory_benchmark_60_repos_large_manifests` — PASSED

## 2. Cross-Stage & Migration Verification Suite

- **Command:** `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage5_parameters.py tests/unit/test_stage37_app_communication.py tests/unit/test_stage40_external_intel.py tests/unit/test_stage43_deduplication.py tests/unit/test_stage44_correlation.py tests/unit/test_stage45_evolution.py tests/unit/test_stage46_graph_explorer.py tests/unit/test_stage46_security_and_scale.py tests/unit/test_stage47_repo_intel.py tests/unit/test_stage47_security_and_scale.py tests/unit/test_remediation_verification.py tests/database/test_migrations.py -q`
- **Result:** **`78 passed, 0 failed in 100.78s`**

## 3. Full Regression Suite Baseline vs Stage 47

- **Command:** `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py -q`
- **Prior Stage 46 Baseline (`STAGE-46-FINAL-CERTIFICATION.md`):** `1,120 passed, 8 pre-existing failures`
- **Stage 47 Full Regression Result:** **`1127 passed, 8 failed in 678.16s`** (`0` Stage 47 failures; identical 8 pre-existing unrelated failures: `test_cli_crawl_commands` x2, `test_cli_js_commands` x2, `test_stepwise_migration_downgrade_and_reupgrade` x2, `test_active_tools_detected_on_host`, `test_tool_registry_installed_status`).

## 4. Environment, Diagnostics & Syntax Checks

- **`./reconx doctor` (with `.venv/bin` on PATH):** **`28 passed, 0 failed, 18 warnings (Total: 46)`**
- **`alembic current`:** **`p400_38 (head)`** (`10` `repo_*` tables; copy-DB upgrade/downgrade/re-upgrade verified cleanly)
- **`node --check` on extracted Dashboard V2 `<script>` JS:** **exit `0`**
- **Live `reconx.db` Copy Verification:** `RepoIntelService.run_analysis` classified `46` passive endpoint/asset records with `0` errors.
