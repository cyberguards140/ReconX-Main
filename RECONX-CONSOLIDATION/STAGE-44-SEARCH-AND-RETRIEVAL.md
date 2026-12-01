# STAGE 44 — Search & Intelligence Retrieval

Implemented in [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/persistence.py) (`CorrelationRepository.search_relationships`) and Stage 7 bridge [query.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/query.py) (`search_unified_with_stage44`):
- Supports parameterized bounded SQL queries with pagination (`limit <= 500`, `offset >= 0`) and filtering by `query`, `relationship_type`, `epistemic_class`, `entity_type`, `source_tool`, `min_confidence`, `max_confidence`, `min_independent_sources`, `has_conflicts`, `since_days`, and `include_tool_ecosystem`.
- Supports all Section 14 relationship-aware retrieval cases (entities by hostname, apps using technology, endpoints referenced by JS asset, shared infra domains, ASN->IP associations, >=2-source corroborated links, conflicting links, time-windowed discoveries, low-confidence review items) without arbitrary SQL/graph execution.
