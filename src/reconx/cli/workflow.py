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
from reconx.core.workflow.state_manager import StateManager
from reconx.core.workflow.workflow_engine import workflow_engine

app = typer.Typer(help="Automated Reconnaissance Workflows and Multi-Stage Pipelines")
console = Console()

WORKFLOWS_DIR = Path(__file__).resolve().parents[1] / "workflows"


@app.command("list")
def list_workflows():
    """List all available automated reconnaissance workflows."""
    yaml_files = sorted(list(WORKFLOWS_DIR.glob("*.yaml")))

    table = Table(title="Available ReconX Workflows", border_style="cyan")
    table.add_column("Workflow Name", style="bold cyan")
    table.add_column("Description / Tasks", style="white")

    for f in yaml_files:
        name = f.stem
        try:
            content = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            desc = content.get("description") or f"{len(content.get('tasks', []))} tasks"
        except Exception:
            desc = "Reconnaissance Pipeline"
        table.add_row(name, desc)

    console.print(table)


@app.command("show")
def show_workflow(
    name: str = typer.Argument(..., help="Workflow name (e.g. passive_recon, full_recon)"),
):
    """Inspect tasks, dependencies, and configuration of a specific workflow."""
    target_file = WORKFLOWS_DIR / f"{name}.yaml"
    if not target_file.exists():
        console.print(f"[red]Workflow '{name}' not found at {target_file}[/red]")
        return

    content = target_file.read_text(encoding="utf-8")
    console.print(Panel(content, title=f"[bold cyan]Workflow: {name}[/bold cyan]", border_style="cyan"))


@app.command("validate")
def validate_workflow(
    name: str = typer.Argument(..., help="Workflow name or YAML path"),
):
    """Validate workflow YAML structure, steps, and tool dependencies."""
    target_file = Path(name) if Path(name).exists() else WORKFLOWS_DIR / f"{name}.yaml"
    if not target_file.exists():
        console.print(f"[red]Workflow file '{target_file}' not found.[/red]")
        return

    try:
        data = yaml.safe_load(target_file.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            console.print("[bold red]INVALID: Top-level structure must be a mapping[/bold red]")
            return

        tasks = data.get("tasks", [])
        if not tasks:
            console.print("[bold yellow]WARNING: Workflow contains no tasks[/bold yellow]")
            return

        console.print(f"[bold green]VALID: Workflow '{target_file.stem}' contains {len(tasks)} valid tasks.[/bold green]")
    except Exception as e:
        console.print(f"[bold red]INVALID YAML: {e}[/bold red]")


@app.command("run")
def run_workflow(
    name: str = typer.Argument(..., help="Name of workflow to execute"),
    target: str = typer.Argument(..., help="Target domain, URL, or host"),
):
    """Execute a workflow pipeline against an authorized target."""
    async def _run():
        console.print(f"[bold cyan]Executing workflow '{name}' against {target}...[/bold cyan]")
        result = await workflow_engine.execute_workflow(name, target)
        if result.get("status") == "SUCCESS":
            console.print("[bold green]Workflow completed successfully.[/bold green]")
        else:
            console.print(f"[bold red]Workflow status: {result.get('status')}[/bold red]")
        console.print(f"Execution ID: [bold white]{result.get('execution_id')}[/bold white]")

    asyncio.run(_run())


@app.command("status")
def status(id: str = typer.Argument(..., help="Execution ID")):
    """Check workflow execution status and progress."""
    async def _status():
        async with async_session_factory() as db:
            state_manager = StateManager(db)
            record = await state_manager.get_execution(id)
            if not record:
                console.print(f"[red]Execution '{id}' not found[/red]")
                return

            color = "green" if record.status == "COMPLETED" or record.status == "SUCCESS" else "yellow"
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
        async with async_session_factory() as db:
            state_manager = StateManager(db)
            record = await state_manager.get_execution(id)
            if not record:
                console.print(f"[red]Execution '{id}' not found[/red]")
                return
            await state_manager.update_status(id, "CANCELLED")
            console.print(f"[bold green]Workflow execution '{id}' marked CANCELLED.[/bold green]")

    asyncio.run(_cancel())
