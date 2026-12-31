"""
Workflow Planner, Dependency Resolver & Dry-Run Engine for Stage 8.
Constructs execution plans, calculates parallel execution waves, detects cycles,
and validates target scopes without launching processes.
"""

from __future__ import annotations

from collections import deque
import logging
from typing import Any, Optional
from urllib.parse import urlsplit

from reconx.core.parameters.registry import parameter_registry
from reconx.core.scope import (
    NormalizedTarget,
    TargetValidationError,
    normalize_target,
    scope_allows,
)
from reconx.core.tools.registry import tool_registry
from reconx.core.utils.http_client import is_private_ip
from reconx.core.workflow.exceptions import (
    DependencyCycleError,
    WorkflowValidationError,
)
from reconx.core.workflow.models import (
    WorkflowDefinitionModel,
    WorkflowExecutionPlan,
    WorkflowStepDefinition,
)

logger = logging.getLogger("reconx.core.workflow.planner")


class WorkflowPlanner:
    """Authoritative planning and validation engine for multi-step workflows."""

    @classmethod
    def validate_target_scope(
        cls,
        target: str,
        project_id: str | None = None,
        allowed_includes: list[NormalizedTarget] | None = None,
        allowed_excludes: list[NormalizedTarget] | None = None,
    ) -> NormalizedTarget:
        """Verify target validity, prohibit SSRF loopback addresses, and enforce project boundaries."""
        try:
            norm = normalize_target(target)
        except TargetValidationError as e:
            raise WorkflowValidationError(f"Invalid target '{target}': {e}") from e

        if norm.target_type == "url":
            host = urlsplit(norm.value).hostname or ""
        else:
            host = norm.value.split("/")[0].split(":")[0]

        if is_private_ip(host) or host.lower() in ("localhost", "0.0.0.0", "::1"):
            raise WorkflowValidationError(
                f"Target '{target}' violates safety bounds (internal/loopback/cloud metadata address rejected)."
            )

        if allowed_includes:
            if not scope_allows(norm, allowed_includes, allowed_excludes or []):
                raise WorkflowValidationError(
                    f"Target '{target}' is outside the authorized scope for project '{project_id}'."
                )

        return norm

    @classmethod
    def validate_dag(cls, steps: list[WorkflowStepDefinition]) -> list[list[str]]:
        """
        Validate DAG integrity:
        1. Unique step IDs.
        2. All dependency references exist.
        3. Detect cycles using Kahn's algorithm.
        4. Group into parallel execution waves.
        """
        if not steps:
            raise WorkflowValidationError("Workflow must define at least one step.")

        step_map = {s.id: s for s in steps}
        if len(step_map) != len(steps):
            raise WorkflowValidationError("Duplicate step IDs detected in workflow definition.")

        graph: dict[str, list[str]] = {s.id: [] for s in steps}
        in_degree: dict[str, int] = {s.id: 0 for s in steps}

        for s in steps:
            for dep in s.depends_on:
                if dep not in step_map:
                    raise WorkflowValidationError(f"Step '{s.id}' depends on non-existent step '{dep}'.")
                graph[dep].append(s.id)
                in_degree[s.id] += 1

        # Kahn's algorithm to detect cycles and build execution waves
        in_degree_copy = in_degree.copy()
        current_wave = [sid for sid, deg in in_degree_copy.items() if deg == 0]
        waves: list[list[str]] = []
        visited_count = 0

        while current_wave:
            waves.append(current_wave)
            next_wave = []
            for node in current_wave:
                visited_count += 1
                for neighbor in graph[node]:
                    in_degree_copy[neighbor] -= 1
                    if in_degree_copy[neighbor] == 0:
                        next_wave.append(neighbor)
            current_wave = next_wave

        if visited_count != len(steps):
            raise DependencyCycleError("Circular dependency detected in workflow DAG.")

        return waves

    @classmethod
    def plan(
        cls,
        workflow: WorkflowDefinitionModel,
        target: str,
        project_id: str = "default_project",
        dry_run: bool = False,
        allowed_includes: list[NormalizedTarget] | None = None,
        allowed_excludes: list[NormalizedTarget] | None = None,
    ) -> WorkflowExecutionPlan:
        """
        Generate execution plan with parallel waves, parameter resolution, and resource estimates.
        In dry_run mode, does NOT execute tools or initiate network traffic.
        """
        errors: list[str] = []

        # 1. Target scope validation
        try:
            cls.validate_target_scope(target, project_id, allowed_includes, allowed_excludes)
        except WorkflowValidationError as e:
            errors.append(str(e))

        # 2. DAG validation & waves
        waves: list[list[str]] = []
        try:
            waves = cls.validate_dag(workflow.steps)
        except (WorkflowValidationError, DependencyCycleError) as e:
            errors.append(str(e))

        # 3. Step resolution & dry-run command translation
        step_details: list[dict[str, Any]] = []
        estimated_seconds = 0

        for s in workflow.steps:
            tool_id = s.tool_id.lower().strip()
            adapter = tool_registry.get_adapter(tool_id)

            tool_registered = adapter is not None
            has_schema = parameter_registry.get_schema(tool_id) is not None

            resolved_args: list[str] = []
            if tool_id in ("report", "reporting"):
                resolved_args = ["builtin:report", target]
            elif not tool_registered and not has_schema:
                errors.append(f"Step '{s.id}' references unknown tool '{tool_id}'.")
                resolved_args = [tool_id, target]
            elif has_schema:
                val_res = parameter_registry.validate_parameters(
                    tool_id=tool_id,
                    options=s.parameters,
                    target=target,
                    strict=True,
                )
                if not val_res.is_valid:
                    for verr in val_res.errors:
                        errors.append(f"Step '{s.id}' ({tool_id}) parameter error: {verr}")
                    resolved_args = [f"<Invalid Parameters: {'; '.join(val_res.errors)}>"]
                else:
                    try:
                        built_cmd = parameter_registry.build_arguments(
                            tool_id=tool_id,
                            target=target,
                            options=s.parameters,
                            strict=True,
                        )
                        resolved_args = built_cmd.command_args
                    except Exception as e:
                        errors.append(f"Step '{s.id}' ({tool_id}) argument build error: {e}")
                        resolved_args = [f"<Argument Builder Error: {e}>"]
            else:
                resolved_args = [tool_id, target]

            step_details.append({
                "step_id": s.id,
                "name": s.name or s.id,
                "tool_id": tool_id,
                "tool_available": tool_registered,
                "parameters": s.parameters,
                "depends_on": s.depends_on,
                "conditions": [c.model_dump() for c in s.conditions],
                "timeout": s.timeout,
                "priority": s.priority,
                "resolved_arguments": resolved_args,
            })
            estimated_seconds += min(s.timeout, 120)

        # Scale estimated seconds down if parallel waves exist
        if waves:
            estimated_seconds = int(estimated_seconds / max(len(waves), 1) * 1.2)

        return WorkflowExecutionPlan(
            workflow_id=workflow.id,
            workflow_name=workflow.name,
            target=target,
            project_id=project_id,
            total_steps=len(workflow.steps),
            execution_waves=waves,
            step_details=step_details,
            estimated_duration_seconds=estimated_seconds,
            dry_run=dry_run,
            validation_passed=len(errors) == 0,
            errors=errors,
        )

    create_plan = plan


# Singleton planner instance
workflow_planner = WorkflowPlanner()
