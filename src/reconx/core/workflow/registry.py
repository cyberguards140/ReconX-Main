"""
Universal Workflow Definition Registry for Stage 8.
Authoritative catalog managing built-in reconnaissance templates and custom workflow definitions.
"""

from __future__ import annotations

import logging
from pathlib import Path
import re
import threading
from typing import Any, Optional

import yaml

from reconx.core.workflow.models import (
    FailurePolicy,
    WorkflowCondition,
    WorkflowDefinitionModel,
    WorkflowStepDefinition,
)
from reconx.core.workflow.templates import get_builtin_templates

logger = logging.getLogger("reconx.core.workflow.registry")

DEFAULT_WORKFLOWS_DIR = Path(__file__).resolve().parents[2] / "workflows"


class UniversalWorkflowRegistry:
    """Authoritative singleton registry for workflow templates and pipeline definitions."""

    def __init__(self, workflows_dir: Path | str = DEFAULT_WORKFLOWS_DIR):
        self._workflows_dir = Path(workflows_dir)
        self._workflows: dict[str, WorkflowDefinitionModel] = {}
        self._lock = threading.RLock()
        self._initialized = False

    def initialize(self) -> None:
        """Register built-in templates and load existing filesystem definitions."""
        with self._lock:
            if self._initialized:
                return

            # 1. Register 12 built-in templates
            for tmpl in get_builtin_templates():
                self._workflows[tmpl.id] = tmpl

            # 2. Load YAML files from workflows directory
            self._load_filesystem_workflows()
            self._initialized = True
            logger.info(f"UniversalWorkflowRegistry initialized with {len(self._workflows)} workflows.")

    def _load_filesystem_workflows(self) -> None:
        """Scan directory for legacy or user-defined YAML workflows and register them."""
        if not self._workflows_dir.exists():
            return

        yaml_paths = list(self._workflows_dir.glob("*.yaml")) + list(self._workflows_dir.glob("custom/*.yaml"))
        for p in yaml_paths:
            try:
                raw = yaml.safe_load(p.read_text(encoding="utf-8"))
                if not raw or not isinstance(raw, dict):
                    continue

                wf_id = p.stem
                if wf_id in self._workflows:
                    continue  # Builtin takes precedence

                name = raw.get("name", wf_id)
                desc = raw.get("description", f"Imported workflow from {p.name}")
                steps: list[WorkflowStepDefinition] = []

                # Handle tasks or steps
                raw_steps = raw.get("steps") or raw.get("tasks") or []
                for s in raw_steps:
                    step_id = s.get("id") or f"step_{len(steps) + 1}"
                    tool = s.get("plugin") or s.get("tool_id") or "subfinder"
                    steps.append(
                        WorkflowStepDefinition(
                            id=step_id,
                            name=s.get("name", step_id),
                            tool_id=tool,
                            parameters=s.get("parameters", {}),
                            depends_on=s.get("depends_on", []),
                            timeout=s.get("timeout", 300),
                            retries=s.get("retries", 1),
                            priority=s.get("priority", 5),
                        )
                    )

                wf = WorkflowDefinitionModel(
                    id=wf_id,
                    name=name,
                    description=desc,
                    steps=steps,
                )
                self._workflows[wf_id] = wf
            except Exception as e:
                logger.warning(f"Failed to load workflow file {p}: {e}")

    def register(self, workflow: WorkflowDefinitionModel, overwrite: bool = True) -> None:
        """Register a workflow definition."""
        self._ensure_init()
        with self._lock:
            if workflow.id in self._workflows and not overwrite:
                raise ValueError(f"Workflow '{workflow.id}' is already registered.")
            self._workflows[workflow.id] = workflow

    def get(self, workflow_id: str) -> WorkflowDefinitionModel | None:
        """Retrieve workflow definition by ID."""
        self._ensure_init()
        with self._lock:
            return self._workflows.get(workflow_id)

    def has(self, workflow_id: str) -> bool:
        """Check if workflow is registered."""
        self._ensure_init()
        with self._lock:
            return workflow_id in self._workflows

    def list_all(self) -> list[WorkflowDefinitionModel]:
        """Return all registered workflow templates and definitions."""
        self._ensure_init()
        with self._lock:
            return list(self._workflows.values())

    def export_yaml(self, workflow_id: str) -> str:
        """Export workflow definition to canonical YAML string."""
        wf = self.get(workflow_id)
        if not wf:
            raise KeyError(f"Workflow '{workflow_id}' not found.")
        return yaml.dump(wf.model_dump(mode="json"), sort_keys=False)

    def import_yaml(self, yaml_content: str, persist: bool = False) -> WorkflowDefinitionModel:
        """Validate and import a YAML workflow definition."""
        data = yaml.safe_load(yaml_content)
        if not isinstance(data, dict):
            raise ValueError("YAML content must resolve to a dictionary.")

        wf = WorkflowDefinitionModel.model_validate(data)
        self.register(wf, overwrite=True)

        if persist and self._workflows_dir.exists():
            custom_dir = self._workflows_dir / "custom"
            custom_dir.mkdir(parents=True, exist_ok=True)
            out_file = custom_dir / f"{wf.id}.yaml"
            out_file.write_text(yaml.dump(data, sort_keys=False), encoding="utf-8")

        return wf

    def _ensure_init(self) -> None:
        if not self._initialized:
            self.initialize()


workflow_registry = UniversalWorkflowRegistry()
