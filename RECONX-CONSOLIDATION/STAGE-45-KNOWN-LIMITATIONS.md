# STAGE 45 — Known Limitations

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Explicitly Documented Boundaries

1. Interactive headless browser click/render execution of `#stage45HistorySection` was not executed in a live browser DOM (`PARTIAL`; verified structurally and syntax-checked with `node --check`).
2. Stage 7 historical snapshots lack full Stage 40/42 tool availability context, so bridged Stage 7 diffs are automatically qualified as `PARTIAL` with compatibility warnings.
3. Pre-existing `test_cli_crawl_commands`, `test_cli_js_commands`, host-binary checks (`test_stage23_parameters.py`, `test_tool_registry.py`), and `test_stepwise_migration_downgrade_and_reupgrade` (hardcoding `scan_configuration_snapshots`) remain failing outside Stage 45.
