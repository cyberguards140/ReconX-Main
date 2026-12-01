# ReconX Stage 37 — Test Evidence

## 1. Stage 37 Dedicated Suites (`tests/unit/test_stage37_*.py`)
Command: `/data/home/.venv/bin/pytest tests/unit/test_stage37_*.py -v -s`  
Result: **`10 passed, 2 warnings in 6.76s`**

| Test Case | Coverage Verified | Result |
|---|---|---|
| `test_stage37_parameter_catalogue_and_tristate_config` | `23` Stage 5 invariance + `53`/`34`/`19` Stage 37 registry + tri-state flags + `4` non-overridable privacy guards | PASSED |
| `test_stage37_master_switch_off_and_cancellation` | `enable_relationship_mapping=False` (`disabled`) + cooperative cancellation (`cancelled`) | PASSED |
| `test_stage37_origin_ports_idn_subdomains_and_matching_paths` | Port isolation (`:443` vs `:8443`), path distinction (`/users` vs `/users/profile`), IDN punycode (`xn--mnchen-3ya.example`) | PASSED |
| `test_stage37_clients_dynamic_refs_specs_params_http_and_unmatched` | Axios `baseURL`, Stage 34 endpoints/groups, Stage 35 spec ops, Stage 36 param flows, Stage 24 HTTP corroboration without overwriting `STATIC_REFERENCE_DISCOVERED`, WebSocket/SSE, Stripe 3P, unmatched/orphans, Stage 22 bounded graph (`37` enums unchanged) | PASSED |
| `test_stage37_history_snapshots_and_diffs` | Deterministic SHA-256 snapshot diffing (`ADDED`, `NO_LONGER_OBSERVED`) + SQLite FK DB persistence | PASSED |
| `test_stage37_cli_api_and_dashboard_parity` | CLI `profiles`/`build`/`apps`/`clients`/`call-sites`/`relationships`/`groups`/`unmatched` + REST `401` auth gate & CRUD/export `nosniff` + Dashboard V2 markers & tabs | PASSED |
| `test_stage37_secret_redaction_xss_csv_and_traversal` | Redaction of JWT, GitHub `ghp_`, Stripe `sk_live_`, query `sid`, custom `admin_pin`; HTML escaping; CSV formula neutralization; path traversal block; DoS caps | PASSED |
| `test_stage37_real_scale_benchmarks[small-50-50]` | `117.39 ms` build, `1.47 ms` bounded graph, `1.35 MiB` peak memory | PASSED |
| `test_stage37_real_scale_benchmarks[medium-300-300]` | `357.98 ms` build, `1.83 ms` bounded graph, `4.59 MiB` peak memory | PASSED |
| `test_stage37_real_scale_benchmarks[large-1200-500]` | `875.79 ms` build, `2.19 ms` bounded graph, `8.36 MiB` peak memory | PASSED |

## 2. Joint Cross-Stage & Migration Verification
Command: `/data/home/.venv/bin/pytest tests/unit/test_stage5_parameters.py tests/unit/test_stage22_topology.py tests/unit/test_stage30_app_structure.py tests/unit/test_stage31_web_assets.py tests/unit/test_stage33_js_endpoints.py tests/unit/test_stage34_api_intelligence.py tests/unit/test_stage35_api_schema.py tests/unit/test_stage36_*.py tests/unit/test_stage37_*.py tests/database/test_migrations.py -q`  
Result: **`136 passed, 5 warnings in 63.23s`**

## 3. CLI & Dashboard Static Checks
- `./reconx doctor`: **`28 passed, 0 failed, 18 warnings (Total: 46)`**
- Dashboard V2 `json.loads` (`26` tools in `TOOL_PARAMETER_CATALOG`) & `node --check`: **`NODE_SYNTAX_OK`**
