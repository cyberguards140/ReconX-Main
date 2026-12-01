# STAGE 46 — Known Limitations

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Explicit Boundaries

1. Interactive mouse/wheel/keyboard execution in a live headless Chromium instance against Dashboard V2 `#view-graph` was not run (`PARTIAL`; verified structurally, parametrically, and with `node --check`).
2. Geographic network layout was omitted (`force_directed`, `hierarchical`, `radial`, `tree`, `circular`, `layered` provided) since reliable IP geolocation coordinates are not assumed present.
3. Pre-existing baseline failures (`test_cli_crawl_commands`, `test_cli_js_commands`, host-tool checks, and `test_stepwise_migration_downgrade_and_reupgrade` checking `scan_configuration_snapshots`) remain failing outside Stage 46.
