# STAGE 42 — CLI Integration (`./reconx tool-health`)

**Module:** [cli/tool_health.py](file:///data/home/Downloads/ReconX/src/reconx/cli/tool_health.py) (`419` lines)  
**Registration:** [cli/main.py](file:///data/home/Downloads/ReconX/src/reconx/cli/main.py) under primary group `tool-health` and aliases `tools-health`, `health-intel`

---

## 1. All 19 Registered CLI Subcommands Verified Live

| Subcommand | Role | Supports `--json-out` |
|---|---|---:|
| `profiles` | List all 5 Stage 42 diagnostic profiles & 52-parameter schema stats | Yes |
| `inventory` | List unified Stage 4/23/40/41 tools, utilities & providers with category/type/search filters | Yes |
| `discover` | Enumerate all executable candidates (`--path-policy` selectable) for one tool | Yes |
| `inspect` | Inspect catalog metadata, persistent settings, latest health, 12 dimensions & advisories | Yes |
| `check` | Run 12-dimension health audit across one `[tool_id]` or entire ecosystem (`--dry-run`, boolean toggles) | Yes |
| `check-all` | Run deep diagnostic audit (`deep_diagnostic_audit`) across all registered items | Yes |
| `versions` | Display detected & normalized tool/runtime versions | Yes |
| `compatibility` | Show tool & adapter compatibility states and flag warnings | Yes |
| `capabilities` | Show 6-axis `tool_supports` vs `adapter_implements` vs `currently_executable` table | Yes |
| `dependencies` | Inspect Python runtime, libraries, CA bundle & wordlist health | Yes |
| `updates` | Consent-gated manual update check (`--confirm-release-lookup` required; never auto-updates) | Yes |
| `releases` | Inspect upstream release feed mapping & manual install/upgrade guidance for one tool | Yes |
| `providers` | Inspect Stage 40/41 provider health, auth state & quotas (`--probe-live` opt-in) | Yes |
| `history` | View recent health sessions or diff `--baseline` vs `--current` | Yes |
| `unsupported` | List `incompatible_version`, `unsupported_version`, & `disabled_by_policy` tools | Yes |
| `configure` | Persist `--path` override, `--enable`/`--disable` toggle, `--custom-paths`, `--interval` | Yes |
| `check-params` | Validate JSON/key=value tool options against version-gated `min_tool_version`/`max_tool_version` | Yes |
| `export` | Export redacted JSON, Markdown, escaped HTML, or CSV report to stdout or safe `--out` path | N/A |
| `cancel` | Cancel an active Stage 42 diagnostic session cleanly | Yes |

Verified live via `./reconx tool-health --help`, `./reconx tool-health profiles`, `./reconx tool-health inspect httpx --json-out`, and Typer `CliRunner` integration tests.
