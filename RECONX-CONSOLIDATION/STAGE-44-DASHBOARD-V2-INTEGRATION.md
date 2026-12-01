# STAGE 44 — Dashboard V2 Integration

Integrated cleanly into [src/reconx/dashboard/reconx-dashboard-v2.html](file:///data/home/Downloads/ReconX/src/reconx/dashboard/reconx-dashboard-v2.html) (`7,506` lines) without redesigning navigation or perturbing existing tabs (`switchRTab` preserves all existing tabs + adds `#tab-correlation` & `#view-correlation`).

## Integrated Views & Controls (`#stage44CorrelationSection`)
- **Correlation Overview KPIs:** Live database-backed metrics from `/api/v1/correlation/overview`.
- **Execution & Export Controls:** Profile selector (`5` profiles), target/entity/app focus input, Preview Candidates (`dry_run=true`), Run Correlation, Cancel Job, Refresh, and JSON/Markdown/HTML/CSV export.
- **Relationship Explorer:** Live client/backend filter controls (search, rel_type, epistemic class, min confidence, conflicts-only) and interactive **Inspect** detail drawer (`stage44InspectRelationship`) showing confidence breakdown math, supporting observations, independent origins, and historical transitions.
- **Interactive Bounded Graph:** Bounded neighborhood expansion (`max_depth=2, max_nodes=80, max_edges=160`), node target expansion buttons, and edge inspection without unbounded payload dumps.
- **Application, Infrastructure & Cross-App Views:** Live data views plus explicit shared-infrastructure non-ownership warning banner.
- **Conflicts & History Tabs:** Live conflict review with reversible resolution controls (`Accept Variation`, `Mark Resolved`) preserving original observations, plus temporal event & job tables.
- **Rules & Config Drawer:** Displays all 13 registered rule statuses plus full `renderToolDrawer('correlation', true)` (`67` parameters, `46` boolean toggles, `5` locked `MANDATORY_GUARDS`).

Verified structurally (`node --check` exit `0`, parameter catalog JSON equality, `test_dashboard_v2_parameter_matrix_and_dom_invariance` & `test_dashboard_file_integrity_and_security_controls`). Interactive browser DOM click session marked `PARTIAL` (no headless Playwright click run executed).
