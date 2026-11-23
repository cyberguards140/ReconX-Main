"""
ReconX Stage 23 — Unified Network Workflow Controls & Stage Orchestration.
Compiles and coordinates multi-stage network reconnaissance workflows with explicit stage separation,
tool dependency ordering, fallback resolution, concurrency budgeting, and dry-run planning.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.network_config.inventory import (
    NetworkToolInventory,
    network_tool_inventory,
)
from reconx.core.network_config.models import (
    ExecutionReadiness,
    NetworkConfigurationProfile,
    NetworkProfileLimits,
    NetworkWorkflowPlan,
    NetworkWorkflowStepConfig,
)
from reconx.core.network_config.profiles import (
    NetworkProfileManager,
    network_profile_manager,
)
from reconx.core.network_config.serialization import (
    NetworkArgumentSerializer,
    network_argument_serializer,
)
from reconx.core.network_config.validator import (
    NetworkParameterValidator,
    network_parameter_validator,
)

logger = logging.getLogger(__name__)


class NetworkWorkflowController:
    """Orchestrates staged network workflows with strict boundary and parameter controls."""

    def __init__(
        self,
        inventory: Optional[NetworkToolInventory] = None,
        profile_mgr: Optional[NetworkProfileManager] = None,
        validator: Optional[NetworkParameterValidator] = None,
        serializer: Optional[NetworkArgumentSerializer] = None,
    ) -> None:
        self.inventory = inventory or network_tool_inventory
        self.profile_mgr = profile_mgr or network_profile_manager
        self.validator = validator or network_parameter_validator
        self.serializer = serializer or network_argument_serializer

    def compile_workflow_plan(
        self,
        target: str,
        profile_id: str,
        override_options: Optional[Dict[str, Dict[str, Any]]] = None,
        allow_private: bool = False,
    ) -> NetworkWorkflowPlan:
        """
        Compile an executable or dry-run network workflow plan for a target.
        Enforces strict stage separation, dependency ordering, fallback resolution,
        parameter validation, and safe argument serialization.
        """
        profile = self.profile_mgr.get_profile(profile_id)
        if not profile:
            raise ValueError(f"Network configuration profile '{profile_id}' not found.")

        # Validate target scope
        target_clean = target.strip()
        scope_err = self.validator._validate_target_scope(target_clean, allow_private)
        if scope_err:
            raise ValueError(scope_err)

        stages_present: List[str] = []
        resolved_steps: List[NetworkWorkflowStepConfig] = []
        dry_run_tokens: Dict[str, List[str]] = {}
        safe_previews: Dict[str, str] = {}

        for step in profile.workflow_steps:
            tool_id = step.tool_id
            stage = step.stage
            if stage not in stages_present:
                stages_present.append(stage)

            # Check tool readiness and apply explicit fallback if needed
            inv_item = self.inventory.get_tool(tool_id)
            effective_tool_id = tool_id
            effective_binary = inv_item.executable_path if inv_item else None

            if not inv_item or inv_item.readiness != ExecutionReadiness.INSTALLED_ACTIVE:
                if step.fallback_tool_id:
                    fb_item = self.inventory.get_tool(step.fallback_tool_id)
                    if fb_item and fb_item.readiness == ExecutionReadiness.INSTALLED_ACTIVE:
                        logger.info("Tool '%s' missing; applying explicit fallback '%s'", tool_id, step.fallback_tool_id)
                        effective_tool_id = step.fallback_tool_id
                        effective_binary = fb_item.executable_path

            # Merge options (profile defaults + step options + runtime overrides)
            effective_opts = dict(profile.tool_configurations.get(effective_tool_id, {}))
            effective_opts.update(step.options)
            if override_options and effective_tool_id in override_options:
                effective_opts.update(override_options[effective_tool_id])

            # Validate options
            val_result = self.validator.validate(
                tool_id=effective_tool_id,
                options=effective_opts,
                target=target_clean,
                allow_private=allow_private,
            )
            if not val_result.is_valid:
                raise ValueError(f"Step '{step.step_id}' ({effective_tool_id}) validation failed: {'; '.join(val_result.errors)}")

            # Serialize command tokens for dry-run
            bin_path = effective_binary or f"/usr/bin/{effective_tool_id}"
            tokens, preview = self.serializer.serialize_command(
                tool_id=effective_tool_id,
                executable_path=bin_path,
                options=val_result.sanitized_options,
                target=target_clean,
            )

            resolved_step = NetworkWorkflowStepConfig(
                step_id=step.step_id,
                tool_id=effective_tool_id,
                stage=stage,
                is_optional=step.is_optional,
                fallback_tool_id=step.fallback_tool_id,
                options=val_result.sanitized_options,
                timeout_seconds=step.timeout_seconds,
            )
            resolved_steps.append(resolved_step)
            dry_run_tokens[step.step_id] = tokens
            safe_previews[step.step_id] = preview

        plan = NetworkWorkflowPlan(
            plan_id=NetworkWorkflowPlan.compute_plan_id(target_clean, profile.profile_id),
            target=target_clean,
            profile_id=profile.profile_id,
            profile_name=profile.name,
            domain=profile.domain,
            stages=stages_present,
            steps=resolved_steps,
            dry_run_commands=dry_run_tokens,
            safe_command_previews=safe_previews,
            limits=profile.limits,
            estimated_duration_seconds=sum(s.timeout_seconds for s in resolved_steps),
        )
        return plan


# Global singleton instance
network_workflow_controller = NetworkWorkflowController()
