# STAGE 42 — Harmless Functional Health Check Catalogue

**Implementation:** [checks.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/checks.py)

---

## 1. Strict Safe-Diagnostic Design Principle

Stage 42 functional checks **never launch scans, never connect to target assets, and never alter local state**. Every subprocess check uses `shell=False` and `validate_diagnostic_args(...)` restricted strictly to the read-only allowlist in [security.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/security.py):
`--version`, `-version`, `-v`, `-V`, `version`, `--help`, `-h`, `-help`, `help`, `status`, `check`, `verify`, `--json`, `-json`, `-s`, `--silent`.

---

## 2. Check Categories Executed per Tool Type (`184` Checks Observed on Live Host)

| Tool Type | Check Category | Operation / Args | Expected Result |
|---|---|---|---|
| `external_binary` / `python_cli` / `supporting_utility` | `harmless_cli_diagnostic` | `entry.diagnostic_args` (e.g., `["--version"]`, `["version"]`) bounded by `timeout_seconds` & `max_output_bytes` | Exit `0` (or non-empty valid CLI help output for tools such as `testssl`), redacted stdout/stderr digest |
| Any tool with `parameter_registry_id` | `parameter_registry` | Resolves schema in Stage 5 `parameter_registry.get_schema(...)` | Non-empty parameter schema verified cleanly |
| `external_binary` with adapter | `adapter_contract` | Verifies `entry.adapter_implemented` & `entry.adapter_id` | Adapter registered in Stage 4/6 execution catalog |
| `native_builtin` | `python_builtin_module` | Imports core Stage 23 Python standard modules (`socket`, `ssl`) | Module import & attribute check passes without subprocesses |
| `external_provider` | `provider_registry_metadata` | Checks registration & quota record in Stage 40 registry/quota manager | Provider metadata valid & quota record initialized |

All checks record exact millisecond latency (`duration_ms`), exit status, boolean pass/fail, and SHA-256 redacted `DiagnosticEvidenceRecord` pointers in `th_health_checks` & `th_diagnostic_evidence`.
