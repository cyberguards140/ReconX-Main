# ReconX Stage 37 — Dashboard Integration Report

**File Modified:** `src/reconx/dashboard/reconx-dashboard-v2.html`  
**UI & JS Validation:** Validated cleanly via `json.loads` (`TOOL_PARAMETER_CATALOG`: `26` tools) and `node --check` (`NODE_SYNTAX_OK`).

## 1. Integrated UI Components
1. **Tool Card (`categories['web'].tools`)**: Added `App Comm Mapping (Stage 37)` (`app_communication`) marked `active` and wired `runSingleTool('app_communication')` to `runStage37Build()`.
2. **Parameter Matrix (`TOOL_PARAMETER_CATALOG["app_communication"]`)**: Renders all `53` Stage 37 parameters and `34` boolean toggles, plus live CLI preview generation (`getToolPreview('app_communication')`).
3. **Mandatory Privacy Lock (`toggleToolParam`)**: `MANDATORY_GUARDS` locks `app_communication.redact_secrets`, `app_communication.redact_dashboard_previews`, `app_communication.redact_exports`, and `app_communication.safe_source_excerpts` ON with user toast alerts.
4. **Communication Intelligence Panel (`#stage37CommSection` inside `#view-fuzzing`)**:
   - Sub-tabs: `Overview`, `Apps & Groups`, `Pages & Assets`, `Clients & Calls`, `Relationships`, `Param Flows`, `Unmatched & Orphans`, `Third-Party`, `History Diff`.
   - Filters: Scope (`First-Party Only` / `Third-Party Only`), `HTTP Method`, `Service Category`, `Match Class`, free-text search.
   - Detail Drawer (`inspectStage37Relationship`): Safe `escapeHtml` rendering of supporting/conflicting provenance and rules.
   - Graph Integration: **Open Graph View** switches cleanly to `#tab-graph` and reloads `#attackSurfaceCanvas` without duplicating the Stage 22/V2 graph canvas.
5. **Layout Invariance**: All existing top navigation tabs (`recon`, `subdomain`, `fuzzing`, `exposure`, `web`, `cloud`) and right cockpit tabs remain unchanged.
