"""
Parameter Validation and Cross-Field Constraint Engine for ReconX V3.0.0.
Stage 5: Type enforcement, scope checking, range limits, dependency and conflict resolution.
"""

import logging
import os
import re
from typing import Any
from urllib.parse import urlparse
from pydantic import BaseModel, Field

from reconx.core.parameters.definitions import (
    ParameterDefinition,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.parameters.path_policy import (
    is_output_path_param,
    validate_input_path,
    validate_output_path,
)

logger = logging.getLogger("reconx.core.parameters.validator")


class ValidationResult(BaseModel):
    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    sanitized_options: dict[str, Any] = Field(default_factory=dict)
    parameter_origins: dict[str, str] = Field(default_factory=dict)
    error_details: list[dict[str, Any]] = Field(default_factory=list)

    def __iter__(self):
        return iter((self.is_valid, self.sanitized_options, self.errors))


class ParameterValidator:
    """Validates parameter dictionaries against authoritative ToolParameterSchema."""

    @classmethod
    def _record_error(
        cls,
        errors: list[str],
        error_details: list[dict[str, Any]],
        *,
        tool_id: str,
        parameter: str,
        supplied_value: Any,
        expected: str,
        reason: str,
    ) -> None:
        errors.append(
            f"[{tool_id}.{parameter}] {reason} (supplied={supplied_value!r}, expected={expected})"
        )
        error_details.append(
            {
                "tool": tool_id,
                "parameter": parameter,
                "supplied_value": supplied_value,
                "expected": expected,
                "reason": reason,
            }
        )

    @classmethod
    def validate(
        cls,
        schema: ToolParameterSchema,
        options: dict[str, Any],
        target: str | None = None,
        strict: bool = False,
        installed_tool_version: str | None = None,
        saved_options: dict[str, Any] | None = None,
        workflow_options: dict[str, Any] | None = None,
    ) -> ValidationResult:
        errors: list[str] = []
        error_details: list[dict[str, Any]] = []
        warnings: list[str] = []
        sanitized: dict[str, Any] = {}
        origins: dict[str, str] = {}

        if options is None:
            options = {}
        if not isinstance(options, dict):
            cls._record_error(
                errors,
                error_details,
                tool_id=schema.tool_id,
                parameter="*",
                supplied_value=options,
                expected="dict",
                reason="Options payload must be a JSON object/dictionary",
            )
            return ValidationResult(
                is_valid=False,
                errors=errors,
                error_details=error_details,
            )

        saved_map = saved_options or {}
        workflow_map = workflow_options or {}

        # 1. Unknown Parameter Check across supplied options
        for opt_key, opt_val in options.items():
            clean_key = opt_key.split(".")[-1]
            if clean_key not in schema.parameters and opt_key not in schema.parameters:
                if strict:
                    cls._record_error(
                        errors,
                        error_details,
                        tool_id=schema.tool_id,
                        parameter=opt_key,
                        supplied_value=opt_val,
                        expected=f"registered parameter for '{schema.tool_id}'",
                        reason=f"Unknown parameter '{opt_key}' for tool '{schema.tool_id}'",
                    )
                    origins[clean_key] = "invalid"
                else:
                    warnings.append(f"Unknown parameter '{opt_key}' for tool '{schema.tool_id}'")

        # 2. Iterate Schema Definitions preserving 7 explicit parameter states
        for param_id, param_def in schema.parameters.items():
            val = None
            raw_source = "omitted"
            if param_id in options:
                val = options[param_id]
                raw_source = "explicit"
            elif param_def.parameter_id in options:
                val = options[param_def.parameter_id]
                raw_source = "explicit"
            elif param_id in workflow_map:
                val = workflow_map[param_id]
                raw_source = "workflow"
            elif param_def.parameter_id in workflow_map:
                val = workflow_map[param_def.parameter_id]
                raw_source = "workflow"
            elif param_id in saved_map:
                val = saved_map[param_id]
                raw_source = "inherited"
            elif param_def.parameter_id in saved_map:
                val = saved_map[param_def.parameter_id]
                raw_source = "inherited"
            elif param_def.default is not None:
                val = param_def.default
                raw_source = "default"

            if val is None:
                if raw_source == "explicit":
                    # Explicit null on a non-required parameter means explicitly unset/invalid depending on strictness
                    if param_def.required:
                        origins[param_id] = "invalid"
                        cls._record_error(
                            errors,
                            error_details,
                            tool_id=schema.tool_id,
                            parameter=param_id,
                            supplied_value=None,
                            expected=param_def.param_type.value,
                            reason=f"Required parameter '{param_id}' cannot be null",
                        )
                    else:
                        origins[param_id] = "omitted"
                elif param_def.required:
                    origins[param_id] = "invalid"
                    cls._record_error(
                        errors,
                        error_details,
                        tool_id=schema.tool_id,
                        parameter=param_id,
                        supplied_value=None,
                        expected=param_def.param_type.value,
                        reason=f"Required parameter '{param_id}' is missing",
                    )
                else:
                    origins[param_id] = "omitted"
                continue

            # 3. Check Unsupported Status
            if not param_def.is_supported and cls._is_active(val, param_def):
                reason = param_def.unsupported_reason or "Parameter is unsupported in ReconX"
                origins[param_id] = "unsupported"
                cls._record_error(
                    errors,
                    error_details,
                    tool_id=schema.tool_id,
                    parameter=param_id,
                    supplied_value=val,
                    expected="unsupported",
                    reason=f"Parameter '{param_id}' is unsupported: {reason}",
                )
                continue

            # 3b. Stage 42 Version-Specific Parameter Bounds (when installed_tool_version supplied)
            if installed_tool_version and cls._is_active(val, param_def) and (
                param_def.min_tool_version or param_def.max_tool_version
            ):
                from reconx.core.tool_health.compatibility import _ver_tuple

                inst_t = _ver_tuple(installed_tool_version)
                if inst_t:
                    if param_def.min_tool_version:
                        min_t = _ver_tuple(param_def.min_tool_version)
                        if min_t and inst_t[: len(min_t)] < min_t:
                            origins[param_id] = "unsupported"
                            cls._record_error(
                                errors,
                                error_details,
                                tool_id=schema.tool_id,
                                parameter=param_id,
                                supplied_value=val,
                                expected=f"tool version >= {param_def.min_tool_version}",
                                reason=(
                                    f"Parameter '{param_id}' requires version >= {param_def.min_tool_version} "
                                    f"(installed: {installed_tool_version})"
                                ),
                            )
                            continue
                    if param_def.max_tool_version:
                        max_t = _ver_tuple(param_def.max_tool_version)
                        if max_t and inst_t[: len(max_t)] > max_t:
                            origins[param_id] = "unsupported"
                            cls._record_error(
                                errors,
                                error_details,
                                tool_id=schema.tool_id,
                                parameter=param_id,
                                supplied_value=val,
                                expected=f"tool version <= {param_def.max_tool_version}",
                                reason=(
                                    f"Parameter '{param_id}' unsupported above version {param_def.max_tool_version} "
                                    f"(installed: {installed_tool_version})"
                                ),
                            )
                            continue

            # 4. Type Validation and Sanitization
            clean_val, err = cls._validate_type(val, param_def)
            if err:
                origins[param_id] = "invalid"
                expected_desc = (
                    f"enum {param_def.allowed_values}"
                    if (param_def.param_type == ParameterType.ENUM and param_def.allowed_values)
                    else param_def.param_type.value
                )
                cls._record_error(
                    errors,
                    error_details,
                    tool_id=schema.tool_id,
                    parameter=param_id,
                    supplied_value=val,
                    expected=expected_desc,
                    reason=f"Invalid value for '{param_id}': {err}",
                )
                continue

            sanitized[param_id] = clean_val
            # 4b. Policy allowlist for Nmap NSE scripts (DEF-009: pure reconnaissance only)
            if schema.tool_id == "nmap" and param_id == "script" and isinstance(clean_val, str) and clean_val.strip():
                allowed_cats = {"default", "discovery", "safe", "version"}
                prohibited_cats = {"exploit", "vuln", "dos", "intrusive", "brute", "fuzzer", "malware", "external"}
                tokens = [t.strip() for t in clean_val.split(",") if t.strip()]
                bad_tokens: list[str] = []
                for tok in tokens:
                    low = tok.lower()
                    if any(ch in tok for ch in ("/", "\\", "..", ";", "&", "|", "`", "$", "(", ")", " ")):
                        bad_tokens.append(tok)
                    elif low in prohibited_cats or any(p in low for p in ("exploit", "vuln", "brute", "dos", "malware")):
                        bad_tokens.append(tok)
                    elif low not in allowed_cats:
                        bad_tokens.append(tok)
                if bad_tokens:
                    origins[param_id] = "unsupported"
                    sanitized.pop(param_id, None)
                    cls._record_error(
                        errors,
                        error_details,
                        tool_id="nmap",
                        parameter="script",
                        supplied_value=clean_val,
                        expected="comma-separated subset of ['default', 'discovery', 'safe', 'version']",
                        reason=(
                            f"Nmap script selection rejected prohibited or non-allowlisted entries: "
                            f"{', '.join(bad_tokens)}. Only pure-recon categories {sorted(allowed_cats)} are allowed."
                        ),
                    )
                    continue
            if raw_source == "explicit":
                if param_def.param_type == ParameterType.BOOLEAN:
                    origins[param_id] = "explicit_on" if clean_val is True else "explicit_off"
                elif param_def.default is not None and clean_val == param_def.default:
                    origins[param_id] = "explicit_default"
                else:
                    origins[param_id] = "explicit"
            elif raw_source == "workflow":
                origins[param_id] = "workflow"
            elif raw_source == "inherited":
                origins[param_id] = "inherited"
            else:
                origins[param_id] = "omitted"

        # 5. Handle Mutual Exclusion & Default Dependency Pruning
        explicit_keys = (
            {k.split(".")[-1] for k in options}
            | set(options.keys())
            | {k.split(".")[-1] for k in workflow_map}
            | set(workflow_map.keys())
            | {k.split(".")[-1] for k in saved_map}
            | set(saved_map.keys())
        )
        for param_id in list(sanitized.keys()):
            param_def = schema.parameters.get(param_id)
            if not param_def:
                continue

            # If parameter has defaults that require inactive dependencies, prune default
            if param_id not in explicit_keys and param_def.dependencies:
                for dep_id in param_def.dependencies:
                    dep_def = schema.parameters.get(dep_id)
                    dep_val = sanitized.get(dep_id)
                    if not dep_def or not cls._is_active(dep_val, dep_def):
                        sanitized.pop(param_id, None)
                        break

            # Handle conflicts
            if param_id in explicit_keys and cls._is_active(sanitized.get(param_id), param_def):
                all_conflicts = set(param_def.conflicts)
                for other_id, other_def in schema.parameters.items():
                    if param_id in other_def.conflicts:
                        all_conflicts.add(other_id)
                for conflict_id in all_conflicts:
                    if conflict_id in sanitized and conflict_id not in explicit_keys:
                        # Deactivate default value of conflicting parameter in favor of explicit user choice
                        sanitized.pop(conflict_id, None)

        # 6. Cross-Field Dependency & Conflict Checks
        for param_id, val in list(sanitized.items()):
            param_def = schema.parameters.get(param_id)
            if not param_def or not cls._is_active(val, param_def):
                continue

            # Check Dependencies
            for dep_id in param_def.dependencies:
                dep_def = schema.parameters.get(dep_id)
                dep_val = sanitized.get(dep_id)
                if not dep_def or not cls._is_active(dep_val, dep_def):
                    dep_name = dep_def.name if dep_def else dep_id
                    cls._record_error(
                        errors,
                        error_details,
                        tool_id=schema.tool_id,
                        parameter=param_id,
                        supplied_value=val,
                        expected=f"{dep_id}=true",
                        reason=f"Parameter '{param_def.name}' requires '{dep_name}' ({dep_id}) to be enabled",
                    )

            # Check Conflicts
            for conflict_id in param_def.conflicts:
                conflict_def = schema.parameters.get(conflict_id)
                conflict_val = sanitized.get(conflict_id)
                if conflict_def and cls._is_active(conflict_val, conflict_def):
                    cls._record_error(
                        errors,
                        error_details,
                        tool_id=schema.tool_id,
                        parameter=param_id,
                        supplied_value=val,
                        expected=f"mutually exclusive with {conflict_id}",
                        reason=(
                            f"Parameter '{param_def.name}' conflicts with mutually exclusive "
                            f"parameter '{conflict_def.name}' ({conflict_id})"
                        ),
                    )

        return ValidationResult(
            is_valid=(len(errors) == 0),
            errors=errors,
            warnings=warnings,
            sanitized_options=sanitized,
            parameter_origins=origins,
            error_details=error_details,
        )

    @classmethod
    def _is_active(cls, val: Any, param_def: ParameterDefinition) -> bool:
        if param_def.param_type == ParameterType.BOOLEAN:
            return bool(val)
        if val is None:
            return False
        if isinstance(val, (list, dict, str)) and len(val) == 0:
            return False
        return True

    @classmethod
    def _validate_type(cls, val: Any, p: ParameterDefinition) -> tuple[Any, str | None]:
        # Boolean
        if p.param_type == ParameterType.BOOLEAN:
            if isinstance(val, bool):
                return val, None
            if isinstance(val, str):
                s = val.strip().lower()
                if s in ("true", "1", "yes", "on"):
                    return True, None
                if s in ("false", "0", "no", "off"):
                    return False, None
            return False, f"Expected boolean, got '{val}'"

        # Integer
        if p.param_type == ParameterType.INTEGER:
            if isinstance(val, bool):
                return None, f"Expected integer, got boolean '{val}'"
            if isinstance(val, float) and not val.is_integer():
                return None, f"Expected integer, got non-whole decimal '{val}'"
            if isinstance(val, str) and not val.strip():
                return None, "Expected integer, got empty string"
            try:
                num = int(val)
                if p.min_value is not None and num < p.min_value:
                    return None, f"Value {num} is below minimum {p.min_value}"
                if p.max_value is not None and num > p.max_value:
                    return None, f"Value {num} exceeds maximum {p.max_value}"
                return num, None
            except (ValueError, TypeError):
                return None, f"Expected integer, got '{val}'"

        # Decimal
        if p.param_type == ParameterType.DECIMAL:
            if isinstance(val, bool):
                return None, f"Expected numeric decimal, got boolean '{val}'"
            if isinstance(val, str) and not val.strip():
                return None, "Expected numeric decimal, got empty string"
            try:
                num = float(val)
                if p.min_value is not None and num < p.min_value:
                    return None, f"Value {num} is below minimum {p.min_value}"
                if p.max_value is not None and num > p.max_value:
                    return None, f"Value {num} exceeds maximum {p.max_value}"
                return num, None
            except (ValueError, TypeError):
                return None, f"Expected numeric decimal, got '{val}'"

        # Enum
        if p.param_type == ParameterType.ENUM:
            if isinstance(val, bool):
                return None, f"Expected enum string, got boolean '{val}'"
            s_val = str(val).strip()
            if not s_val:
                return None, f"Value cannot be empty; allowed choices: {p.allowed_values}"
            if p.allowed_values and s_val not in p.allowed_values:
                if f"-{s_val}" in p.allowed_values:
                    return f"-{s_val}", None
                return None, f"Value '{s_val}' is not in allowed choices: {p.allowed_values}"
            return s_val, None

        # String List
        if p.param_type in (ParameterType.STRING_LIST, ParameterType.REPEATED_FLAG):
            if isinstance(val, list):
                return [str(item).strip() for item in val if str(item).strip()], None
            if isinstance(val, str):
                items = [x.strip() for x in val.split(",") if x.strip()]
                return items, None
            return None, f"Expected list of strings, got '{val}'"

        # URL
        if p.param_type == ParameterType.URL:
            if not isinstance(val, str):
                return None, f"Expected URL string, got '{val}'"
            s_val = val.strip()
            parsed = urlparse(s_val)
            if not parsed.scheme or not parsed.netloc:
                return None, f"Invalid URL format: '{s_val}'"
            if parsed.scheme not in ("http", "https", "socks5", "socks4"):
                return None, f"Unsupported URL scheme '{parsed.scheme}'"
            return s_val, None

        # Path / File / Directory (EXT-008: safe output roots & sensitive input guard)
        if p.param_type in (ParameterType.FILE, ParameterType.DIRECTORY):
            if not isinstance(val, str):
                return None, f"Expected path string, got '{val}'"
            if is_output_path_param(p.parameter_id):
                return validate_output_path(
                    val,
                    expect_directory=(p.param_type == ParameterType.DIRECTORY),
                )
            return validate_input_path(val)

        # General String
        s_val = str(val).strip()
        if p.pattern:
            if not re.match(p.pattern, s_val):
                return None, f"Value does not match required pattern: {p.pattern}"
        return s_val, None
