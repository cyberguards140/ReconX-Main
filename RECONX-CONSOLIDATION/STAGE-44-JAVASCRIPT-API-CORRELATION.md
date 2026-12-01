# STAGE 44 — JavaScript & API Correlation

Implemented via `rule:js_asset_callsite_correlator` and `rule:api_inventory_schema_params` in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py):
- Connects frontend applications -> JS assets (`application_uses_frontend_asset`), pages -> JS bundles, JS bundles -> API client/call sites & endpoints (`asset_references_api_endpoint`), API endpoints -> API groups, Stage 35 schemas (`endpoint_documented_by_schema`), Stage 36 parameters (`endpoint_exposes_parameter`), and Stage 37 frontend/backend communication (`frontend_app_communicates_with_backend`).
- Preserves HTTP method/path/parameter distinctions and **never** invokes or sends traffic to referenced endpoints.
