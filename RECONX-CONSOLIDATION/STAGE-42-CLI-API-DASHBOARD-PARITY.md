# STAGE 42 — CLI, REST API, Dashboard V2 & Parameter Parity Matrix

| Capability | Engine (`ToolHealthService`) | CLI (`./reconx tool-health`) | REST API (`/api/v1/tool-health`) | Dashboard V2 (`#view-toolhealth`) |
|---|---|---|---|---|
| **Unified 72-Tool Inventory** | `list_catalog()` | `inventory` | `GET /inventory` | `Inventory & Health` sub-tab |
| **Multi-Path Discovery** | `MultiPathExecutableDiscovery` | `discover <tool>` | `GET /tools/{id}/discover` | Candidate table in Detail Drawer |
| **12-Dimension Health Audit** | `run_health_audit_async()` | `check`, `check-all` | `POST /check` | `Check Selected / Profile` button |
| **Dry-Run Plan Only** | `run_health_audit(..., dry_run=True)` | `check --dry-run` | `POST /dry-run` | `Dry-Run Plan` button |
| **Version & Identity Check** | `ToolVersionDetector` | `versions`, `inspect` | `GET /versions`, `GET /tools/{id}` | Version / path columns + Drawer |
| **Adapter & Arg Compatibility** | `CompatibilityEvaluator` | `compatibility`, `check-params` | `GET /compatibility`, `POST /tools/{id}/check-parameters` | `Compatibility` sub-tab |
| **6-Axis Capability Matrix** | `CapabilityMatrixBuilder` | `capabilities` | `GET /capabilities` | `Capabilities` sub-tab |
| **Dependency & CA Audit** | `DependencyHealthAuditor` | `dependencies` | `GET /dependencies` | `Dependencies` sub-tab |
| **Consent Update Guidance** | `UpdateAndAdvisoryIntelligence` | `updates`, `releases` | `GET /updates`, `GET /releases/{id}` | `Updates & Lifecycle` sub-tab + Opt-In button |
| **Provider Health (Stage 40)** | `ProviderHealthInspector` | `providers` | `GET /providers` | `Providers` sub-tab |
| **History & Ambiguity Diff** | `ToolHealthHistoryTracker` | `history` | `GET /sessions`, `POST /diff` | `History & Diff` sub-tab |
| **User Config / Pin Path** | `configure_tool_setting()` | `configure` | `POST /tools/{id}/configure` | Drawer toggle & path input |
| **Auto-Update Block (403)** | `attempt_auto_update()` (`PermissionError`) | Not exposed / guidance only | `POST /auto-update` (`403`) | Manual-Only Banner + locked guards |
| **Redacted Export (4 Formats)** | `ToolHealthExporter` | `export` | `GET /sessions/{id}/export` | `Export JSON/MD/HTML/CSV` buttons |
| **52-Parameter Schema** | `TOOL_HEALTH_PARAMETERS` | All audit options | `/profiles` & `/check` body | `TOOL_PARAMETER_CATALOG['tool_health']` (`52`) |
