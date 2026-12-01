# STAGE 45 — CLI Integration

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Typer Subcommands (`reconx evolution`, aliases `evolve`, `changes`)

Registered `16` CLI subcommands in `src/reconx/cli/evolution.py`: `profiles`, `overview`, `snapshots`, `snapshot-detail`, `capture`, `completeness`, `compare`, `changes`, `inspect`, `reverse`, `timeline`, `graph-delta`, `backfill`, `jobs`, `cancel`, `export`. Also added non-breaking Stage 7 bridge `reconx history evolution-bridge BASE COMPARE` in `src/reconx/cli/history.py`. All commands support secret-redacted `--json-out` and `--set KEY=VALUE` parameter overrides.
