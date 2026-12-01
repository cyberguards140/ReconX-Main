# STAGE 43 — Known Limitations & Honest Verification Boundaries

In strict compliance with Stage 43 honesty rules:

1. **Interactive Headless Browser Execution Not Run (`PARTIAL` on DOM Event Replay):**
   - Dashboard V2 `#tab-dedup`, `#view-dedup`, `stage43DedupSection`, and `TOOL_PARAMETER_CATALOG['deduplication']` were verified structurally in HTML and syntactically via `node --check` (`exit 0`), not under a live headless browser click session.
2. **Legacy Historical Stages Ingested via Cross-Stage Collector (`assets`, `api_endpoints`, `js_inventory_assets`, `tech_intel_detections`, `ext_intel_records`, `th_tool_records`):**
   - Notice `Stage 7` `UnifiedIngestionPipeline.ingest_single` routes live new ingestion into Stage 43 when configured (`dedup_service_override` / runtime wiring), while earlier historical rows in non-Stage-7 stage tables are reconciled cleanly on-demand via `run_reconciliation(profile="full_ecosystem_reconcile")` (`665` real DB copy records verified in `task-4815`), rather than rewriting all 35 legacy writers or blocking startup.
3. **Host-Specific Pre-Existing Test Failures Outside Stage 43 Remain Separately Documented:**
   - Pre-existing repository/container assertions (e.g., host missing `nmap` binary, legacy crawl/JS CLI option tests, stepwise `downgrade -1` assertions) remain documented cleanly in the Regression Test Report without modifying legacy assertions.
