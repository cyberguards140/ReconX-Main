# STAGE 43 — Data Integrity Test Report

Every core non-destruction & distinction invariant passed verified execution in `test_stage43_deduplication.py` & `test_stage43_security_and_scale.py`:

| Data Integrity Invariant | Test Verification | Observed Result |
|---|---|---|
| Raw observations never physically deleted | `test_stage43_immutable_observations_*`, `merge_and_rollback`, FK checks | `is_immutable=1`; `observation_count=3` preserved with `[o.raw_value for o in obs][0] == "API.TARGET.COM."` |
| Independent sources vs single-source repeat distinguished | `test_stage43_immutable_observations_*` | Same tool twice -> `distinct_source_count=1` (`same_source_repeated`); adding `amass` -> `distinct_source_count=2` (`multi_source_corroborated`) |
| Distinct URLs, schemes, ports, methods, protocols, versions preserved | `test_stage43_domain_dns_*` & `test_stage43_web_url_*` | `http!=https`, `:8443!=:443`, `80/tcp!=443/tcp!=53/udp`, `GET!=POST`, `5.4!=5.4.0`, `v1/app.js!=v2/app.js` all verified separate |
| Unconfirmed manual merges rejected; confirmed merges reversible | `test_stage43_similarity_candidate_never_automerge_manual_merge_and_rollback` | `confirm=False` raises `PermissionError` / HTTP `403`; `rollback_decision()` restores original entities, associations & `split_rollback` log |
| Repeated reconciliation idempotent | `test_stage43_historical_reconciliation_*` & `benchmark` | Repeat 250-record run completes in `36.23 ms` with zero duplicate entities or associations |
| SQLite FK cascade under `PRAGMA foreign_keys=ON` | `test_stage43_sqlite_fk_cascade_under_pragma_on` | Entity & job deletion cascades cleanly (`0` orphan rows across all child tables) |
