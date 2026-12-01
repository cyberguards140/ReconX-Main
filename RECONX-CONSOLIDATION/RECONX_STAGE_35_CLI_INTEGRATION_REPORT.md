# ReconX Stage 35 — CLI Integration Report

## 1. Command Registration

- Module: `src/reconx/cli/api_schema.py`
- Registered in `src/reconx/cli/main.py` as `api-schema` (plus hidden aliases `schemas`, `openapi-intel`).
- Verified active via `/reconx api-schema profiles` and `CliRunner` in `test_cli_api_schema_commands_and_exports`.

## 2. Subcommands & Exit Behaviour

| Subcommand | Key Options & Filters | Output Modes | Non-Zero Exit Semantics |
|---|---|---|---|
| `discover` | `--target`, `--profile`, `--url`, `--file`, `--stage34-session`, tri-state `--retrieve/--no-retrieve` & 15 boolean flags | Rich Table / `--json-out` / `-o` | `exit 1` on invalid profile/config |
| `import-file` | `FILE_PATH`, `--target`, `--profile`, `--base-dir`, `--validate/--no-validate`, `--redact-secrets/--no-redact-secrets` | Rich summary / `--json-out` | `exit 2` on traversal; `exit 1` on missing/parse bomb |
| `sessions` | `--limit`, `--offset` | Rich Table / `--json-out` | `0` |
| `show` | `SESSION_ID` | Rich Table + Coverage / `--json-out` | `exit 1` when session not found |
| `operations` | `SESSION_ID`, `--method`, `--path`, `--tag`, `--deprecated/--no-deprecated`, `--correlation-status`, `--limit`, `--offset` | Rich Table / `--json-out` | `0` |
| `components` | `SESSION_ID`, `--kind`, `--limit`, `--offset` | Rich Table / `--json-out` | `0` |
| `security-schemes` | `SESSION_ID` | Rich Table / `--json-out` | `0` |
| `refs` | `SESSION_ID`, `--unresolved-only`, `--limit`, `--offset` | Rich Table / `--json-out` | `0` |
| `diff` | `BASELINE_ID`, `CURRENT_ID`, `--by-sessions` | Rich Table / `--json-out` | `exit 1` when snapshot/session absent |
| `export` | `SESSION_ID`, `--format json|markdown|html|csv`, `--output` | Stdout / file | `exit 1` on unknown format or missing session |
| `profiles` | `--json-out` | Rich Table / JSON | `0` |
| `cancel` | `SESSION_ID` | Status confirmation | `exit 1` if inactive |
