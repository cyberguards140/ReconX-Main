# STAGE 44 — CLI Integration (`reconx correlation`)

Implemented in [src/reconx/cli/correlation.py](file:///data/home/Downloads/ReconX/src/reconx/cli/correlation.py) (`299` lines) and registered in [src/reconx/cli/main.py](file:///data/home/Downloads/ReconX/src/reconx/cli/main.py) under primary group `correlation` (with aliases `correlate`, `relationships`).

## Registered Subcommands (`13` Commands)
`cancel`, `conflicts`, `export`, `graph`, `history`, `inspect`, `jobs`, `list`, `overview`, `profiles`, `resolve-conflict`, `rules`, `run`.

All commands support `--workspace`, human-readable Rich output and `--json-out` (secret-scrubbed via `redact_secrets_from_text`), input validation, non-zero exit codes on missing/invalid IDs, and path-validated file exports (`validate_safe_export_path`). Verified directly via `./reconx correlation --help`, `./reconx correlation profiles --json-out`, and `CliRunner` inside `test_parameter_registry_dashboard_parity_and_cli`.
