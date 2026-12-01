# ReconX Stage 35 — Frontend Asset & Application Page Linkage Report

## 1. Cross-Stage Frontend Provenance Harvesting

During `gather_cross_stage_intelligence` (`src/reconx/core/api_schema/discovery.py`), Stage 35 collects frontend associations cleanly:
- **Stage 33 (`js_endpoint_service`)**: Associates `JsEndpointReference.source_script_url` (JS bundle URLs) and `referring_page` with normalized operation paths (`frontend_links_by_path`).
- **Stage 30 (`application_structure_service`)**: Links `ApplicationApiReference.source_url` (HTML pages / client chunks referencing API patterns) and `ComponentCategory.DOCUMENTATION` pages.

## 2. Linkage Exposure

When `enable_stage33_asset_linking=True`, linked script and application page URLs attach directly to `CorrelationRecord.frontend_assets` and project into `SchemaGraphAdapter` as `FRONTEND_ASSET -> API_OPERATION` edges. Disabling `enable_stage33_asset_linking=False` cleanly omits asset edges while retaining core Stage 34 correlation.
