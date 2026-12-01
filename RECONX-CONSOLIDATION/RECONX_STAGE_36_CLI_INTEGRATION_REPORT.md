# ReconX Stage 36 — CLI Integration Report

## 1. Command Group: `reconx api-parameters` (`src/reconx/cli/api_parameters.py`)

Registered on the canonical Typer app in `src/reconx/cli/main.py` as `api-parameters` with hidden aliases `api-params` and `params`.

| Subcommand | Role | Key Options |
|---|---|---|
| `build` | Build parameter intelligence inventory passively | `-t/--target`, `-p/--profile`, `-u/--url`, `--js-file`, `--body-file`, `--stage34-session`, `--stage35-session`, `--stage33-session`, all 31 `--flag/--no-flag` toggles, `--json-out`, `-o/--output` |
| `list` | List sessions or filter canonical parameters | `--session-id/-s`, `--app`, `--host`, `--endpoint`, `-m/--method`, `-l/--location`, `--type`, `--source`, `--sensitivity`, `--requiredness`, `--semantic`, `--name`, `--limit`, `--offset`, `--json-out` |
| `show` | Show session metrics or single parameter provenance | `session_id`, `--param-id`, `--json-out` |
| `query-strings` | Inspect ordered query positions, separators, duplicates & empty flags | `session_id`, `--limit`, `--offset`, `--json-out` |
| `body-props` | Inspect nested body schema tree (`structural_path`, `array_depth`, composition) | `session_id`, `--limit`, `--offset`, `--json-out` |
| `headers-cookies` | Inspect separated headers and cookies (`Secure/HttpOnly/SameSite`, redacted) | `session_id`, `--kind header|cookie`, `--limit`, `--offset`, `--json-out` |
| `graphql` | Inspect static GraphQL variables & field arguments | `session_id`, `--limit`, `--offset`, `--json-out` |
| `correlations` | Inspect cross-source match verdicts & candidate IDs | `session_id`, `--limit`, `--offset`, `--json-out` |
| `conflicts` | List doc-vs-observed conflicts (`--kind`) | `session_id`, `--kind`, `--limit`, `--offset`, `--json-out` |
| `shared` | Inspect cross-endpoint shared parameter catalogue | `session_id`, `--limit`, `--offset`, `--json-out` |
| `diff` | Compare snapshots or sessions (`--by-sessions`) | `baseline_id`, `current_id`, `--by-sessions`, `--json-out` |
| `export` | Export `json`, `markdown`, `html`, or `csv` safely | `session_id`, `-f/--format`, `-o/--output` (path validated via `validate_safe_export_path`) |
| `profiles` | Inspect 5 operating profiles and 42-parameter catalogue | `--json-out` |
| `cancel` | Cancel active Stage 36 session | `session_id` |
