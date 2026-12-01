# STAGE 41 — Unit Test Report

**Execution Command:** `PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage41_tech_lifecycle.py tests/unit/test_stage41_security_and_scale.py -v -s`  
**Observed Result (Task `task-3989`):** **`14 passed, 2 warnings in 6.89s`** (`0 failed, 0 skipped`)

---

## 1. Test Inventory (`14/14` Passing Tests)

| # | Test File | Test Function | Outcome | Verified Scope |
|---|---|---|---|---|
| 1 | `test_stage41_tech_lifecycle.py` | `test_stage41_taxonomy_and_product_non_conflation` | `PASSED` | 18 taxonomy categories, `nginx`!=`openresty`, `mysql`!=`mariadb`, aliases |
| 2 | `test_stage41_tech_lifecycle.py` | `test_stage41_version_normalization_and_non_fabrication` | `PASSED` | SemVer, `5.4` (`patch=None`), major-only, CalVer, OpenSSH p-release, `-rc2+build.99` |
| 3 | `test_stage41_tech_lifecycle.py` | `test_stage41_version_comparison_scheme_aware` | `PASSED` | Partial/range/unparseable safe comparison semantics |
| 4 | `test_stage41_tech_lifecycle.py` | `test_stage41_lifecycle_rules_dates_conflicts_and_non_vuln` | `PASSED` | Dynamic Node 20 date eval, unknown non-guessing, conflict preservation, `not_assessed_by_lifecycle_stage` |
| 5 | `test_stage41_tech_lifecycle.py` | `test_stage41_freshness_ttl_enforcement` | `PASSED` | Fresh vs expired policy TTL fallback under strict mode |
| 6 | `test_stage41_tech_lifecycle.py` | `test_stage41_stage38_39_20_integration_and_graph` | `PASSED` | Live Stage 38 + Stage 39 + Stage 20 ingestion + Stage 22 topology graph |
| 7 | `test_stage41_tech_lifecycle.py` | `test_stage41_all_7_external_lifecycle_adapters_and_consent_gate` | `PASSED` | Consent blocking (0 HTTP calls) + all 7 adapters via mock HTTP transport |
| 8 | `test_stage41_tech_lifecycle.py` | `test_stage41_historical_diff_and_non_removal_distinction` | `PASSED` | Snapshot diff + `not_observed_in_later_scan` != removed |
| 9 | `test_stage41_tech_lifecycle.py` | `test_stage41_complete_52_parameter_parity_booleans_and_guards` | `PASSED` | All 52 params, 38 booleans, 5 guards, Dashboard catalog parity |
| 10 | `test_stage41_tech_lifecycle.py` | `test_stage41_cli_commands_and_json_outputs` | `PASSED` | CLI `profiles`, `catalogue`, `evaluate`, `export` |
| 11 | `test_stage41_tech_lifecycle.py` | `test_stage41_rest_api_auth_routes_and_dashboard_v2` | `PASSED` | Auth 401/200, API evaluate/timeline/export + Dashboard V2 + `node --check` |
| 12 | `test_stage41_security_and_scale.py` | `test_stage41_dataset_injection_ssrf_xss_csv_traversal_and_redaction` | `PASSED` | Script/eval rejection, SSRF, XSS, CSV injection, path traversal, redaction |
| 13 | `test_stage41_security_and_scale.py` | `test_stage41_sqlite_fk_cascade_under_pragma_on` | `PASSED` | `PRAGMA foreign_keys=ON` atomic cascade delete across `tl_*` |
| 14 | `test_stage41_security_and_scale.py` | `test_stage41_real_measured_scale_and_memory_benchmarks` | `PASSED` | 4 measured `perf_counter` + `tracemalloc` benchmarks |

## 2. Issues Found & Fixed During Initial Test Runs

1. `version_engine.py`: Extracted `+build.99` before Stage 20 `-rc2` slice so `3.14.0-rc2+build.99` preserves `build_or_revision="build.99"`.
2. `evaluator.py`: Checked `Maintenance LTS` terminology ahead of `security_support_end` so Node 20 on `2026-01-15` resolves accurately to `maintenance_only`, and fixed `lst[0].detail.original_version` attribute name inside conflict recording.
3. `api/routes/tech_lifecycle.py`: Fixed `explicit_options=` -> `explicit_overrides=` on `/dry-run` and `/evaluate`.
4. `test_stage41_tech_lifecycle.py`: Updated test fixtures (`HttpStatusClass.SUCCESS`, required `HttpResponseObservation` fields, `execution_id` on `ServiceVersionObservation`).
