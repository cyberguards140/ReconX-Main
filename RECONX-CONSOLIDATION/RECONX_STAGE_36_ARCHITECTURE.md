# ReconX Stage 36 — Architecture

## 1. Intelligence Pipeline

```text
[Stage 34 API Endpoints] ──┐
[Stage 35 OpenAPI/Swagger]─┤
[Stage 33 JS AST & GraphQL]┼─▶ StageParameterIngestor ──▶ ParameterCorrelator ──▶ ParameterSession
[Stage 25/30 Crawl & Forms]┤      │     │     │     │            │    │    │           │
[Stage 27 Historical URLs] ┤      ▼     ▼     ▼     ▼            ▼    ▼    ▼           ├──▶ ParameterGraphAdapter (Stage 22)
[Stage 24 HTTP Resp & HDR] ┘     QS   Body   HC   GQL       Conflicts Shared Ambiguity ├──▶ ParameterHistoryTracker (SHA-256)
[Manual URLs / JS / Body]                                                             ├──▶ ApiParameterRepository (SQLite 13 tbl)
                                                                                      └──▶ ParameterExporter (JSON/MD/HTML/CSV)
```

## 2. Core Architectural Principles

1. **Strict Reconnaissance Boundary**: Stage 36 operates passively over collected reconnaissance artifacts and optional local URL/JS/JSON/XML samples. It never submits HTML forms, fuzzes inputs, replays API requests, or sends GraphQL introspection queries.
2. **Evidence & Certainty Separation**: Documented schema requiredness (`explicitly_required`, `explicitly_optional`, `required_by_inheritance`) is kept distinct from inferred/unknown runtime certainty (`inferred_required`, `unknown`).
3. **Mandatory Non-Overridable Safeguards**: Redaction flags (`redact_query_values`, `redact_header_values`, `redact_cookie_values`, `redact_example_values`, `redact_body_examples`) are always forced `True` inside `resolve_stage36_config` before any storage, API response, log, or export.
4. **Cross-Application & Boundary Isolation**: Parameters merge strictly within `(host, normalized_endpoint_path, method, location, normalized_or_original_name, structural_path)` and `_matches_target` refuses cross-application bleed across sibling or parent targets.
5. **Ambiguity Preservation**: Multiple structural candidates under the same `(host, endpoint_path, name)` trigger `AMBIGUOUS_MATCH`, `LOCATION_CONFLICT`, `METHOD_CONFLICT`, or `TYPE_CONFLICT` instead of silent lossy consolidation.
6. **Temporal Neutrality**: Disappearance of an observed parameter is recorded as `no_longer_observed` (or `removed_from_current_evidence` if documented) without claiming server-side deletion.
