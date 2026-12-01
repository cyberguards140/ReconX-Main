# ReconX Stage 37 — Configuration Profile Report

## 1. Five Authoritative Profiles (`STAGE37_PROFILES`)
1. `passive_standard`: Default balanced mapping enabling Stages 24–36 correlation, normalized path template matching, grouping, third-party classification, graph projection, and history snapshots.
2. `deep_frontend_correlation`: Maximum static analysis across relative/baseURL resolution, dynamic templates, specs, flows, and CSV/JSON/MD/HTML exports.
3. `strict_origin_and_method`: Enforces `EndpointMatchingPolicy.STRICT_ORIGIN_METHOD_PATH` with `enable_path_template_matching=False` and `include_inferred_edges=False`.
4. `third_party_audit`: Focuses exclusively on external SaaS, payment, analytics, auth, and CDN host classification (`enable_spec_correlation=False`, `enable_relative_url_resolution=False`, `enable_base_url_resolution=False`).
5. `historical_evolution_audit`: Full temporal tracking mode enabling all comparison, provenance, historical edges, and full report outputs.

All 5 profiles lock the 4 mandatory privacy guards (`redact_secrets`, `redact_dashboard_previews`, `redact_exports`, `safe_source_excerpts`) to `True`. Unknown profiles raise `ValueError` in Python/CLI and HTTP `400` in REST API.
