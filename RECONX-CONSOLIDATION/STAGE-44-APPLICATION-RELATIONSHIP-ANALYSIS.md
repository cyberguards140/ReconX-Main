# STAGE 44 — Application Relationship Analysis

Implemented via `CorrelationGraphEngine.build_application_view` in [graph_bridge.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/graph_bridge.py), CLI/API (`/api/v1/correlation/views/application`), and Dashboard V2 (`App View`):
- Organizes correlated intelligence into `domains_and_hostnames`, `origins_and_pages`, `frontend_js_assets`, `api_endpoints_and_schemas`, `backend_communications`, `technologies_and_lifecycle`, `certificates_and_infrastructure`, and `external_dependencies`.
- Computes per-application `epistemic_breakdown` (`directly_observed`, `source_reported`, `derived`, `inferred`, etc.).
- Cross-application shared footprint analysis (`GET /api/v1/correlation/views/cross-application`) identifies shared JS bundles, APIs, technologies, certs and hosting strictly separated from ownership (`ownership_implied = False`).
