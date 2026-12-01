# STAGE 44 — Cross-Source Correlation Overview

Implemented in [service.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/service.py) (`CorrelationService._collect_cross_stage_facts`).

Stage 44 safely introspects live SQLite schemas across Stage 7 (`assets`, `asset_relationships`, `attack_surface_nodes`, `attack_surface_edges`), Stage 24–25 (`web_origins`, `web_endpoints`), Stages 34–37 (`api_schema_correlations`, `api_param_records`, `app_comm_relationships`), Stage 38 (`tech_intel_detections`), Stage 39 (`infra_intel_asn_ip`), Stage 40 (`ext_intel_records`), Stage 42 (`th_tool_records`), and Stage 43 (`dedup_canonical_entities`), correlating records cleanly into typed, attributable relationships without inventing facts when upstream tables hold 0 rows.
