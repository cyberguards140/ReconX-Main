# ReconX Stage 38 — CLI Integration Report

## 1. Command Group & Aliases (`src/reconx/cli/tech_intel.py`, `src/reconx/cli/main.py`)
- Canonical command: `reconx tech-intel`
- Hidden aliases: `reconx tech`, `reconx fingerprint`

## 2. Implemented Subcommands (`22`)
`scan`, `sessions`, `list`, `detail`, `apps`, `versions`, `evidence`, `conflicts`, `fp-reject`, `fp-list`, `catalogue`, `rules`, `rule-enable`, `rule-disable`, `rule-import`, `rule-export`, `rule-test`, `graph`, `diff`, `export`, `profiles`, `cancel`.

## 3. Verified Execution Evidence
- `./reconx tech-intel --help` lists all `22` commands (`exit_code = 0`).
- `./reconx tech-intel profiles --json-out` outputs all `5` profiles and `total_parameters: 63` (`exit_code = 0`).
- `test_stage38_cli_api_and_dashboard_integration` verified end-to-end `reconx tech scan` with local HTML + JS fixtures, `--no-redact-secrets` safeguard enforcement into redacted `-o stage38_report.md`, SQLite session reload across evicted in-memory cache (`tech_intel_service._sessions.pop(...)`), and `list`, `apps`, `versions`, `evidence`, `conflicts`, and `graph` JSON outputs (`exit_code = 0`).
