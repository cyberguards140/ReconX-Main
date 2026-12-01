# STAGE 41 — CLI Integration (`reconx tech-lifecycle` / `lifecycle` / `eol`)

**Audit Date:** 2026-11-29  
**Source Modules:** [cli/tech_lifecycle.py](file:///data/home/Downloads/ReconX/src/reconx/cli/tech_lifecycle.py) (`507` lines), mounted in [cli/main.py](file:///data/home/Downloads/ReconX/src/reconx/cli/main.py)

---

## 1. Command Namespaces & Subcommands (18 Commands)

Mounted under `./reconx tech-lifecycle` with ergonomic aliases `./reconx lifecycle` and `./reconx eol`:

| Command | Role |
|---|---|
| `profiles` | List all 5 execution profiles & 52-parameter summary (`--json-out`) |
| `catalogue` | Browse/search local vendor & product baseline (`--category`, `--search`, `--json-out`) |
| `product <product_id>` | Detailed product metadata, external bindings & policies |
| `releases <product_id>` | Inspect recorded branch & release history records |
| `import-dataset <path>` | Safely import validated JSON lifecycle datasets locally |
| `providers` | Inspect all 7 Stage 40 registered external lifecycle adapters |
| `refresh` | Explicit opt-in refresh of external lifecycle sources (`--confirm-disclosure`, mock JSON test flag) |
| `refresh-history` | Inspect external refresh execution history |
| `compare-versions <det> <latest>` | Run scheme-aware non-fabricating comparison check |
| `evaluate` | Execute full Stage 41 lifecycle evaluation with all parameter & boolean flags (`--no-graph`, `--as-of-date`, `--detections-json`, `--json-out`, etc.) |
| `sessions` | List persisted evaluation sessions (`--target`) |
| `status <session_id>` | Summary counts, status breakdown & per-tech rows |
| `conflicts <session_id>` | Inspect recorded version, date & status conflicts |
| `unknowns <session_id>` | Inspect missing version / missing policy records explicitly |
| `provenance <session_id>` | Inspect traceable source provenance citations |
| `diff <base_sid> <cur_sid>` | Compare historical snapshots & detect lifecycle deltas |
| `export <session_id>` | Safe export (`json`, `markdown`, `html`, `csv`, `--report-kind`) |
| `cancel <session_id>` | Request graceful session cancellation |

Verified end-to-end via Typer `CliRunner` in `test_stage41_cli_commands_and_json_outputs` and live `./reconx tech-lifecycle --help` / `./reconx eol profiles --json-out`.
