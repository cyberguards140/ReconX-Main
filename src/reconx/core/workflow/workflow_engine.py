import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from reconx.core.database.session import async_session_factory
from reconx.core.workflow.dependency_graph import DependencyGraph
from reconx.core.workflow.event_bus import event_bus
from reconx.core.workflow.exceptions import WorkflowValidationError
from reconx.core.workflow.execution_context import ExecutionContext
from reconx.core.workflow.result_aggregator import ResultAggregator
from reconx.core.workflow.scheduler import WorkflowScheduler
from reconx.core.workflow.state_manager import StateManager
from reconx.core.workflow.task import Task

DEFAULT_WORKFLOWS_DIR = str(Path(__file__).resolve().parent.parent.parent / "workflows")


class WorkflowEngine:
    def __init__(self, workflows_dir: str = DEFAULT_WORKFLOWS_DIR):
        self.workflows_dir = Path(workflows_dir)

    def load_workflow(self, name: str) -> dict[str, Any]:
        # Strict alphanumeric, dash, underscore check to prevent path traversal
        if not re.match(r"^[a-zA-Z0-9_-]+$", name):
            raise WorkflowValidationError(
                f"Invalid workflow name '{name}'. Only alphanumeric, dashes, and underscores allowed."
            )

        file_path = self.workflows_dir / f"{name}.yaml"
        if not file_path.exists():
            file_path = self.workflows_dir / "custom" / f"{name}.yaml"
            if not file_path.exists():
                from reconx.core.workflow.registry import workflow_registry
                wf = workflow_registry.get(name)
                if wf:
                    return wf.model_dump()
                raise WorkflowValidationError(f"Workflow {name} not found")

        with open(file_path, encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if "name" not in data or ("tasks" not in data and "steps" not in data):
            raise WorkflowValidationError("Workflow must contain 'name' and either 'tasks' or 'steps'")

        return data

    async def execute_workflow(
        self,
        name: str,
        target: str,
        user_id: str = "system",
        project_id: str | None = None,
    ) -> dict[str, Any]:
        from reconx.core.scope import TargetValidationError, normalize_target
        from reconx.core.utils.http_client import is_private_ip

        try:
            norm = normalize_target(target)
        except TargetValidationError as e:
            raise WorkflowValidationError(f"Invalid target '{target}': {e}") from e

        if norm.target_type == "url":
            host = urlsplit(norm.value).hostname or ""
        else:
            host = norm.value.split("/")[0].split(":")[0]

        if is_private_ip(host) or host.lower() in ("localhost", "0.0.0.0", "::1"):  # nosec B104
            raise WorkflowValidationError(
                f"Target '{target}' is restricted (internal/loopback/metadata)"
            )

        if project_id:
            from sqlalchemy import select

            from reconx.core.database.models import Target as DBTarget
            from reconx.core.scope import NormalizedTarget, scope_allows

            async with async_session_factory() as db_session:
                target_rows = (
                    await db_session.scalars(
                        select(DBTarget).where(DBTarget.project_id == project_id)
                    )
                ).all()
                if target_rows:
                    includes: list[NormalizedTarget] = []
                    excludes: list[NormalizedTarget] = []
                    for rule in target_rows:
                        normalized_rule = NormalizedTarget(
                            rule.normalized_value or rule.target or "", rule.target_type
                        )
                        (includes if rule.in_scope else excludes).append(normalized_rule)
                    if not scope_allows(norm, includes, excludes):
                        raise WorkflowValidationError(
                            f"Target '{target}' is out of project scope for project {project_id}"
                        )

        workflow_def = self.load_workflow(name)

        if "steps" in workflow_def and "tasks" not in workflow_def:
            from reconx.core.workflow.coordinator import workflow_coordinator
            from reconx.core.workflow.models import WorkflowDefinitionModel

            step_model = WorkflowDefinitionModel(**workflow_def)
            record = await workflow_coordinator.execute_workflow(
                definition_or_name=step_model,
                target=target,
                project_id=project_id,
                user_id=user_id,
            )
            return {
                "execution_id": record.execution_id,
                "status": record.status.value,
                "summary": {
                    "total_steps": record.total_steps,
                    "completed_steps": record.completed_steps,
                    "failed_steps": record.failed_steps,
                    "skipped_steps": record.skipped_steps,
                    "target": record.target,
                },
                "tasks_completed": record.completed_steps,
                "tasks_failed": record.failed_steps,
            }

        tasks = []
        for t in workflow_def["tasks"]:
            tasks.append(
                Task(
                    id=t["id"],
                    plugin=t["plugin"],
                    depends_on=t.get("depends_on", []),
                    timeout=t.get("timeout", 300),
                    retries=t.get("retries", 3),
                )
            )

        graph = DependencyGraph(tasks)
        context = ExecutionContext(workflow_id=name, target=target, user=user_id)
        aggregator = ResultAggregator()

        async with async_session_factory() as db:
            state_manager = StateManager(db)
            exec_record = await state_manager.create_execution(name, target, user_id)

            await event_bus.publish("WorkflowStarted", {"workflow_name": name, "target": target})

            scheduler = WorkflowScheduler(graph, context, aggregator)

            try:
                await scheduler.run()
            except Exception as e:
                # Top level failure isolation
                await event_bus.publish("WorkflowError", {"workflow_name": name, "error": str(e)})
                # Save partial progress anyway

            summary = aggregator.get_summary()
            success = len(scheduler.failed) == 0

            from sqlalchemy import select

            from reconx.core.database.models import Project, User
            from reconx.core.intelligence.intelligence_store import IntelligenceStore

            target_proj_id = project_id or getattr(context, "project_id", None)
            if not target_proj_id:
                existing_proj = await db.scalar(
                    select(Project).order_by(Project.created_at.asc()).limit(1)
                )
                if existing_proj:
                    target_proj_id = existing_proj.id
                else:
                    system_user = await db.scalar(select(User).limit(1))
                    owner_id = system_user.id if system_user else "system_user"
                    default_proj = Project(
                        id="default_proj",
                        name="Default Workspace",
                        description="Auto-provisioned default workspace for workflow findings",
                        owner_id=owner_id,
                    )
                    db.add(default_proj)
                    await db.flush()
                    target_proj_id = default_proj.id

            intel_store = IntelligenceStore(db)
            await intel_store.ingest_plugin_result(
                project_id=str(target_proj_id),
                results={
                    "assets": summary.get("unique_assets", []),
                    "findings": aggregator.findings,
                },
            )

            status = "SUCCESS" if success else "FAILED"
            await state_manager.update_status(exec_record.id, status, json.dumps(summary))

            event_type = "WorkflowCompleted" if success else "WorkflowFailed"
            await event_bus.publish(
                event_type,
                {"workflow_name": name, "target": target, "summary": summary},
            )

            return {
                "execution_id": exec_record.id,
                "status": status,
                "summary": summary,
                "tasks_completed": len(scheduler.completed),
                "tasks_failed": len(scheduler.failed),
            }


workflow_engine = WorkflowEngine()
