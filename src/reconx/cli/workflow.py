"""ReconX CLI — Workflow Management and Orchestration Commands."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import typer
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.database.session import async_session_factory
from reconx.core.workflow.coordinator import workflow_coordinator
from reconx.core.workflow.planner import workflow_planner
from reconx.core.workflow.registry import workflow_registry
from reconx.core.workflow.scheduler_service import scheduler_service
from reconx.core.workflow.state_manager import StateManager
from reconx.core.workflow.workflow_engine import workflow_engine

app = typer.Typer(help="Automated Reconnaissance Workflows and Multi-Stage Pipelines")
schedule_app = typer.Typer(help="Manage scheduled and recurring reconnaissance workflows")
app.add_typer(schedule_app, name="schedule")

console = Console()

WORKFLOWS_DIR = Path(__file__).resolve().parents[1] / "workflows"


@app.command("list")
def list_workflows():
    """List all available automated reconnaissance workflows (templates & custom)."""
    table = Table(title="Available ReconX Workflows", border_style="cyan")
    table.add_column("Workflow Name", style="bold cyan")
    table.add_column("Category", style="green")
    table.add_column("Steps", style="yellow")
    table.add_column("Description", style="white")

    # 1. Registered Stage 8 templates and definitions
    all_defs = workflow_registry.list_all()
    for wf in all_defs:
        table.add_row(
            wf.name,
            wf.category.value if hasattr(wf.category, "value") else str(wf.category),
            str(len(wf.steps)),
            wf.description or "Automated Reconnaissance Pipeline",
        )

    # 2. Legacy YAML files in WORKFLOWS_DIR not already listed
    if WORKFLOWS_DIR.exists():
        for f in sorted(list(WORKFLOWS_DIR.glob("*.yaml"))):
            stem = f.stem
            if not workflow_registry.has(stem):
                try:
                    content = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
                    desc = content.get("description") or f"{len(content.get('tasks', []))} tasks"
                    task_count = str(len(content.get("tasks", [])))
                except Exception:
                    desc = "Legacy Workflow"
                    task_count = "N/A"
                table.add_row(stem, "legacy", task_count, desc)

    console.print(table)


@app.command("show")
def show_workflow(
    name: str = typer.Argument(..., help="Workflow name (e.g. domain_recon, http_intelligence)"),
):
    """Inspect steps, dependencies, parameters, and conditions of a workflow."""
    # 1. Check filesystem YAML file first for full backward compatibility with raw task definitions
    target_file = WORKFLOWS_DIR / f"{name}.yaml"
    if not target_file.exists():
        target_file = WORKFLOWS_DIR / "custom" / f"{name}.yaml"

    if target_file.exists():
        content = target_file.read_text(encoding="utf-8")
        console.print(Panel(content, title=f"[bold cyan]Workflow: {name}[/bold cyan]", border_style="cyan"))
        return

    # 2. Check Stage 8 registered templates
    wf = workflow_registry.get(name)
    if wf:
        lines = [
            f"[bold white]Name:[/bold white] {wf.name} (v{wf.version})",
            f"[bold white]Category:[/bold white] {wf.category.value if hasattr(wf.category, 'value') else wf.category}",
            f"[bold white]Description:[/bold white] {wf.description}",
            f"[bold white]Target Types:[/bold white] {', '.join(t.value if hasattr(t, 'value') else str(t) for t in wf.supported_target_types)}",
            f"[bold white]Failure Policy:[/bold white] {wf.failure_policy.value if hasattr(wf.failure_policy, 'value') else wf.failure_policy}",
            f"[bold white]Total Steps:[/bold white] {len(wf.steps)}",
            "",
            "[bold cyan]Pipeline Steps & DAG Dependencies:[/bold cyan]",
        ]
        for s in wf.steps:
            deps = f" -> depends on [{', '.join(s.depends_on)}]" if s.depends_on else " -> (root step)"
            conds = f" [conditions: {len(s.conditions)}]" if s.conditions else ""
            lines.append(f"  • [bold green]{s.id}[/bold green] (tool: [yellow]{s.tool_id}[/yellow]){deps}{conds}")
            if s.parameters:
                lines.append(f"      params: {s.parameters}")

        console.print(Panel("\n".join(lines), title=f"[bold cyan]Workflow: {name}[/bold cyan]", border_style="cyan"))
        return

    console.print(f"[red]Workflow '{name}' not found in registry or {WORKFLOWS_DIR}[/red]")
    raise typer.Exit(code=1)


@app.command("validate")
def validate_workflow(
    name: str = typer.Argument(..., help="Workflow name or YAML path"),
):
    """Validate workflow DAG structure, cycles, tool existence, and parameters."""
    # Check if registered
    wf = workflow_registry.get(name)
    if wf:
        try:
            plan = workflow_planner.create_plan(wf, target="example.com", dry_run=True)
            if plan.validation_passed:
                console.print(
                    f"[bold green]VALID: Workflow '{wf.name}' passed DAG validation with {plan.total_steps} steps in {len(plan.execution_waves)} parallel execution waves.[/bold green]"
                )
            else:
                console.print(f"[bold red]INVALID: {', '.join(plan.errors)}[/bold red]")
                raise typer.Exit(code=1)
        except typer.Exit:
            raise
        except Exception as e:
            console.print(f"[bold red]VALIDATION ERROR: {e}[/bold red]")
            raise typer.Exit(code=1)
        return

    # Check file path
    target_file = Path(name) if Path(name).exists() else WORKFLOWS_DIR / f"{name}.yaml"
    if not target_file.exists():
        console.print(f"[red]Workflow '{name}' not found.[/red]")
        raise typer.Exit(code=1)

    try:
        data = yaml.safe_load(target_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            console.print("[bold red]INVALID: Top-level structure must be a mapping[/bold red]")
            raise typer.Exit(code=1)

        tasks = data.get("tasks") or data.get("steps") or []
        if not tasks:
            console.print("[bold yellow]WARNING: Workflow contains no tasks/steps[/bold yellow]")
            raise typer.Exit(code=1)

        console.print(f"[bold green]VALID: Workflow '{target_file.stem}' contains {len(tasks)} valid tasks.[/bold green]")
    except typer.Exit:
        raise
    except Exception as e:
        console.print(f"[bold red]INVALID YAML: {e}[/bold red]")
        raise typer.Exit(code=1)


@app.command("plan")
def plan_workflow(
    name: str = typer.Argument(..., help="Workflow name"),
    target: str = typer.Argument(..., help="Target domain, URL, or host"),
    dry_run: bool = typer.Option(True, "--dry-run/--no-dry-run", help="Simulate execution without running"),
):
    """Generate dry-run execution plan showing dependency waves and argument resolution."""
    wf = workflow_registry.get(name)
    if not wf:
        console.print(f"[red]Workflow '{name}' not found in registry.[/red]")
        raise typer.Exit(code=1)

    try:
        plan = workflow_planner.create_plan(wf, target=target, dry_run=dry_run)
    except Exception as e:
        console.print(f"[bold red]Planning Error: {e}[/bold red]")
        raise typer.Exit(code=1)

    table = Table(title=f"Execution Plan: {wf.name} -> {target}", border_style="cyan")
    table.add_column("Wave", style="bold magenta")
    table.add_column("Step ID", style="bold green")
    table.add_column("Tool", style="yellow")
    table.add_column("Dependencies", style="white")
    table.add_column("Resolved Arguments", style="white")

    step_map = {s["step_id"]: s for s in plan.step_details}
    for wave_idx, wave_steps in enumerate(plan.execution_waves):
        for s_id in wave_steps:
            s_data = step_map.get(s_id, {})
            args_str = " ".join(s_data.get("resolved_arguments", []))
            deps = ", ".join(s_data.get("dependencies", [])) or "None"
            table.add_row(f"Wave {wave_idx + 1}", s_id, s_data.get("tool_id", ""), deps, args_str)

    console.print(table)
    console.print(f"[bold white]Estimated Duration:[/bold white] ~{plan.estimated_duration_seconds}s across {len(plan.execution_waves)} parallel execution waves")


@app.command("run")
def run_workflow(
    name: str = typer.Argument(..., help="Name of workflow to execute"),
    target: Optional[str] = typer.Argument(None, help="Target domain, URL, or host"),
):
    """Execute a workflow pipeline against an authorized target."""
    if not target:
        console.print("[red]Error: Target domain, URL, or host is required.[/red]")
        raise typer.Exit(code=1)

    async def _run():
        console.print(f"[bold cyan]Executing workflow '{name}' against {target}...[/bold cyan]")
        try:
            result = await workflow_engine.execute_workflow(name, target)
        except Exception as exc:
            console.print(f"[bold red]Error: {exc}[/bold red]")
            raise typer.Exit(code=1) from None
        if result.get("status") in ("SUCCESS", "COMPLETED"):
            console.print("[bold green]Workflow completed successfully.[/bold green]")
        else:
            console.print(f"[bold red]Workflow status: {result.get('status')}[/bold red]")
            console.print(f"Execution ID: [bold white]{result.get('execution_id')}[/bold white]")
            raise typer.Exit(code=1)
        console.print(f"Execution ID: [bold white]{result.get('execution_id')}[/bold white]")

    asyncio.run(_run())


@app.command("status")
def status(id: str = typer.Argument(..., help="Execution ID")):
    """Check workflow execution status and progress."""
    async def _status():
        # Check coordinator memory first
        exec_record = workflow_coordinator.get_execution_record(id)
        if exec_record:
            color = "green" if exec_record.status.value in ("COMPLETED", "SUCCESS") else "yellow"
            lines = [
                f"[bold white]Execution ID:[/bold white] {exec_record.execution_id}",
                f"[bold white]Workflow:[/bold white] {exec_record.workflow_name}",
                f"[bold white]Target:[/bold white] {exec_record.target}",
                f"[bold white]Status:[/bold white] [{color}]{exec_record.status.value}[/{color}]",
                f"[bold white]Started:[/bold white] {exec_record.started_at}",
                f"[bold white]Finished:[/bold white] {exec_record.finished_at or 'Running'}",
                f"[bold white]Progress:[/bold white] {exec_record.completed_steps}/{exec_record.total_steps} completed, {exec_record.failed_steps} failed, {exec_record.skipped_steps} skipped",
                "",
                "[bold cyan]Step Breakdown:[/bold cyan]",
            ]
            for s_id, s_rec in exec_record.steps.items():
                s_color = "green" if s_rec.status.value in ("COMPLETED", "SUCCESS") else "yellow"
                lines.append(f"  • {s_id} ({s_rec.tool_id}): [{s_color}]{s_rec.status.value}[/{s_color}]")
            console.print(Panel("\n".join(lines), title="[bold cyan]Workflow Execution Status[/bold cyan]", border_style="cyan"))
            return

        # Fallback to database
        async with async_session_factory() as db:
            state_manager = StateManager(db)
            record = await state_manager.get_execution(id)
            if not record:
                console.print(f"[red]Execution '{id}' not found[/red]")
                raise typer.Exit(code=1)

            color = "green" if record.status in ("COMPLETED", "SUCCESS") else "yellow"
            console.print(Panel(
                f"[bold white]Execution ID:[/bold white] {record.id}\n"
                f"[bold white]Workflow:[/bold white] {getattr(record, 'workflow_name', 'N/A')}\n"
                f"[bold white]Status:[/bold white] [{color}]{record.status}[/{color}]\n"
                f"[bold white]Started:[/bold white] {record.started_at}\n"
                f"[bold white]Finished:[/bold white] {record.finished_at or 'Running'}",
                title="[bold cyan]Workflow Execution Status[/bold cyan]",
                border_style="cyan",
            ))

    asyncio.run(_status())


@app.command("cancel")
def cancel(id: str = typer.Argument(..., help="Execution ID to cancel")):
    """Cancel an actively running workflow execution."""
    async def _cancel():
        res = await workflow_coordinator.cancel_execution(id)
        if res:
            console.print(f"[bold green]Workflow execution '{id}' cancelled via coordinator.[/bold green]")
            return

        async with async_session_factory() as db:
            state_manager = StateManager(db)
            record = await state_manager.get_execution(id)
            if not record:
                console.print(f"[red]Execution '{id}' not found[/red]")
                raise typer.Exit(code=1)
            await state_manager.update_status(id, "CANCELLED")
            console.print(f"[bold green]Workflow execution '{id}' marked CANCELLED in database.[/bold green]")

    asyncio.run(_cancel())


@app.command("pause")
def pause(id: str = typer.Argument(..., help="Execution ID to pause")):
    """Pause an actively running workflow execution."""
    res = workflow_coordinator.pause_execution(id)
    if res:
        console.print(f"[bold green]Workflow execution '{id}' paused.[/bold green]")
    else:
        console.print(f"[yellow]Execution '{id}' could not be paused (not running or not in coordinator).[/yellow]")


@app.command("resume")
def resume(id: str = typer.Argument(..., help="Execution ID to resume")):
    """Resume a paused workflow execution."""
    res = workflow_coordinator.resume_execution(id)
    if res:
        console.print(f"[bold green]Workflow execution '{id}' resumed.[/bold green]")
    else:
        console.print(f"[yellow]Execution '{id}' could not be resumed (not paused or not in coordinator).[/yellow]")


# --- Schedule Subcommands ---

@schedule_app.command("list")
def list_schedules():
    """List all persisted execution schedules."""
    async def _list():
        schedules = await scheduler_service.list_schedules()
        if not schedules:
            console.print("[yellow]No execution schedules configured.[/yellow]")
            return

        table = Table(title="ReconX Execution Schedules", border_style="cyan")
        table.add_column("Schedule ID", style="bold cyan")
        table.add_column("Name", style="white")
        table.add_column("Workflow", style="green")
        table.add_column("Target", style="yellow")
        table.add_column("Cron / Interval", style="magenta")
        table.add_column("Active", style="bold")
        table.add_column("Next Run (UTC)", style="white")

        for s in schedules:
            active_str = "[green]YES[/green]" if s["is_active"] else "[red]NO[/red]"
            table.add_row(
                s["id"],
                s["name"],
                s["workflow_name"],
                s["target"],
                s["cron_expression"],
                active_str,
                s["next_run_at"] or "N/A",
            )
        console.print(table)

    asyncio.run(_list())


@schedule_app.command("add")
def add_schedule(
    name: str = typer.Argument(..., help="Friendly schedule name"),
    cron_expr: str = typer.Argument(..., help="Cron expression (e.g. '0 2 * * *') or interval ('interval:1h')"),
    workflow: str = typer.Argument(..., help="Workflow template name (e.g. domain_recon)"),
    target: str = typer.Argument(..., help="Target domain, URL, or host"),
):
    """Create and persist a new execution schedule."""
    async def _add():
        try:
            sched = await scheduler_service.create_schedule(
                name=name,
                cron_expression=cron_expr,
                workflow_name=workflow,
                target=target,
            )
            console.print(f"[bold green]Schedule '{name}' created with ID '{sched.id}' (Next Run: {sched.next_run_at})[/bold green]")
        except Exception as e:
            console.print(f"[bold red]Failed to create schedule: {e}[/bold red]")

    asyncio.run(_add())


@schedule_app.command("delete")
def delete_schedule(schedule_id: str = typer.Argument(..., help="Schedule ID to delete")):
    """Delete an existing execution schedule."""
    async def _delete():
        deleted = await scheduler_service.delete_schedule(schedule_id)
        if deleted:
            console.print(f"[bold green]Schedule '{schedule_id}' deleted.[/bold green]")
        else:
            console.print(f"[red]Schedule '{schedule_id}' not found.[/red]")

    asyncio.run(_delete())


# --- Stage 49 Unified Workflow Orchestration Subcommands ---

@app.command("unified-templates")
def unified_templates(json_out: bool = typer.Option(False, "--json-out")):
    """List Stage 49 versioned unified workflow templates (A–H) and profiles."""
    import json as _json
    from reconx.core.unified_workflow import UNIFIED_WORKFLOW_PROFILES, UnifiedWorkflowOrchestrator

    orch = UnifiedWorkflowOrchestrator()
    tmpls = [t.model_dump(mode="json") for t in orch.templates.list_templates()]
    payload = {"templates": tmpls, "profiles": {k: v["description"] for k, v in UNIFIED_WORKFLOW_PROFILES.items()}}
    if json_out:
        print(_json.dumps(payload, indent=2, default=str))
        return
    t = Table(title="Stage 49 Unified Workflow Templates (A–H)", border_style="cyan")
    t.add_column("Template ID", style="bold cyan")
    t.add_column("Category", style="green")
    t.add_column("Steps", style="yellow")
    t.add_column("Description")
    for item in tmpls:
        t.add_row(item["template_id"], item["category"], str(len(item["steps"])), item["description"])
    console.print(t)


@app.command("unified-plan")
def unified_plan(
    target: str = typer.Argument(..., help="Authorized target domain/URL/IP"),
    template: str = typer.Option("comprehensive_intelligence_workflow", "--template"),
    workspace: str = typer.Option("default", "--workspace"),
    profile: Optional[str] = typer.Option(None, "--profile"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Preview Stage 49 dependency DAG plan, parallel waves & evidence reuse (dry-run)."""
    import json as _json
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    orch = UnifiedWorkflowOrchestrator()
    wf, plan, _, warnings = orch.build_workflow_from_template(
        template_id=template,
        target_scope=target,
        workspace_id=workspace,
        profile=profile,
        config_overrides={"dry_run": True},
    )
    payload = {"workflow_id": wf.workflow_id, "plan": plan.model_dump(mode="json"), "warnings": warnings}
    if json_out:
        print(_json.dumps(payload, indent=2, default=str))
        return
    console.print(f"Plan valid={plan.valid} waves={len(plan.waves)} warnings={len(warnings)}")


@app.command("unified-run")
def unified_run(
    target: str = typer.Argument(..., help="Authorized target domain/URL/IP"),
    template: str = typer.Option("comprehensive_intelligence_workflow", "--template"),
    workspace: str = typer.Option("default", "--workspace"),
    profile: Optional[str] = typer.Option(None, "--profile"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Execute a Stage 49 unified reconnaissance workflow with evidence indexing, synthesis & reporting."""
    import json as _json
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    orch = UnifiedWorkflowOrchestrator()
    run = orch.execute_workflow(
        template_id=template,
        target_scope=target,
        workspace_id=workspace,
        profile=profile,
        config_overrides={"dry_run": dry_run},
        actor="cli",
    )
    payload = run.model_dump(mode="json")
    if json_out:
        print(_json.dumps(payload, indent=2, default=str))
        return
    console.print(f"Execution {run.execution_id} finished status={run.status.value} progress={run.progress_pct}%")


@app.command("unified-resume")
def unified_resume(
    execution_id: str = typer.Argument(..., help="Execution ID to resume from SQLite checkpoint"),
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Resume an interrupted Stage 49 workflow from its persisted checkpoint."""
    import json as _json
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    res = UnifiedWorkflowOrchestrator().resume_execution(execution_id, workspace_id=workspace, actor="cli")
    if json_out:
        print(_json.dumps(res.model_dump(mode="json"), indent=2, default=str))
        return
    console.print(f"Resumed {res.execution_id}: status={res.status.value} progress={res.progress_pct}%")

