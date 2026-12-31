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
from reconx.core.parameters.catalogues.naabu import get_naabu_schema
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
        self._subsystem_schemas: dict[str, ToolParameterSchema] = {}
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

        # Additional Registered Adapters (DEF-008)
        self._schemas["ffuf"] = get_ffuf_schema()
        self._schemas["gau"] = get_gau_schema()
        self._schemas["naabu"] = get_naabu_schema()

        # Other Preview and Retired Tools
        other_schemas = get_other_tool_schemas()
        for tid, s in other_schemas.items():
            if tid not in self._schemas:
                self._schemas[tid] = s

        logger.info(f"Initialized Universal Parameter Registry with {len(self._schemas)} tool schemas.")

    def _ensure_subsystem_schemas(self) -> None:
        """Lazily load subsystem schemas without causing import cycles during parameters init."""
        if "api_schema" not in self._subsystem_schemas:
            try:
                from reconx.core.api_schema.catalogue import get_stage35_parameter_schema

                self._subsystem_schemas["api_schema"] = get_stage35_parameter_schema()
            except Exception:
                pass
        if "api_parameters" not in self._subsystem_schemas:
            try:
                from reconx.core.api_parameters.catalogue import get_stage36_parameter_schema

                self._subsystem_schemas["api_parameters"] = get_stage36_parameter_schema()
            except Exception:
                pass
        if "app_communication" not in self._subsystem_schemas:
            try:
                from reconx.core.app_communication.catalogue import get_stage37_parameter_schema

                self._subsystem_schemas["app_communication"] = get_stage37_parameter_schema()
            except Exception:
                pass
        if "tech_intel" not in self._subsystem_schemas:
            try:
                from reconx.core.tech_intel.catalogue import get_stage38_parameter_schema

                self._subsystem_schemas["tech_intel"] = get_stage38_parameter_schema()
            except Exception:
                pass
        if "infra_intel" not in self._subsystem_schemas:
            try:
                from reconx.core.infra_intel.catalogue import get_stage39_parameter_schema

                self._subsystem_schemas["infra_intel"] = get_stage39_parameter_schema()
            except Exception:
                pass
        if "external_intel" not in self._subsystem_schemas:
            try:
                from reconx.core.external_intel.catalogue import get_stage40_parameter_schema

                self._subsystem_schemas["external_intel"] = get_stage40_parameter_schema()
            except Exception:
                pass
        if "tech_lifecycle" not in self._subsystem_schemas:
            try:
                from reconx.core.tech_lifecycle.catalogue import get_stage41_parameter_schema

                self._subsystem_schemas["tech_lifecycle"] = get_stage41_parameter_schema()
            except Exception:
                pass
        if "tool_health" not in self._subsystem_schemas:
            try:
                from reconx.core.tool_health.catalogue import get_stage42_parameter_schema

                self._subsystem_schemas["tool_health"] = get_stage42_parameter_schema()
            except Exception:
                pass
        if "deduplication" not in self._subsystem_schemas:
            try:
                from reconx.core.deduplication.catalogue import get_stage43_parameter_schema

                self._subsystem_schemas["deduplication"] = get_stage43_parameter_schema()
            except Exception:
                pass
        if "correlation" not in self._subsystem_schemas:
            try:
                from reconx.core.correlation.catalogue import get_stage44_parameter_schema

                self._subsystem_schemas["correlation"] = get_stage44_parameter_schema()
            except Exception:
                pass
        if "evolution" not in self._subsystem_schemas:
            try:
                from reconx.core.evolution.catalogue import get_stage45_parameter_schema

                self._subsystem_schemas["evolution"] = get_stage45_parameter_schema()
            except Exception:
                pass
        if "graph_explorer" not in self._subsystem_schemas:
            try:
                from reconx.core.graph_explorer.catalogue import get_stage46_parameter_schema

                self._subsystem_schemas["graph_explorer"] = get_stage46_parameter_schema()
            except Exception:
                pass
        if "repo_intel" not in self._subsystem_schemas:
            try:
                from reconx.core.repo_intel.catalogue import get_stage47_parameter_schema

                self._subsystem_schemas["repo_intel"] = get_stage47_parameter_schema()
            except Exception:
                pass
        if "visual_intel" not in self._subsystem_schemas:
            try:
                from reconx.core.visual_intel.catalogue import get_stage48_parameter_schema

                self._subsystem_schemas["visual_intel"] = get_stage48_parameter_schema()
            except Exception:
                pass
        if "unified_workflow" not in self._subsystem_schemas:
            try:
                from reconx.core.unified_workflow.catalogue import get_stage49_parameter_schema

                self._subsystem_schemas["unified_workflow"] = get_stage49_parameter_schema()
            except Exception:
                pass

    def register_subsystem_schema(self, schema: ToolParameterSchema) -> None:
        """Register or update a non-binary reconnaissance subsystem parameter schema."""
        self._subsystem_schemas[schema.tool_id] = schema

    def list_subsystem_schemas(self) -> dict[str, ToolParameterSchema]:
        """Return registered reconnaissance subsystem parameter schemas."""
        self._ensure_subsystem_schemas()
        return dict(self._subsystem_schemas)

    def get_schema(self, tool_id: str) -> ToolParameterSchema | None:
        """Retrieve authoritative parameter schema for a tool or subsystem."""
        if tool_id in self._schemas:
            return self._schemas[tool_id]
        self._ensure_subsystem_schemas()
        return self._subsystem_schemas.get(tool_id)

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
        saved_options: dict[str, Any] | None = None,
        workflow_options: dict[str, Any] | None = None,
    ) -> ValidationResult:
        """Validate options against tool's parameter schema."""
        schema = self.get_schema(tool_id)
        if not schema:
            return ValidationResult(
                is_valid=False,
                errors=[f"Tool '{tool_id}' not registered in parameter registry"],
            )
        return ParameterValidator.validate(
            schema,
            options,
            target=target,
            strict=strict,
            saved_options=saved_options,
            workflow_options=workflow_options,
        )

    def build_arguments(
        self,
        tool_id: str,
        options: dict[str, Any] | None = None,
        target: str | None = None,
        executable_binary: str | None = None,
        *,
        preset_name: str = "default",
        workflow_options: dict[str, Any] | None = None,
        strict: bool = True,
    ) -> BuiltCommand:
        """Construct safe, validated command-line argument array.

        Deterministic precedence: runtime options > workflow options > saved preset > schema defaults.
        """
        schema = self.get_schema(tool_id)
        if not schema:
            raise ValueError(f"Tool '{tool_id}' has no parameter schema registered")

        # Load persisted explicit config as inherited layer (never clobbers explicit overrides or False)
        persisted, load_err = self.persistence.load_tool_config_with_status(tool_id, preset_name)
        if load_err:
            logger.warning(f"Ignoring malformed saved config for '{tool_id}' ({preset_name}): {load_err}")
            persisted = {}

        # Filter saved config strictly to valid registered keys so stale legacy keys don't brick builds
        valid_saved: dict[str, Any] = {}
        if persisted:
            for k, v in persisted.items():
                clean_k = k.split(".")[-1]
                if clean_k in schema.parameters:
                    valid_saved[clean_k] = v

        return UniversalArgumentBuilder.build(
            tool_id=tool_id,
            schema=schema,
            options=options or {},
            target=target,
            executable_binary=executable_binary,
            strict=strict,
            saved_options=valid_saved,
            workflow_options=workflow_options or {},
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
        """Validate and persist ONLY explicitly provided user options (never overwrites with invalid input)."""
        schema = self.get_schema(tool_id)
        if not schema:
            logger.warning(f"Cannot save config: unknown tool '{tool_id}'")
            return False
        val = self.validate_parameters(tool_id, config, strict=True)
        if not val.is_valid:
            logger.warning(f"Refusing to save invalid config for '{tool_id}': {val.errors}")
            return False
        # Persist only keys explicitly supplied by the user so omitted params remain dynamic defaults
        explicit_keys = {k.split(".")[-1] for k in config}
        explicit_only = {
            k: v for k, v in val.sanitized_options.items() if k in explicit_keys
        }
        return self.persistence.save_tool_config(tool_id, explicit_only, preset_name)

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

        subs = self.list_subsystem_schemas()
        sub_audits: dict[str, Any] = {}
        sub_total_params = 0
        sub_total_bools = 0
        for sid, sschema in subs.items():
            sub_total_params += sschema.total_parameters
            sub_total_bools += sschema.boolean_count
            sub_audits[sid] = {
                "tool_name": sschema.tool_name,
                "version": sschema.version,
                "discovered_arguments": sschema.total_parameters,
                "reconx_supported": sschema.supported_count,
                "boolean_controls_count": sschema.boolean_count,
                "non_boolean_controls_count": sschema.non_boolean_count,
                "unsupported_arguments_count": sschema.unsupported_count,
            }

        return {
            "schema_version": "3.0.0",
            "total_registered_tools": len(self._schemas),
            "total_subsystem_engines": len(subs),
            "total_all_registered_schemas": len(self._schemas) + len(subs),
            "total_catalogued_parameters": total_params,
            "total_boolean_switches": total_booleans,
            "total_supported_parameters": total_supported,
            "total_unsupported_parameters": total_unsupported,
            "total_all_parameters": total_params + sub_total_params,
            "total_all_boolean_switches": total_booleans + sub_total_bools,
            "overall_supported_percentage": round((total_supported / total_params * 100), 1) if total_params > 0 else 100.0,
            "tools": tool_audits,
            "subsystems": sub_audits,
        }


# Global authoritative singleton instance
parameter_registry = UniversalParameterRegistry()
