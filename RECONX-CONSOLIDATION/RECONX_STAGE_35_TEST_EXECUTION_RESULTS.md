# ReconX Stage 35 — Test Execution Results

All test commands below were executed on `/data/home/Downloads/ReconX` using `/data/home/.venv/bin/pytest` after all Stage 35 source, migration, CLI, REST API, and Dashboard V2 edits were finalized.

## 1. Stage 35 Dedicated Test Suites

**Command:**
```bash
/data/home/.venv/bin/pytest tests/unit/test_stage35_api_schema.py tests/unit/test_stage35_security_and_scale.py -v
```
**Result:** **16 passed, 0 failed, 2 warnings in 5.88s** (exit code `0`)

- `tests/unit/test_stage35_api_schema.py`: `10/10 PASSED`
  - `test_supported_formats_and_exact_version_preservation` PASSED
  - `test_json_schema_draft_detection_and_internal_ref_resolution` PASSED
  - `test_validation_catches_duplicates_missing_fields_and_partial_specs` PASSED
  - `test_cross_stage_correlation_ambiguity_coverage_and_graph` PASSED
  - `test_historical_snapshot_and_semantic_diff` PASSED
  - `test_tristate_booleans_and_parameter_registry_parity` PASSED
  - `test_passive_by_default_and_controlled_http_retrieval` PASSED
  - `test_cli_api_schema_commands_and_exports` PASSED
  - `test_fastapi_api_schema_routes_auth_and_flows` PASSED
  - `test_dashboard_v2_stage35_wiring_and_layout_invariance` PASSED
- `tests/unit/test_stage35_security_and_scale.py`: `6/6 PASSED`
  - `test_ssrf_and_dns_rebinding_blocks` PASSED
  - `test_redirect_to_internal_ssrf_blocked` PASSED
  - `test_malicious_yaml_bombs_custom_tags_and_depth_bounds` PASSED
  - `test_path_traversal_and_oversized_import_blocked` PASSED
  - `test_secret_redaction_and_html_xss_escaping` PASSED
  - `test_performance_scale_benchmark` PASSED

## 2. Database Migration & Hardening Verification

- `tests/database/test_migrations.py::test_alembic_migrations_lifecycle`: **1 passed** (within full regression run and isolated migration run — upgrades empty SQLite DB from `base` through all revisions to `p400_26`, downgrades to `base`, re-upgrades to `p400_26`).
- Isolated upgrade/downgrade on copy of `reconx.db` (`p400_25 -> p400_26 -> p400_25 -> p400_26`): **PASSED** (exit code `0`), followed by live upgrade of `reconx.db` to `p400_26 (head)` (`886` tables total).
- `tests/database/test_database_hardening.py` + `tests/unit/test_db_hardening.py`: **4 passed, 2 failed in 109.33s** (exit code `1`). Fresh install (`>=220` tables) and transaction rollback guarantees PASSED (`4/4`); the 2 failures are `test_stepwise_migration_downgrade_and_reupgrade` in both files, which hardcode pre-Stage-18 assertions that `downgrade -1` drops `p400_07` (`scan_configuration_snapshots`) or `p400_08` (`unified_observations`) rather than Stage 35's `p400_26`.

## 3. CLI & Diagnostics Verification

- `/reconx doctor`: **27 passed, 0 failed, 19 warnings (Total: 46)** (exit code `0`).
- `/reconx api-schema profiles`: rendered all 6 profiles and `Registered Parameters: 34 (21 boolean toggles)` (exit code `0`).
- `/reconx parameter show api_schema enable_retrieval`: rendered parameter definition cleanly (exit code `0`).
- `/reconx api-schema import-file /tmp/smoke_openapi.yaml --target smoke.local --json-out`: parsed valid OAS 3.0.3 session `schsess-76d6c13aba33` cleanly (exit code `0`).
