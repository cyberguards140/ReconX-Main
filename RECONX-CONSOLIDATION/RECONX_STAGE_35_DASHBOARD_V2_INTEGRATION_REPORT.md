# ReconX Stage 35 — Dashboard V2 Integration Report

## 1. Preserved Invariants & Placement

Stage 35 integrates into `src/reconx/dashboard/reconx-dashboard-v2.html` while keeping all TopNav and Right Cockpit layout invariants 100% intact (verified by both `test_stage5_parameters.py` and `test_stage34_api_intelligence.py`):
- Preserved all **7 TopNav tabs**: `recon`, `subdomain`, `fuzzing`, `exposure`, `web`, `cloud`, `topnav-tab-intel`.
- Preserved all **10 Right Cockpit tabs**: `tab-terminal`, `tab-subdomains`, `tab-fuzzing`, `tab-findings`, `tab-graph`, `tab-tech`, `tab-email`, `tab-timeline`, `tab-report`, `tab-history`.
- Preserved `#categoryToolsContainer`, `TOOL_PARAMETER_CATALOG`, `renderToolDrawer`, `toggleToolParam`, `setToolParam`, `resetToolParams`, and `EXECUTABLE_TOOLS`.

## 2. Stage 35 Dashboard Capabilities Added

1. **Tool Card in `categories['web']`**: Added `{ id: 'api_schema', name: 'API Schema Intel (Stage 35)', ... }` with active badge and live `runSingleTool('api_schema')` dispatch.
2. **Authoritative Drawer Catalogue**: Injected full `"api_schema"` schema (`34` parameters, `21` ON/OFF toggles, grouped dropdowns/numbers/path inputs) into `TOOL_PARAMETER_CATALOG`, automatically rendered by `renderToolDrawer`.
3. **Tri-State Explicit Tracking (`state.toolExplicit`)**: `setToolParam` / `toggleToolParam` mark explicit user overrides separately from untouched defaults (`resetToolParams` clears overrides); `buildStage35ExplicitOptions()` submits only explicitly overridden keys alongside selected profile.
4. **Stage 35 Inspection Panel inside `#view-fuzzing` (`#stage35SchemaSection`)**: Provides inline JSON/YAML spec import (`importStage35Inline`), authenticated discovery (`runStage35Discover`), snapshot diffing (`diffLatestStage35Snapshots`), escaped operations/correlation table (`#stage35OpsBody`), and one-click Markdown/HTML/CSV exports (`exportStage35Report`).
