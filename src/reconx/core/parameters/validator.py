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

logger = logging.getLogger("reconx.core.parameters.validator")


class ValidationResult(BaseModel):
    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    sanitized_options: dict[str, Any] = Field(default_factory=dict)

    def __iter__(self):
        return iter((self.is_valid, self.sanitized_options, self.errors))


class ParameterValidator:
    """Validates parameter dictionaries against authoritative ToolParameterSchema."""

    @classmethod
    def validate(
        cls,
        schema: ToolParameterSchema,
        options: dict[str, Any],
        target: str | None = None,
        strict: bool = False,
        installed_tool_version: str | None = None,
    ) -> ValidationResult:
        errors: list[str] = []
        warnings: list[str] = []
        sanitized: dict[str, Any] = {}

        # 1. Unknown Parameter Check
        for opt_key in options:
            clean_key = opt_key.split(".")[-1]
            if clean_key not in schema.parameters and opt_key not in schema.parameters:
                msg = f"Unknown parameter '{opt_key}' for tool '{schema.tool_id}'"
                if strict:
                    errors.append(msg)
                else:
                    warnings.append(msg)

        # 2. Iterate Schema Definitions
        for param_id, param_def in schema.parameters.items():
            # Support both short key ('silent') and fully-qualified ('subfinder.silent')
            val = None
            if param_id in options:
                val = options[param_id]
            elif param_def.parameter_id in options:
                val = options[param_def.parameter_id]
            elif param_def.default is not None:
                val = param_def.default

            if val is None:
                if param_def.required:
                    errors.append(f"Required parameter '{param_id}' is missing")
                continue

            # 3. Check Unsupported Status
            if not param_def.is_supported and cls._is_active(val, param_def):
                reason = param_def.unsupported_reason or "Parameter is unsupported in ReconX"
                errors.append(f"Parameter '{param_id}' is unsupported: {reason}")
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
                            errors.append(
                                f"Parameter '{param_id}' requires version >= {param_def.min_tool_version} "
                                f"(installed: {installed_tool_version})"
                            )
                            continue
                    if param_def.max_tool_version:
                        max_t = _ver_tuple(param_def.max_tool_version)
                        if max_t and inst_t[: len(max_t)] > max_t:
                            errors.append(
                                f"Parameter '{param_id}' unsupported above version {param_def.max_tool_version} "
                                f"(installed: {installed_tool_version})"
                            )
                            continue

            # 4. Type Validation and Sanitization
            clean_val, err = cls._validate_type(val, param_def)
            if err:
                errors.append(f"Invalid value for '{param_id}': {err}")
                continue

            sanitized[param_id] = clean_val

        # 5. Handle Mutual Exclusion & Default Dependency Pruning
        explicit_keys = {k.split(".")[-1] for k in options} | set(options.keys())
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
                    errors.append(
                        f"Parameter '{param_def.name}' requires '{dep_name}' ({dep_id}) to be enabled"
                    )

            # Check Conflicts
            for conflict_id in param_def.conflicts:
                conflict_def = schema.parameters.get(conflict_id)
                conflict_val = sanitized.get(conflict_id)
                if conflict_def and cls._is_active(conflict_val, conflict_def):
                    errors.append(
                        f"Parameter '{param_def.name}' conflicts with mutually exclusive parameter '{conflict_def.name}' ({conflict_id})"
                    )

        return ValidationResult(
            is_valid=(len(errors) == 0),
            errors=errors,
            warnings=warnings,
            sanitized_options=sanitized,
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
            s_val = str(val).strip()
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
            s_val = str(val).strip()
            parsed = urlparse(s_val)
            if not parsed.scheme or not parsed.netloc:
                return None, f"Invalid URL format: '{s_val}'"
            if parsed.scheme not in ("http", "https", "socks5", "socks4"):
                return None, f"Unsupported URL scheme '{parsed.scheme}'"
            return s_val, None

        # Path / File / Directory
        if p.param_type in (ParameterType.FILE, ParameterType.DIRECTORY):
            s_val = str(val).strip()
            # Guard against path traversal characters like \0
            if "\0" in s_val:
                return None, "Null bytes prohibited in path"
            return s_val, None

        # General String
        s_val = str(val).strip()
        if p.pattern:
            if not re.match(p.pattern, s_val):
                return None, f"Value does not match required pattern: {p.pattern}"
        return s_val, None
