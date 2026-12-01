# STAGE 42 — Implementation Plan & Architecture

**Plan Date:** 2026-11-29  
**Scope Boundary:** **Stage 42 ONLY** (*External Tool Health, Compatibility, Version & Update Intelligence*). Do NOT begin Stage 43. No automatic installation, binary replacement, package upgrading, or PATH mutation.

---

## 1. Architectural Strategy (Extend Without Duplicating)

1. **Preserve Existing Contracts:**
   - Keep `tool_registry.tool_definitions` and `tool_registry.list_tools(include_previews=True)` at `23` binary items so Stage 4/6 tests remain `100%` green.
   - Keep `parameter_registry.list_schemas()` at `23` binary CLI schemas so Stage 5 tests remain `100%` green, registering `"tool_health"` lazily inside `_ensure_subsystem_schemas()`.
2. **Integrate Unified Stage 42 Intelligence Layer (`src/reconx/core/tool_health/`):**
   - Attach cleanly onto existing `ToolRegistry` methods (`discover_executables()`, `get_unified_tool_inventory()`, `evaluate_tool_health_v2()`, `check_parameter_compatibility()`, `check_tool_updates()`).
   - Unify ALL four integration domains into one canonical Stage 42 catalogue (`ToolHealthInventory`):
     1. All **23** binary tools from Stage 4 `ToolRegistry`,
     2. All additional network & fallback tools from Stage 23 (`rustscan`, `zgrab2`, `openssl`, `testssl`, `tlsx`, `native_socket`, `native_service`, `native_banner`, `native_tls`),
     3. Core host & runtime utilities (`python3`, `git`, `curl`, `node`, `alembic`),
     4. All **35** Stage 40 + Stage 41 external intelligence providers (`ExternalProviderRegistry`).
3. **Database Schema & Alembic Migration (`p400_33`):**
   - Create `14` `th_*` tables (`th_sessions`, `th_tool_records`, `th_executable_candidates`, `th_version_observations`, `th_health_dimensions`, `th_health_checks`, `th_compatibility_policies`, `th_capability_states`, `th_dependency_records`, `th_update_advisories`, `th_provider_health`, `th_health_changes`, `th_diagnostic_evidence`, `th_config_settings`) with `PRAGMA foreign_keys=ON` and clean upgrade/downgrade against `p400_32`.
4. **Core Engines & Safety Boundaries:**
   - **Discovery & Resolution (`discovery.py`):** Multi-path discovery across custom path, virtual env, Go bin, `~/.local/bin`, `/usr/local/bin`, `/usr/bin`, Linux/macOS/Windows conventions; detects multiple installed candidates (`CandidateExecutableRecord`), records permissions, symlink target, size/mtime/SHA-256, and enforces explicit path/name verification (rejects relative/shell/untrusted overrides cleanly).
   - **Version & Identity Detection (`versioning.py`):** Per-tool strategy & identity signatures (e.g., verifies ProjectDiscovery `httpx -version` vs Python `httpx` CLI so identity swaps never masquerade as healthy!); reuses Stage 41 `LifecycleVersionEngine` for normalized semver/calver/channel parsing with size-limited redacted evidence.
   - **12-Dimension / 22-State Health Engine (`evaluator.py`):** Separately tracks `installation`, `executable`, `version_detection`, `version_compatibility`, `dependency`, `configuration`, `adapter`, `provider_connectivity`, `authentication`, `execution`, `lifecycle`, and `user_enabled` dimensions cleanly deriving 22 transparent states + explanations.
   - **Safe Functional Checks & Adapter/Parameter Compatibility (`compatibility.py`, `checks.py`):** Runs strictly allowlisted harmless version/help/self-test subprocess arrays (`shell=False`, strict timeout, max byte capture, secret redaction); evaluates adapter version ranges & extends Stage 5 `ParameterValidator.validate(..., installed_tool_version=...)` to detect obsolete/version-gated arguments pre-execution; guards `UniversalExecutionService` cleanly.
   - **Dependencies, Provider Health, Updates & Advisories (`dependencies.py`, `updates.py`, `providers_health.py`, `history.py`):** Audits Python/binary/CA/credential dependencies, Stage 40 provider reachability/auth/quota (without wasting quota), Stage 41 lifecycle context, and official GitHub/PyPI release updates + security advisories cleanly separated from target findings and with **strict manual-only guidance** (explicitly rejecting auto-update calls).
5. **CLI, REST API, Dashboard V2 & Verification:**
   - Parameter schema `"tool_health"` (`48+` typed parameters & booleans, locked safety guards enforcing no auto-updates, no shell interpolation, secret redaction, SSRF allowlists).
   - Extend CLI cleanly (`reconx tool-health` / `tools-health`) + integrate onto existing `reconx tool` (`capability`) cleanly; mount `/api/v1/tool-health/*` & `/api/tool-health/*`; integrate a dedicated **Tool Health & Intelligence** panel in Dashboard V2 (overview KPIs, searchable inventory, detail drawer, functional checks/discovery/compatibility/dependency/update/provider triggers, settings toggles persisted in `localStorage` & backend config).
   - Execute full unit, cross-stage, security, parameter parity, benchmark, migration, and regression suites, and author all **37** `STAGE-42-*.md` reports + `STAGE-42-EVIDENCE.json`.
