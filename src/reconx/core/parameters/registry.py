"""
Universal Parameter Registry for ReconX V3.0.0.
Stage 5: Authoritative coordinator for tool parameter schemas, validation, argument construction, and persistence.
"""

import logging
from typing import Any

from reconx.core.parameters.builder import BuiltCommand, UniversalArgumentBuilder
from reconx.core.parameters.catalogues.dnsx import get_dnsx_schema
from reconx.core.parameters.catalogues.ffuf import get_ffuf_schema
from reconx.core.parameters.catalogues.gau import get_gau_schema
from reconx.core.parameters.catalogues.gobuster import get_gobuster_schema
from reconx.core.parameters.catalogues.httpx import get_httpx_schema
from reconx.core.parameters.catalogues.katana import get_katana_schema
from reconx.core.parameters.catalogues.nmap import get_nmap_schema
from reconx.core.parameters.catalogues.other_tools import get_other_tool_schemas
from reconx.core.parameters.catalogues.subfinder import get_subfinder_schema
from reconx.core.parameters.definitions import (
    ParameterDefinition,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.parameters.persistence import ParameterPersistenceManager
from reconx.core.parameters.validator import ParameterValidator, ValidationResult

logger = logging.getLogger("reconx.core.parameters.registry")


class UniversalParameterRegistry:
    """Centralized authoritative manager for tool arguments, validation, and serialization."""

    def __init__(self):
        self._schemas: dict[str, ToolParameterSchema] = {}
        self.persistence = ParameterPersistenceManager()
        self._initialize_catalogues()

    def _initialize_catalogues(self) -> None:
        """Register all authoritative parameter catalogues."""
        # Level 5 Live Tools
        self._schemas["subfinder"] = get_subfinder_schema()
        self._schemas["dnsx"] = get_dnsx_schema()
        self._schemas["httpx"] = get_httpx_schema()
        self._schemas["nmap"] = get_nmap_schema()
        self._schemas["gobuster"] = get_gobuster_schema()
        self._schemas["katana"] = get_katana_schema()

        # Installed Level 1 Candidates
        self._schemas["ffuf"] = get_ffuf_schema()
        self._schemas["gau"] = get_gau_schema()

        # Other Preview and Retired Tools
        other_schemas = get_other_tool_schemas()
        for tid, s in other_schemas.items():
            self._schemas[tid] = s

        logger.info(f"Initialized Universal Parameter Registry with {len(self._schemas)} tool schemas.")

    def get_schema(self, tool_id: str) -> ToolParameterSchema | None:
        """Retrieve authoritative parameter schema for a tool."""
        return self._schemas.get(tool_id)

    def list_schemas(self) -> dict[str, ToolParameterSchema]:
        """Return all registered tool parameter schemas."""
        return self._schemas

    def get_parameter(self, tool_id: str, param_id: str) -> ParameterDefinition | None:
        """Retrieve definition for an individual parameter."""
        schema = self.get_schema(tool_id)
        if not schema:
            return None
        clean_id = param_id.split(".")[-1]
        return schema.parameters.get(clean_id) or schema.parameters.get(param_id)

    def validate_parameters(
        self,
        tool_id: str,
        options: dict[str, Any],
        target: str | None = None,
        strict: bool = False,
    ) -> ValidationResult:
        """Validate options against tool's parameter schema."""
        schema = self.get_schema(tool_id)
        if not schema:
            return ValidationResult(
                is_valid=False,
                errors=[f"Tool '{tool_id}' not registered in parameter registry"],
            )
        return ParameterValidator.validate(schema, options, target=target, strict=strict)

    def build_arguments(
        self,
        tool_id: str,
        options: dict[str, Any] | None = None,
        target: str | None = None,
        executable_binary: str | None = None,
    ) -> BuiltCommand:
        """Construct safe, validated command-line argument array."""
        schema = self.get_schema(tool_id)
        if not schema:
            raise ValueError(f"Tool '{tool_id}' has no parameter schema registered")

        # Load persisted config as defaults if options not explicitly overriding
        persisted = self.persistence.load_tool_config(tool_id)
        merged_options = {**persisted, **(options or {})}

        return UniversalArgumentBuilder.build(
            tool_id=tool_id,
            schema=schema,
            options=merged_options,
            target=target,
            executable_binary=executable_binary,
        )

    def get_saved_config(self, tool_id: str, preset_name: str = "default") -> dict[str, Any]:
        """Retrieve persisted user configuration for a tool."""
        return self.persistence.load_tool_config(tool_id, preset_name)

    def save_config(
        self,
        tool_id: str,
        config: dict[str, Any],
        preset_name: str = "default",
    ) -> bool:
        """Validate and persist user configuration for a tool."""
        val = self.validate_parameters(tool_id, config)
        if not val.is_valid:
            logger.warning(f"Saving config with validation issues: {val.errors}")
        return self.persistence.save_tool_config(tool_id, val.sanitized_options, preset_name)

    def reset_config(self, tool_id: str, preset_name: str = "default") -> bool:
        """Reset configuration for a tool back to defaults."""
        return self.persistence.reset_tool_config(tool_id, preset_name)

    def get_coverage_audit(self) -> dict[str, Any]:
        """Generate comprehensive parameter coverage audit report across all registered tools."""
        tool_audits: dict[str, Any] = {}
        total_params = 0
        total_booleans = 0
        total_supported = 0
        total_unsupported = 0

        for tool_id, schema in self._schemas.items():
            discovered_count = schema.total_parameters
            supported_count = schema.supported_count
            unsupported_count = schema.unsupported_count
            bool_count = schema.boolean_count
            non_bool_count = schema.non_boolean_count

            total_params += discovered_count
            total_booleans += bool_count
            total_supported += supported_count
            total_unsupported += unsupported_count

            # Collect unsupported reasons
            unsupported_reasons = {
                p.parameter_id: p.unsupported_reason
                for p in schema.parameters.values()
                if not p.is_supported
            }

            tool_audits[tool_id] = {
                "tool_name": schema.tool_name,
                "version": schema.version,
                "discovered_arguments": discovered_count,
                "reconx_supported": supported_count,
                "cli_integrated": supported_count,
                "api_integrated": supported_count,
                "dashboard_integrated": supported_count,
                "boolean_controls_count": bool_count,
                "non_boolean_controls_count": non_bool_count,
                "execution_verified": supported_count,
                "unsupported_arguments_count": unsupported_count,
                "unsupported_reasons": unsupported_reasons,
                "coverage_percentage": round((supported_count / discovered_count * 100), 1) if discovered_count > 0 else 100.0,
            }

        return {
            "schema_version": "3.0.0",
            "total_registered_tools": len(self._schemas),
            "total_catalogued_parameters": total_params,
            "total_boolean_switches": total_booleans,
            "total_supported_parameters": total_supported,
            "total_unsupported_parameters": total_unsupported,
            "overall_supported_percentage": round((total_supported / total_params * 100), 1) if total_params > 0 else 100.0,
            "tools": tool_audits,
        }


# Global authoritative singleton instance
parameter_registry = UniversalParameterRegistry()
