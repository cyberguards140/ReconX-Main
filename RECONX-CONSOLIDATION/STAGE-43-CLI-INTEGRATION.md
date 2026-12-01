# STAGE 43 — CLI Integration (`./reconx dedup`)

**Module:** [cli/dedup.py](file:///data/home/Downloads/ReconX/src/reconx/cli/dedup.py) (`358` lines) mounted in [cli/main.py](file:///data/home/Downloads/ReconX/src/reconx/cli/main.py) as `dedup` (`deduplication`, `identity`).

## All 18 Registered CLI Subcommands

`profiles`, `overview`, `entities`, `inspect`, `observations`, `search`, `normalize`, `ingest`, `candidates`, `preview-merge`, `merge` (requires `--confirm`), `rollback`, `reconcile` (`--dry-run`, `--resume`, `--batch-size`), `jobs`, `cancel`, `conflicts`, `unresolved`, `export` (`json`, `markdown`, `html`, `csv`).

Verified via `./reconx dedup --help`, `./reconx dedup profiles --json-out`, and Typer `CliRunner` in `test_stage43_cli_api_and_dashboard_v2_integration`.
