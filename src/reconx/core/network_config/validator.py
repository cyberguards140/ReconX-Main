"""
ReconX Stage 23 — Advanced Parameter Validation Engine for Network Tools.
Enforces type constraints, port ranges, CIDRs, IP addresses, enums, mutual exclusions,
dependencies, and scope boundaries for network tool execution.
"""

from __future__ import annotations

import ipaddress
import os
import re
from typing import Any, Dict, List, Optional, Set

from reconx.core.network_config.catalogue import (
    NetworkParameterCatalogue,
    network_parameter_catalogue,
)
from reconx.core.network_config.models import (
    NetworkParameterDefinition,
    NetworkParameterValidationResult,
)


class NetworkParameterValidator:
    """Validates network tool options against typed schemas and operational constraints."""

    def __init__(self, catalogue: Optional[NetworkParameterCatalogue] = None) -> None:
        self.catalogue = catalogue or network_parameter_catalogue

    def validate(
        self,
        tool_id: str,
        options: Dict[str, Any],
        target: Optional[str] = None,
        allow_private: bool = False,
    ) -> NetworkParameterValidationResult:
        """Validate an options dictionary for a specific network tool."""
        errors: List[str] = []
        warnings: List[str] = []
        sanitized: Dict[str, Any] = {}
        effective_defaults: Dict[str, Any] = {}

        tool_params = {
            p.parameter_id.split(".")[-1]: p
            for p in self.catalogue.list_parameters_for_tool(tool_id)
        }

        if not tool_params:
            return NetworkParameterValidationResult(
                tool_id=tool_id,
                is_valid=False,
                errors=[f"Tool '{tool_id}' has no registered parameter definitions in catalogue."],
            )

        # 1. Target scope validation if supplied
        if target:
            target_err = self._validate_target_scope(target, allow_private)
            if target_err:
                errors.append(target_err)

        # 2. Check each provided option
        supplied_keys: Set[str] = set()
        for key, val in options.items():
            clean_key = key.split(".")[-1]
            param = tool_params.get(clean_key)
            if not param:
                warnings.append(f"Unknown or uncatalogued parameter '{key}' for tool '{tool_id}'")
                sanitized[key] = val
                continue

            supplied_keys.add(clean_key)

            # Check supported status
            if param.cli_status.value == "EXCLUDED" or param.unsupported_reason:
                errors.append(f"Parameter '{key}' is excluded/unsupported: {param.unsupported_reason or 'Architectural exclusion'}")
                continue

            # Type and constraint validation
            val_err, clean_val = self._validate_type_and_bounds(param, val)
            if val_err:
                errors.append(f"Parameter '{key}': {val_err}")
            else:
                sanitized[clean_key] = clean_val

        # 3. Check conflicts (mutual exclusions)
        for key in supplied_keys:
            param = tool_params.get(key)
            if not param:
                continue
            for conflict_id in param.conflicts:
                conflict_clean = conflict_id.split(".")[-1]
                if conflict_clean in supplied_keys:
                    errors.append(f"Parameter '{key}' conflicts with mutually exclusive parameter '{conflict_clean}'")

        # 4. Check dependencies (required companion options)
        for key in supplied_keys:
            param = tool_params.get(key)
            if not param:
                continue
            for dep_id in param.dependencies:
                dep_clean = dep_id.split(".")[-1]
                if dep_clean not in supplied_keys:
                    errors.append(f"Parameter '{key}' requires accompanying parameter '{dep_clean}'")

        # 5. Populate safe defaults for omitted parameters
        for p_key, param in tool_params.items():
            if p_key not in supplied_keys and param.default is not None:
                effective_defaults[p_key] = param.default

        is_valid = len(errors) == 0
        return NetworkParameterValidationResult(
            tool_id=tool_id,
            is_valid=is_valid,
            sanitized_options=sanitized,
            errors=errors,
            warnings=warnings,
            effective_defaults_applied=effective_defaults,
        )

    def _validate_type_and_bounds(
        self,
        param: NetworkParameterDefinition,
        value: Any,
    ) -> tuple[Optional[str], Any]:
        """Validate single value against parameter constraints."""
        pt = param.param_type

        # Boolean
        if pt == "boolean":
            if not isinstance(value, bool):
                if str(value).lower() in ("true", "1", "yes", "on"):
                    return None, True
                elif str(value).lower() in ("false", "0", "no", "off"):
                    return None, False
                return f"Expected boolean (true/false), got '{value}'", value
            return None, value

        # Integer
        if pt == "integer":
            try:
                iv = int(value)
            except (ValueError, TypeError):
                return f"Expected integer, got '{value}'", value
            if param.min_value is not None and iv < param.min_value:
                return f"Value {iv} is below minimum {param.min_value}", value
            if param.max_value is not None and iv > param.max_value:
                return f"Value {iv} exceeds maximum {param.max_value}", value
            return None, iv

        # Enum / Allowed values
        if pt == "enum" or param.allowed_values:
            sv = str(value).strip()
            if param.allowed_values and sv not in param.allowed_values:
                return f"Value '{sv}' not in allowed values: {', '.join(param.allowed_values)}", value
            return None, sv

        # Port lists & ranges
        if pt == "port_list":
            s_val = str(value).strip()
            err = self._validate_port_specification(s_val)
            if err:
                return err, value
            return None, s_val

        # Integer List
        if pt == "integer_list":
            if isinstance(value, list):
                try:
                    return None, [int(x) for x in value]
                except (ValueError, TypeError):
                    return "All items in integer list must be integers", value
            elif isinstance(value, str):
                try:
                    return None, [int(x.strip()) for x in value.split(",") if x.strip()]
                except (ValueError, TypeError):
                    return "All items in comma-separated list must be integers", value

        # File path
        if pt == "file_path":
            path_str = str(value).strip()
            if path_str and not os.path.exists(path_str):
                return f"Referenced file does not exist: '{path_str}'", value
            return None, path_str

        # Duration
        if pt == "duration":
            d_str = str(value).strip()
            if not re.match(r"^\d+(ms|s|m|h)?$", d_str):
                return f"Invalid duration format '{d_str}' (e.g. 500ms, 10s, 5m)", value
            return None, d_str

        # Default string/generic
        return None, value

    def _validate_port_specification(self, port_str: str) -> Optional[str]:
        """Validate port range string (e.g. 80, 443, 1-1024, U:53,T:80)."""
        tokens = port_str.replace(" ", "").split(",")
        for token in tokens:
            if not token:
                continue
            # Strip protocol prefix e.g. T:80 or U:53
            sub_tok = token
            if ":" in sub_tok:
                sub_tok = sub_tok.split(":")[-1]

            if "-" in sub_tok:
                parts = sub_tok.split("-")
                if len(parts) != 2:
                    return f"Invalid port range '{token}'"
                try:
                    p1, p2 = int(parts[0]), int(parts[1])
                    if not (1 <= p1 <= 65535 and 1 <= p2 <= 65535 and p1 <= p2):
                        return f"Port range '{token}' out of range (1-65535)"
                except ValueError:
                    return f"Invalid numeric ports in range '{token}'"
            else:
                try:
                    p = int(sub_tok)
                    if not (1 <= p <= 65535):
                        return f"Port {p} out of valid range (1-65535)"
                except ValueError:
                    return f"Invalid port integer '{token}'"
        return None

    def _validate_target_scope(self, target: str, allow_private: bool) -> Optional[str]:
        """Verify target IP / hostname against authorization boundary."""
        clean = target.strip()
        # Check if target is an IP address
        try:
            ip = ipaddress.ip_address(clean)
            if not allow_private and (ip.is_private or ip.is_loopback or ip.is_link_local):
                return f"Target IP '{clean}' is a private/loopback address and requires explicit --allow-private authorization."
        except ValueError:
            # Check CIDR
            try:
                net = ipaddress.ip_network(clean, strict=False)
                if not allow_private and (net.is_private or net.is_loopback):
                    return f"Target network '{clean}' contains private address space and requires explicit --allow-private authorization."
            except ValueError:
                # Target is domain/hostname
                if not allow_private and clean.lower() in ("localhost", "127.0.0.1", "::1", "localhost.localdomain"):
                    return f"Target '{clean}' is a loopback domain and requires explicit --allow-private authorization."
        return None


# Global singleton instance
network_parameter_validator = NetworkParameterValidator()
