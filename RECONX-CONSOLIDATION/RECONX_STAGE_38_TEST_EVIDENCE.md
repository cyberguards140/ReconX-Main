# ReconX Stage 38 — Test Evidence Report

## 1. Executed Test Suites & Observed Results

### 1.1 Stage 38 Unit, Integration, CLI, API, Dashboard, Security & Scale Suite (`task-3018`)
```bash
/data/home/.venv/bin/pytest tests/unit/test_stage38_tech_intel.py tests/unit/test_stage38_security_and_scale.py -v -s
```
**Result:** **`11 passed, 2 warnings in 8.43s`** (`0` failed, `0` skipped)
1. `test_stage38_parameter_schema_profiles_tristate_and_guards` — verified `63` params (`41` bool, `22` non-bool), `5` profiles, all `37` configurable booleans ON/OFF + `4` mandatory guards enforced ON.
2. `test_stage38_master_disable_switch_and_taxonomy_coverage` — verified `enable_tech_fingerprinting=False` cleanly halts fingerprinting, `14` active categories detected from offline stack fixtures, alias normalization (`React`), and third-party filtering.
3. `test_stage38_version_policies_dedup_and_conflicts` — verified jQuery `3.6.0` vs `3.7.1` conflict preservation, contradicting origin Server headers (`Nginx` + `Apache HTTP Server`), and `strict_explicit_only` filtering non-explicit external version hints.
4. `test_stage38_multistage_integration_stages_17_to_37` — verified ingestion across Stages 17 (`CertificateDossier`), 19 (`ServiceObservation`), 24 (`HttpResponseObservation`), 31, 32, 33, 34, 35, and 37 plus `TopologyRelationshipType` invariance (`37` fixed members) and bounded graph queries.
5. `test_stage38_false_positives_rules_and_history_diff` — verified offline `rule-test`, enable/disable toggle, sandbox JSON rule import & catalogue version bump (`rule_version_changed=True`), snapshot diffing, and non-destructive FP rejection preserving raw evidence.
6. `test_stage38_cli_api_and_dashboard_integration` — verified CLI `profiles`, `scan`, redacted `-o`, SQLite cross-process session reload across `list`/`apps`/`versions`/`evidence`/`conflicts`/`graph`, unauthenticated `401` API checks, operator CRUD lifecycle, `nosniff` export redaction, non-collision with `/api/v1/intelligence/technologies`, and Dashboard V2 markers.
7. `test_stage38_redos_and_code_injection_rule_safety` — verified nested quantifiers and code markers (`__import__`, `eval`, `<script>`) rejected cleanly.
8. `test_stage38_secret_cookie_xss_csv_traversal_and_fk_cascade` — verified zero secret/cookie leakage across all 4 export formats, HTML XSS escaping, CSV formula neutralization, traversal/null-byte rejections, and SQLite `ON DELETE CASCADE` across child tables under `PRAGMA foreign_keys=ON`.
9–11. `test_stage38_real_scale_benchmarks[small|medium|large]` — measured `159.74 ms`, `286.60 ms`, `612.66 ms` (`11.10 MiB` peak at 1,117 rules).

### 1.2 Cross-Stage & Migration Verification (`task-2935`)
```bash
/data/home/.venv/bin/pytest tests/unit/test_stage5_parameters.py tests/unit/test_stage22_topology.py \
  tests/unit/test_stage24*.py tests/unit/test_stage30_app_structure.py tests/unit/test_stage31_web_assets.py \
  tests/unit/test_stage33_js_endpoints.py tests/unit/test_stage34_api_intelligence.py \
  tests/unit/test_stage35_api_schema.py tests/unit/test_stage36_*.py tests/unit/test_stage37_*.py \
  tests/unit/test_stage38_*.py tests/database/test_migrations.py -q
```
**Result:** **`174 passed, 5 warnings in 73.55s`**

### 1.3 Live CLI, Diagnostic & Alembic Smoke Verification (`task-2935`, `task-3018`)
- `./reconx tech-intel profiles` -> `exit_code=0`, `63 total (41 booleans, 22 non-booleans)`, `5` profiles.
- `./reconx tech-intel rule-test ws.nginx.header --sample "nginx/1.25.4" --json-out` -> `matched=true, extracted_version="1.25.4"`.
- `./reconx doctor` -> `Summary: 28 passed, 0 failed, 18 warnings (Total: 46)`.
- `alembic current` -> `p400_29 (head)`.
- Dashboard V2 `node --check` on extracted inline script -> `OK (352594 bytes)`.
