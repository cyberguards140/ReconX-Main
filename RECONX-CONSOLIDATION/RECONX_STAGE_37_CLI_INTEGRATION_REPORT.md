# ReconX Stage 37 — CLI Integration Report

**Module:** `src/reconx/cli/app_communication.py` (`667` lines)  
**Entrypoint Mounting (`src/reconx/cli/main.py`):** `reconx app-communication` (hidden aliases: `app-comm`, `comm-map`)

## 1. Registered Commands (`17`)
`build`, `sessions`, `apps`, `pages`, `assets`, `clients`, `call-sites`, `relationships`, `endpoint-apps`, `groups`, `third-party`, `unmatched`, `orphans`, `flows`, `diff`, `export`, `profiles`, `cancel` *(total: `18` subcommands)*.

## 2. Tri-State Options & Safety
- Every boolean control exposes `--<flag>/--no-<flag>` defaulting to `None` so omitted flags inherit from `--profile`.
- `--no-redact-secrets`, `--no-redact-dashboard`, `--no-redact-exports`, and `--no-safe-excerpts` parse without CLI crash and trigger `resolve_stage37_config` enforcement notices while keeping redaction ON.
- `--output/-o` passes paths through `validate_safe_export_path()` before writing to disk.

## 3. Verified Live Execution
- `./reconx app-communication --help` printed all 18 commands cleanly.
- `./reconx app-comm profiles` rendered all 5 profiles and reported `Registered Parameters: 53 (34 boolean toggles, 19 non-boolean)`.
- Automated `CliRunner` test verified `profiles`, `build` with `--no-redact-secrets` redacting `cli_secret_xyz` in Markdown export, and `apps`, `clients`, `call-sites`, `relationships`, `groups`, and `unmatched` JSON outputs (`exit_code == 0`).
