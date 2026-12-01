# ReconX Stage 36 — Parameter Coverage Audit

## 1. End-to-End Parity Verification (Registry ↔ CLI ↔ API ↔ Dashboard V2)

| Surface | Verified Parameter Count | Notes |
|---|---:|---|
| Core Schema (`get_stage36_parameter_schema()`) | 42 (`31` bool, `11` non-bool) | All `42` marked `is_supported=True` |
| `UniversalParameterRegistry` (`get_schema("api_parameters")`) | 42 (`31` bool, `11` non-bool) | Registered lazily alongside `api_schema`; Stage 5 `23` binary tool counts (`272` params / `144` booleans) untouched |
| CLI (`reconx api-parameters build`) | 42 options | Every option mapped into `explicit_overrides`; unprovided options remain `None` (`inherited_default`) |
| REST API (`POST /api/v1/api-parameters/build`) | 42 (`explicit_options` + `profile`) | Feeds `resolve_stage36_config` with complete tri-state provenance returned in `resolved_flags` |
| Dashboard V2 (`TOOL_PARAMETER_CATALOG["api_parameters"]`) | 42 (`31` toggles, `11` controls) | Verified via JSON serialization & HTML parsing in `test_stage36_api_parameters.py` |
