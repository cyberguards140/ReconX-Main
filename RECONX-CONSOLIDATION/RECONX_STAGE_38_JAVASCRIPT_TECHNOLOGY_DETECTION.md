# ReconX Stage 38 — JavaScript Technology Detection

## 1. Multi-Source JavaScript Evidence (`ingestion.py`, Stages 31–33 & 37)

Stage 38 identifies JavaScript frameworks, libraries, bundlers, auth SDKs, and runtime indicators from both stored stage models and local/inline JS text:

1. **Direct Stage Integration:**
   - **Stage 31 (`asset_intelligence_service`)**: Consumes `AssetLibraryIdentification` records (`name`, `version`, `confidence`, `evidence`) and delegates JS text to `ThirdPartyLibraryIdentifier.identify_libraries(...)`.
   - **Stage 32 (`js_discovery_service`)**: Consumes `JsAssetInventoryItem.framework`, `build_tool`, `source_map_url`, and `ManifestAssetReference` (`Vite`, `Webpack`, etc.).
   - **Stage 33 (`js_endpoint_service`)**: Extracts `JsGraphQLReference` -> `GraphQL` and `JsWebSocketReference` -> `WebSocket`.
   - **Stage 37 (`app_comm_service`)**: Ingests `FrontendApiClientRecord.library` (e.g., `axios`, `fetch` clients) -> `JS_LIBRARY` evidence.
2. **Built-In JS Rules (`rules.py`):**
   - `5` `js_banner_regex` rules (`React`, `Vue.js`, `jQuery`, `Lodash`, `Moment.js`) yielding high-confidence `EXPLICIT_DISCLOSED` versions.
   - `5` `js_global_regex` rules (`React`, `Vue.js`, `Redux`, `Sentry`, `New Relic`).
   - `5` `js_module_regex` rules (`Angular`, `Axios`, `Zustand`, `RxJS`, `Firebase Authentication`).
   - `6` `bundle_chunk_regex` rules (`Webpack`, `Vite`, `Rollup`, `esbuild`, `Parcel`, `Turbopack`).
