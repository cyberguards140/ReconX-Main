# ReconX Stage 36 — Dashboard V2 Integration Report

## 1. Unified Single-Dashboard Wiring (`src/reconx/dashboard/reconx-dashboard-v2.html`)

- **Navigation & Tab Invariance Preserved**: All `6+` TopNav `switchTab` targets (`recon`, `subdomain`, `fuzzing`, `exposure`, `web`, `cloud`, `topnav-tab-intel`) and all `10` Right Cockpit tabs (`tab-terminal` through `tab-history`) remain intact without creating a duplicate GUI.
- **Category Card & Parameter Matrix**:
  - `categories['web'].tools` includes `{ id: 'api_parameters', name: 'API Parameter Intel (Stage 36)', ... }` rendered inside `#categoryToolsContainer`.
  - `TOOL_PARAMETER_CATALOG['api_parameters']` holds the serialized 42-parameter / 31-boolean Stage 36 schema, rendering explicit ON/OFF toggles, dropdowns, and numeric bounds automatically via `renderToolDrawer`.
  - `toggleToolParam` includes a UI guard preventing accidental deactivation of the 5 `api_parameters.redact_*` flags while keeping all configurable booleans tri-state tracked via `state.toolExplicit['api_parameters']`.
- **Stage 36 Cockpit Workbench (`#stage36ParamSection`)**:
  - Input drawer (`#stage36InputBox`) accepting manual URLs, JS/GraphQL snippets, and body JSON samples.
  - Sub-tabs (`stage36SwitchTab`): `Inventory` (with row click opening `#stage36DetailDrawer`), `Query Strings`, `Nested Body`, `Headers & Cookies`, `JS & GraphQL`, `Conflicts & Corr`, `Shared Catalogue`, `History Diff`.
  - Multi-facet filters (`#stage36FilterLocation`, `#stage36FilterSensitivity`, `#stage36FilterName`), `Build Parameter Intel`, `Diff Snapshots`, `Cancel`, and `Export MD/HTML/CSV/JSON`.
  - All dynamic HTML table cells pass through `escapeHtml(...)`.
