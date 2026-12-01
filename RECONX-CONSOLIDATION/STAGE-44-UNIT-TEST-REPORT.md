# STAGE 44 — Unit Test Report

Executed via `PATH="/data/home/.venv/bin:$PATH" PYTHONPATH=src /data/home/.venv/bin/pytest tests/unit/test_stage44_correlation.py tests/unit/test_stage44_security_and_scale.py -v -s`:
- **`11 passed, 0 failed, 0 skipped`** in `24.87s` (`task-5091`).
- Covered inside [test_stage44_correlation.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage44_correlation.py):
  - `test_stage44_taxonomy_direction_and_edge_identity` — `67`-type taxonomy validation, distinct edge semantics preservation, deterministic edge IDs.
  - `test_source_independence_prevents_repeat_and_republish_inflation` — 3 CT-log mirror observations collapse to `1` independent origin (`observation_count=3, independent_source_count=1`), advancing to `2` upon live `httpx` corroboration.
  - `test_shared_infrastructure_ownership_guard_and_cdn_origin_block` — `hostname_shares_ip` sets `ownership_implied=False`, CDN IP origin attribution blocked, single-header tech clue capped at `<= 0.48`.
  - `test_cross_source_conflicts_external_intel_and_reversible_resolution` — stale external vs fresh local (`stale_vs_fresh`), CDN multi-IP (`accepted_legitimate_variation`), reversible resolution preserving all conflicting observations.
  - `test_web_js_api_tech_lifecycle_and_views` — Web/JS/API/Stage 35/Stage 37/Tech/Lifecycle pipeline, App View, Cross-App Shared View, Infra View, bounded BFS graph.
  - `test_temporal_history_and_per_rule_error_isolation` — per-rule fault isolation, single-scan missing transition to `not_observed_latest`, restoration (`restored`), snapshot comparison.
  - `test_stage7_and_stage22_bridges` — `correlate_stage22_topology`, `sync_to_stage7_attack_surface`, `search_unified_with_stage44`.
  - `test_parameter_registry_dashboard_parity_and_cli` — `67`-param parity, omitted vs OFF vs ON flags, locked mandatory guards, `reconx correlation profiles/rules`.
