# STAGE 44 — Graph & Historical Test Report

Verified in `test_temporal_history_and_per_rule_error_isolation`, `test_stage7_and_stage22_bridges`, `test_web_js_api_tech_lifecycle_and_views`, and `test_scale_latency_and_tracemalloc_benchmarks`:
- **Bounded Traversal:** Depth clamped `1..5`, node/edge limits respected (`nodes_count <= 80`, `edges_count <= 150` in `62.61 ms` peak `3,151.9 KB`).
- **Stage 22 & Stage 7 Projection:** Typed Stage 44 relationships projected cleanly onto Stage 22 `TopologyNode`/`TopologyEdge` primitives and Stage 7 `AttackSurfaceNode`/`AttackSurfaceEdge`.
- **Distinct Edge Semantics & Tool Segregation:** Distinct edge types preserved cleanly (`hostname_resolves_to_ip` vs `domain_uses_cdn`), while `tool_has_health_observation` (`is_tool_ecosystem = True`) remains excluded from target topology graphs by default.
- **Temporal Lifecycle:** Verified `newly_discovered` -> `no_longer_observed` (`not_observed_latest`, zero destructive deletes on absent scan) -> `restored` -> snapshot diff generation.
