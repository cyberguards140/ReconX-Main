# ReconX Stage 38 — Build Tool and Bundler Intelligence

## 1. Implementation (`ingestion.py`, `rules.py`, Stage 32 Reuse)

Controlled via `tech_intel.enable_build_tool_detection` (`--detect-bundlers / --no-detect-bundlers`):

- **Stage 32 Integration (`js_discovery_service`)**: Ingests `JsAssetInventoryItem.build_tool` (`BuildToolType`) and `ManifestAssetReference` (`Vite`, `Webpack`, etc.) cleanly onto `TechScopeLevel.ASSET`.
- **Direct Static Signatures (`6` `bundle_chunk_regex` rules)**:
  - **Webpack**: `webpackChunk`, `__webpack_require__`, `webpackJsonp` (`bld.webpack.js`, weight `0.92`)
  - **Vite**: `/@vite/client`, `__vite_is_modern_browser`, `import.meta.env` (`bld.vite.js`, weight `0.92`)
  - **Rollup**, **esbuild** (`__toESM`, `__commonJS`), **Parcel** (`parcelRequire*`), **Turbopack** (`__TURBOPACK__`).
