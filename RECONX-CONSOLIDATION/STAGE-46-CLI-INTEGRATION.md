# STAGE 46 — CLI Integration

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Typer Subcommands (`reconx graph`, aliases `graph-explorer`, `viz`)

Registered `15` subcommands in `src/reconx/cli/graph_explorer.py`: `profiles`, `overview`, `stats`, `query`, `search`, `inspect-node`, `inspect-edge`, `neighbors`, `paths`, `history`, `views`, `save-view`, `annotate`, `validate`, `export`, plus `reconx topology explorer-bridge` in `src/reconx/cli/topology.py`. All commands verified in pytest `CliRunner`.
