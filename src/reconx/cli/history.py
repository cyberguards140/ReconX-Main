"""ReconX CLI — Historical Intelligence and Snapshot Diff Commands."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sqlalchemy import select

from reconx.core.database.models import Project, User
from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.historical import HistoricalIntelligenceEngine

app = typer.Typer(help="Historical Snapshots, Delta Tracking, and Timeline Analytics")
console = Console()


async def _get_project_id(db, project_id: Optional[str]) -> str:
    if project_id:
        return project_id
    proj = await db.scalar(select(Project).order_by(Project.created_at.desc()))
    if not proj:
        user = await db.scalar(select(User).order_by(User.created_at.asc()))
        if not user:
            import hashlib
            user = User(
                username="admin",
                email="admin@reconx.local",
                password_hash=hashlib.sha256(b"admin").hexdigest(),
                role="admin",
                is_active=True,
            )
            db.add(user)
            await db.flush()
        new_proj = Project(name="Default Workspace", owner_id=user.id)
        db.add(new_proj)
        await db.commit()
        await db.refresh(new_proj)
        return new_proj.id
    return proj.id


@app.command("snapshot")
def create_snapshot(
    label: Optional[str] = typer.Option(None, "--label", "-l", help="Friendly label for point-in-time snapshot"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """Capture an immutable point-in-time snapshot of the attack surface graph."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            engine = HistoricalIntelligenceEngine(db)
            snap = await engine.create_snapshot(pid, label=label)

            console.print(Panel(
                f"[bold white]Snapshot ID:[/bold white] {snap.id}\n"
                f"[bold white]Project ID:[/bold white] {snap.project_id}\n"
                f"[bold white]Label:[/bold white] {snap.label}\n"
                f"[bold white]Nodes Captured:[/bold white] [bold green]{snap.nodes_count}[/bold green]\n"
                f"[bold white]Edges Captured:[/bold white] [bold green]{snap.edges_count}[/bold green]\n"
                f"[bold white]Timestamp:[/bold white] {snap.created_at}",
                title="[bold green]Snapshot Successfully Created[/bold green]",
                border_style="green",
            ))

    asyncio.run(_run())


@app.command("list")
def list_snapshots(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    limit: int = typer.Option(20, "--limit", "-m", help="Maximum snapshots to display"),
):
    """List historical snapshots recorded for the project."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            engine = HistoricalIntelligenceEngine(db)
            snapshots = await engine.list_snapshots(pid, limit=limit)

            if not snapshots:
                console.print("[yellow]No snapshots recorded for this project yet. Use 'reconx history snapshot' to create one.[/yellow]")
                return

            table = Table(title=f"Historical Snapshots ({len(snapshots)})", border_style="cyan")
            table.add_column("Snapshot ID", style="bold cyan")
            table.add_column("Label", style="bold white")
            table.add_column("Nodes", style="green")
            table.add_column("Edges", style="magenta")
            table.add_column("Created At", style="dim")

            for s in snapshots:
                table.add_row(
                    s.get("id", "")[:12],
                    s.get("label", ""),
                    str(s.get("nodes_count", 0)),
                    str(s.get("edges_count", 0)),
                    s.get("created_at", "")[:19] if s.get("created_at") else "N/A",
                )
            console.print(table)

    asyncio.run(_run())


@app.command("compare")
def compare_snapshots(
    base_id: str = typer.Argument(..., help="Baseline snapshot ID"),
    compare_id: str = typer.Argument(..., help="Comparison snapshot ID"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
):
    """Perform differential analysis between two point-in-time snapshots."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            engine = HistoricalIntelligenceEngine(db)
            try:
                diff = await engine.compare_snapshots(pid, base_id, compare_id)
            except ValueError as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                return

            if format == "json":
                import json
                console.print(json.dumps(diff, indent=2))
                return

            summary = diff.get("diff_summary", {})
            console.print(Panel(
                f"[bold white]Baseline Snapshot:[/bold white] {diff.get('base_snapshot', {}).get('label')}\n"
                f"[bold white]Comparison Snapshot:[/bold white] {diff.get('compare_snapshot', {}).get('label')}\n"
                f"[bold green]New Nodes Discovered:[/bold green] {summary.get('total_new_nodes', 0)}\n"
                f"[bold red]Disappeared / Unobserved Nodes:[/bold red] {summary.get('total_disappeared_nodes', 0)}\n"
                f"[bold cyan]Retained Nodes:[/bold cyan] {summary.get('retained_nodes', 0)}",
                title="[bold cyan]Snapshot Differential Analysis[/bold cyan]",
                border_style="cyan",
            ))

            new_disc = diff.get("new_discoveries", {})
            if any(new_disc.values()):
                table = Table(title="New Discoveries in Comparison Snapshot", border_style="green")
                table.add_column("Type", style="bold yellow")
                table.add_column("Asset / Value", style="bold green")

                for n in new_disc.get("assets", []):
                    table.add_row(n.get("entity_type", "ASSET"), n.get("canonical_value", ""))
                for s in new_disc.get("services", []):
                    table.add_row("SERVICE", s.get("canonical_value", ""))
                for ep in new_disc.get("endpoints", []):
                    table.add_row("ENDPOINT", ep.get("canonical_value", ""))
                for t in new_disc.get("technologies", []):
                    table.add_row("TECHNOLOGY", t.get("canonical_value", ""))

                console.print(table)

    asyncio.run(_run())


@app.command("timeline")
def view_timeline(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    limit: int = typer.Option(50, "--limit", "-m", help="Maximum events to display"),
):
    """View chronological stream of reconnaissance observations and discoveries."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            engine = HistoricalIntelligenceEngine(db)
            events = await engine.get_project_timeline(pid, limit=limit)

            if not events:
                console.print("[dim]No historical reconnaissance events found.[/dim]")
                return

            table = Table(title=f"Chronological Reconnaissance Timeline ({len(events)})", border_style="cyan")
            table.add_column("Timestamp", style="dim white")
            table.add_column("Event", style="bold green")
            table.add_column("Observed Asset / Entity", style="bold cyan")
            table.add_column("Confidence", style="yellow")
            table.add_column("Source Tool", style="dim")

            for ev in events:
                table.add_row(
                    ev.get("timestamp", "")[:19] if ev.get("timestamp") else "N/A",
                    ev.get("event_type", ""),
                    ev.get("value", ""),
                    ev.get("confidence", ""),
                    ev.get("source", ""),
                )
            console.print(table)

    asyncio.run(_run())


@app.command("evolution-bridge")
def bridge_stage45(
    base_id: str = typer.Argument(..., help="Stage 7 Baseline snapshot ID"),
    compare_id: str = typer.Argument(..., help="Stage 7 Comparison snapshot ID"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    dry_run: bool = typer.Option(True, "--dry-run/--apply", help="Preview Stage 45 diff without persisting"),
    json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output"),
):
    """Bridge two Stage 7 snapshots into Stage 45's full Historical Evolution Engine."""
    async def _run():
        import json as _json

        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            engine = HistoricalIntelligenceEngine(db)
            try:
                res = await engine.bridge_to_stage45_comparison(pid, base_id, compare_id, dry_run=dry_run)
            except ValueError as e:
                console.print(f"[bold red]Error:[/bold red] {e}")
                raise typer.Exit(code=1)
            if json_out:
                console.print(_json.dumps(res, indent=2, default=str))
                return
            cmp_d = res["comparison"]
            console.print(
                f"Stage 7->45 Bridge Comparison [cyan]{cmp_d['comparison_id']}[/cyan]: "
                f"total_changes={cmp_d['total_changes']} warnings={len(res.get('warnings', []))}"
            )

    asyncio.run(_run())
