# STAGE 43 — Unit Test Report

**Suites:** [test_stage43_deduplication.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage43_deduplication.py) (`9` tests) & [test_stage43_security_and_scale.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage43_security_and_scale.py) (`3` tests)  
**Latest Execution (`task-4796`):** `12 passed, 0 failed in 19.27s`

| # | Test Function | Coverage Focus | Status |
|---:|---|---|---|
| 1 | `test_stage43_domain_dns_and_network_normalization` | Root vs subdomain, IDN punycode, DNS RRTYPE/rdata, IPv4/IPv6/CIDR/ASN, invalid input, port/protocol | `PASSED` |
| 2 | `test_stage43_web_url_api_js_tech_tool_provider_normalizers` | Default port vs `:8443`, `http!=https`, token scrubbing, SPA `#/...`, ambiguous scheme-less, `GET!=POST`, version separation, provider namespace | `PASSED` |
| 3 | `test_stage43_immutable_observations_cross_source_corroboration_and_conflicts` | Single-source repeat vs multi-source corroboration, JS content-hash candidate correlation without URL collapse | `PASSED` |
| 4 | `test_stage43_similarity_candidate_never_automerge_manual_merge_and_rollback` | Similarity hold, unconfirmed merge `PermissionError`, deterministic preview, confirmed merge + full `rollback_decision` recovery | `PASSED` |
| 5 | `test_stage43_historical_reconciliation_dry_run_checkpoint_resume_cancel_idempotency` | Dry-run zero mutation, checkpointed batches, unresolved failed norm preservation, idempotent repeat, job cancel | `PASSED` |
| 6 | `test_stage43_stage7_pipeline_stage22_graph_and_unified_search_integration` | `Deduplicator`, async Stage 7 `UnifiedIngestionPipeline`, multi-form search, Stage 22 graph distinct edge preservation | `PASSED` |
| 7 | `test_stage43_parameter_registry_52_booleans_precedence_and_execution` | `52` params (`38` bool / `14` non-bool), `5` locked guards, `auto_associate_exact=False` execution effect | `PASSED` |
| 8 | `test_stage43_cli_api_and_dashboard_v2_integration` | CLI `CliRunner`, FastAPI `TestClient` (`403` on unconfirmed merge, `nosniff`), Dashboard HTML + `node --check` | `PASSED` |
| 9 | `test_stage43_exports_security_redaction_xss_and_csv` | Secret scrubbing + `&lt;script&gt;` + `'`-prefixed CSV formula across JSON/MD/HTML/CSV | `PASSED` |
| 10 | `test_stage43_workspace_isolation_no_cross_tenant_merge_or_injection` | Cross-workspace key/merge isolation + SQL injection resilience | `PASSED` |
| 11 | `test_stage43_sqlite_fk_cascade_under_pragma_on` | `PRAGMA foreign_keys=ON` child cleanup across `dedup_identity_aliases`, candidates, graph refs, checkpoints, errors | `PASSED` |
| 12 | `test_stage43_real_measured_benchmarks` | 250-record batch (`8,359.74ms`), idempotent repeat (`36.23ms`), 100x search (`823.58ms`), export (`203.79ms`) | `PASSED` |
