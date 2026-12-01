# STAGE 42 — Version-Specific Parameter Validation

**Implementation:** [validator.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/validator.py) & [compatibility.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/compatibility.py)

---

## 1. Stage 5 `ParameterValidator` Extension

`ParameterDefinition` in Stage 5 already carries optional `min_tool_version` and `max_tool_version` metadata fields. Stage 42 activates enforcement across both `ParameterValidator.validate(...)` and `CompatibilityEvaluator.check_parameters_for_version(...)`:

```python
ParameterValidator.validate(
    schema,
    raw_params,
    installed_tool_version: str | None = None,
)
```

When `installed_tool_version` is supplied:
1. Numeric tuples extracted via Stage 41 `LifecycleVersionEngine.parse_version(...)` compare installed major/minor/patch cleanly against `min_tool_version` (`requires version >= X`) and `max_tool_version` (`unsupported above version Y`).
2. Violations reject validation deterministically (`res_old.is_valid is False`), verified in `test_stage42_compatibility_version_specific_parameters_and_execution_gate`.
3. `CompatibilityEvaluator.check_parameters_for_version(...)` also audits unknown arguments (`unknown_argument`), retired/deprecated flags (`deprecated_arg`), and changed-semantics flags (`changed_arg`).

---

## 2. CLI & REST Endpoints for Parameter Compatibility Checks

- **CLI:** `./reconx tool-health check-params <tool_id> [--version X] [--opt k=v]`
- **REST API:** `POST /api/v1/tool-health/tools/{tool_id}/check-parameters`
- **Service Bridge:** `tool_registry.check_parameter_compatibility(tool_id, options, installed_version=...)`
