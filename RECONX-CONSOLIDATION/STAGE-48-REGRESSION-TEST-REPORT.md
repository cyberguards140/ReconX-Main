# STAGE 48 — Regression Test Report (After Final Edit)

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Observed Latest Verification Results

- **Stage 48 Dedicated Suite:** `6 passed, 0 failed in 20.51s` (`tests/unit/test_stage48_visual_intel.py`, `tests/unit/test_stage48_security_and_scale.py`)
- **DNS Pin Concurrency + Stage 48 Combined Verification:** `10 passed, 0 failed in 18.03s` (`tests/unit/test_dns_pin_concurrency.py` + `tests/unit/test_stage48_*.py`)
- **Cross-Stage & Migration Suite (uncontended):** `101 passed, 0 failed in 186.84s` (Stages `5`, `37`, `40`, `43`–`48`, `test_remediation_verification.py`, `tests/database/test_migrations.py`)
- **Full Regression Suite:** `1,133 passed, 8 pre-existing failures in 757.30s` (`tests/unit tests/database --ignore=tests/unit/test_stage8_workflows.py`; `0` Stage 48 failures; prior baseline was `1,127 passed, 8 pre-existing failures`)
- **32-Page Scale & Memory Benchmark:** `6671.51 ms` elapsed, `1531.2 KB` peak traced memory (`32` captures, `32` fingerprints, `32` classifications, `2` similarity clusters, `96` correlation/AI records)
- **Live `reconx.db` Copy Verification:** `web_endpoints` (`259` rows) sample (`demo.testfire.net`, `strict_scope_isolation=False`, offline fixtures) produced `captures=4, captured_ok=4, artifacts=4, fingerprints=4, classifications=4, login_portals=1, clusters=1, correlations_ai=9` and Stage 46 graph `visual_intelligence` `8` nodes / `9` edges; default strict policy cleanly blocked 4 loopback URLs (`http://127.0.0.1:9198/...`) as `blocked_ssrf`
- **Alembic Head:** `p400_39 (head)` (`10` `vis_*` tables)
- **Parameter Schema (`visual_intel`):** `66` total parameters (`40` booleans incl. `5` locked guards, `26` non-booleans)
- **Diagnostics & Dashboard JS:** `./reconx doctor` -> `28 passed, 0 failed, 18 warnings (Total: 46)`; `node --check` on `reconx-dashboard-v2.html` (`787,584` chars) -> exit `0`

> **Contention Observation Note:** An earlier contended run (`task-6181`) overlapping `task-6190` saw `tests/unit/test_stage43_security_and_scale.py::test_stage43_real_measured_benchmarks` record `16184.75 ms` against its `< 15000.0 ms` wall-clock assertion. Under both uncontended cross-stage execution (`task-6233`: `101 passed, 0 failed in 186.84s`) and the full regression suite (`task-6207`: `1,133 passed`), that test passed cleanly.

## 2. Documented Pre-Existing Unrelated Failures (8)

No tests were deleted, skipped, or weakened to obtain passes. All 8 failures in `task-6207` pre-existed Stage 48 cleanly:

| # | Test Node | Pre-Existing Observed Failure | Stage 48 Impact |
|---|---|---|---|
| 1 | `tests/unit/test_cli_comprehensive.py::test_cli_crawl_commands` | `SystemExit(2)` (legacy CLI crawl signature) | Unrelated (`0` Stage 48 code involved) |
| 2 | `tests/unit/test_cli_comprehensive.py::test_cli_js_commands` | `AttributeError: 'JsAnalysisSession' object has no attribute 'sourcemaps_discovered'` | Unrelated (`0` Stage 48 code involved) |
| 3 | `tests/unit/test_db_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | `assert 'unified_observations' not in tables` | Unrelated (`0` Stage 48 code involved) |
| 4 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_crawl_commands` | `SystemExit(2)` (legacy CLI crawl signature) | Unrelated (`0` Stage 48 code involved) |
| 5 | `tests/unit/test_reconx_cli_comprehensive.py::test_cli_js_commands` | `AttributeError: 'JsAnalysisSession' object has no attribute 'sourcemaps_discovered'` | Unrelated (`0` Stage 48 code involved) |
| 6 | `tests/unit/test_stage23_parameters.py::TestNetworkToolInventory::test_active_tools_detected_on_host` | `nmap` binary not installed on host | Unrelated (`0` Stage 48 code involved) |
| 7 | `tests/unit/test_tool_registry.py::test_tool_registry_installed_status` | `nmap` binary not installed on host | Unrelated (`0` Stage 48 code involved) |
| 8 | `tests/database/test_database_hardening.py::test_stepwise_migration_downgrade_and_reupgrade` | `assert 'scan_configuration_snapshots' not in tables` | Unrelated (`0` Stage 48 code involved) |
