# STAGE 43 — Feature Coverage & Verification Matrix

Honest classification using strictly `PASS`, `PARTIAL`, `FAIL`, `BLOCKED`, `NOT IMPLEMENTED`, or `NOT APPLICABLE`:

| Feature Area | Status | Verification Evidence |
|---|---|---|
| Universal 71-entity identity taxonomy & canonical rules (`43.1.0`) | **`PASS`** | `DedupEntityType` (`71`), `DEFAULT_CANONICAL_RULES` (`10`), `test_stage43_domain_dns_*` & `test_stage43_web_url_*` |
| Type-specific non-fabricating normalizers (Domain/DNS, IPv4/IPv6/CIDR/ASN, Service, URL, API, JS, Tech/Version, Provider, Tool, Evidence) | **`PASS`** | Verified preserving scheme, `:8443`, `GET!=POST`, `80/tcp!=443/tcp!=53/udp`, `5.4!=5.4.0`, IDN punycode, IPv6 compression & token scrubbing |
| Multi-strategy duplicate matching ($O(1)$ exact key/alias, structured, source-aware, content-hash candidate, lexical similarity candidate, conflict guard) | **`PASS`** | `test_stage43_immutable_observations_*` & `test_stage43_similarity_candidate_never_automerge_manual_merge_and_rollback` |
| Non-destructive evidence & provenance preservation (`is_immutable=1`, single-source repeat vs multi-source corroboration) | **`PASS`** | Confirmed across tests (`same_source_repeated` -> `multi_source_corroborated`, raw values untouched) |
| Confirmation-gated manual merge & full reversible rollback | **`PASS`** | `confirm=False` raises `PermissionError` / HTTP `403`; `rollback_decision` restores original entities & observations |
| Cross-stage integration (Stage 7 `UnifiedIngestionPipeline`, `Deduplicator`, `IntelligenceQueryService`, Stage 22 `TopologyIntelligenceService`, `_collect_cross_stage_records`) | **`PASS`** | `181/181` cross-stage tests (`task-4801`) + live DB copy reconciliation (`665` records -> `537` canonical, `0` errors) |
| Checkpointed, resumable, dry-run, cancellable & idempotent reconciliation | **`PASS`** | `test_stage43_historical_reconciliation_*` + benchmark repeat (`36.23 ms`) |
| Parameterized multi-form search & workspace isolation | **`PASS`** | Canonical, original, normalized, alias & source_record_id lookup + SQLi/cross-workspace isolation tests |
| SQLite `p400_34` migration (`15` `dedup_*` tables) & `PRAGMA foreign_keys=ON` cascades | **`PASS`** | Upgrade/downgrade verified, `test_migrations.py`, `test_stage43_sqlite_fk_cascade_under_pragma_on` |
| CLI (`18` subcommands) & Authenticated REST API (`42` OpenAPI paths) | **`PASS`** | Live CLI `profiles`/`--help`, Typer `CliRunner`, FastAPI `TestClient`, HTTP `403` & `nosniff` verified |
| `52`-parameter schema (`38` bool / `14` non-bool), `5` locked guards & OFF/ON execution parity | **`PASS`** | `test_stage43_parameter_registry_52_booleans_precedence_and_execution` (`len(list_schemas()) == 23` intact) |
| Dashboard V2 `#tab-dedup` / `#view-dedup` integration | **`PARTIAL`** | HTML views, 52-param catalog, locked guards & `node --check` (`exit 0`) verified; interactive headless browser click session not run |
| Sanitized multi-format exports (JSON, MD, XSS-escaped HTML, CSV formula-safe) | **`PASS`** | `test_stage43_exports_security_redaction_xss_and_csv` |
