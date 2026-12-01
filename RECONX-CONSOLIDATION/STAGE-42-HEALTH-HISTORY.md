# STAGE 42 — Longitudinal Health History & Ambiguity-Safe Diffing

**Implementation:** [history.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/history.py) & SQLite table `th_health_changes`

---

## 1. Ambiguity-Safe Health & Config Change Taxonomy (`HealthChangeType`)

`ToolHealthHistoryTracker.diff_sessions(baseline_session, current_session)` compares longitudinal snapshots while **strictly preventing false "uninstalled" conclusions** when an operator intentionally disabled a tool or broke file execute permissions:

| Change Type | Exact Trigger | Why Distinction Matters |
|---|---|---|
| `newly_discovered` | Transition from `missing`/`not_installed` (or omitted in filter) to present binary | Identifies newly installed binaries |
| `no_longer_discoverable` | Binary transitions to `missing` / `not_installed` **while enabled** | Binary removed from `$PATH` or deleted |
| `disabled_by_user` | `overall_health` becomes `disabled_by_user` / `disabled_by_policy` | Binary may still exist on disk (`gobuster 3.6.0` verified cleanly!) — **never labeled uninstalled** |
| `permission_changed` | Transitions to/from `permission_denied` / `not_executable` | Binary exists on disk without `+x` execute permissions (`0o644` verified cleanly!) — **never labeled missing** |
| `version_upgraded` / `version_downgraded` | Semver tuple increases or decreases | Tracks silent binary updates/rollbacks |
| `executable_path_changed` | Resolved `selected_executable_path` changes across `$PATH` / venv | Detects shadow installations or `$PATH` hijacking |
| `became_compatible` / `became_incompatible` / `became_unsupported` | Compatibility window or identity state changes | Flags adapter regression immediately |
| `update_available` / `advisory_discovered` | Upstream version or Stage 41 EOL transitions | Surfaces manual upgrade candidates |
| `provider_auth_lost` / `provider_recovered` / `dependency_missing` / `capability_changed` | Provider auth/rate limit or dependency flips | Isolates credential expiry from code defects |

Verified end-to-end in `test_stage42_history_diff_distinguishes_missing_vs_disabled_vs_permission` (all three states tested cleanly on identical `gobuster` fixture binary).
