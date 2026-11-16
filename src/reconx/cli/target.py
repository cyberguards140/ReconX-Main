"""ReconX CLI: Target and Scope Management Commands."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import or_, select

from reconx.core.database.models import Project, Target
from reconx.core.database.session import async_session_factory
from reconx.core.scope import normalize_target

app = typer.Typer(help="Manage authorized targets and scope boundaries")
console = Console()


async def _resolve_project(session, project_name_or_id: Optional[str]) -> Optional[Project]:
    if project_name_or_id:
        return await session.scalar(
            select(Project).where(or_(Project.id == project_name_or_id, Project.name == project_name_or_id))
        )
    return await session.scalar(select(Project).order_by(Project.created_at.desc()))


@app.command("add")
def target_add(
    target: str = typer.Argument(..., help="Domain, IP, CIDR, or URL to add"),
    project: Optional[str] = typer.Option(None, "--project", "-p", help="Project name or ID"),
    target_type: Optional[str] = typer.Option(None, "--type", "-t", help="Target type (domain, ip, cidr, url)"),
    in_scope: bool = typer.Option(True, "--in-scope/--out-of-scope", help="Whether target is in scope"),
    is_rule: bool = typer.Option(False, "--is-rule", "-r", help="Treat as wildcard scope rule"),
):
    """Add an authorized target or scope rule to a project."""

    async def _run():
        async with async_session_factory() as session:
            proj = await _resolve_project(session, project)
            if not proj:
                console.print("[bold red]❌ No active project found. Create one first with 'reconx project create <name>'[/bold red]")
                raise typer.Exit(code=1)

            norm = normalize_target(target, allow_wildcard=is_rule)
            t_type = target_type or norm.target_type

            new_target = Target(
                id=f"tgt_{uuid.uuid4().hex[:10]}",
                project_id=proj.id,
                target=target,
                target_type=t_type,
                normalized_value=norm.value,
                in_scope=in_scope,
                is_scope_rule=is_rule,
            )
            session.add(new_target)
            await session.commit()
            console.print(
                f"[bold green]✔ Added target:[/bold green] {target} ({t_type}) to project '{proj.name}' "
                f"[dim](In Scope: {in_scope})[/dim]"
            )

    asyncio.run(_run())


@app.command("list")
def target_list(
    project: Optional[str] = typer.Option(None, "--project", "-p", help="Filter by project name or ID"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """List all authorized targets and scope rules."""

    async def _run():
        async with async_session_factory() as session:
            proj = await _resolve_project(session, project)
            stmt = select(Target)
            if proj:
                stmt = stmt.where(Target.project_id == proj.id)
            targets = (await session.scalars(stmt)).all()

            if as_json:
                data = [
                    {
                        "id": t.id,
                        "project_id": t.project_id,
                        "target": t.target,
                        "type": t.target_type,
                        "normalized": t.normalized_value,
                        "in_scope": t.in_scope,
                        "is_scope_rule": t.is_scope_rule,
                    }
                    for t in targets
                ]
                console.print(json.dumps(data, indent=2))
                return

            title = f"Authorized Targets ({proj.name if proj else 'All Projects'})"
            table = Table(title=title)
            table.add_column("Target", style="green")
            table.add_column("Type", style="cyan")
            table.add_column("Normalized", style="white")
            table.add_column("In Scope", style="magenta")
            table.add_column("Rule", style="yellow")

            for t in targets:
                table.add_row(t.target, t.target_type, t.normalized_value or "", str(t.in_scope), str(t.is_scope_rule))
            console.print(table)

    asyncio.run(_run())


@app.command("show")
def target_show(
    target_value: str = typer.Argument(..., help="Target value to look up"),
    project: Optional[str] = typer.Option(None, "--project", "-p", help="Filter by project"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Show details for a specific target."""

    async def _run():
        async with async_session_factory() as session:
            proj = await _resolve_project(session, project)
            stmt = select(Target).where(or_(Target.target == target_value, Target.normalized_value == target_value))
            if proj:
                stmt = stmt.where(Target.project_id == proj.id)
            tgt = await session.scalar(stmt)
            if not tgt:
                console.print(f"[bold red]❌ Target '{target_value}' not found[/bold red]")
                raise typer.Exit(code=1)

            if as_json:
                console.print(
                    json.dumps(
                        {
                            "id": tgt.id,
                            "project_id": tgt.project_id,
                            "target": tgt.target,
                            "type": tgt.target_type,
                            "normalized": tgt.normalized_value,
                            "in_scope": tgt.in_scope,
                            "is_scope_rule": tgt.is_scope_rule,
                        },
                        indent=2,
                    )
                )
                return

            console.print(f"[bold green]Target:[/bold green] {tgt.target} [dim]({tgt.id})[/dim]")
            console.print(f"[bold]Type:[/bold] {tgt.target_type}")
            console.print(f"[bold]Normalized:[/bold] {tgt.normalized_value}")
            console.print(f"[bold]In Scope:[/bold] {tgt.in_scope}")
            console.print(f"[bold]Is Scope Rule:[/bold] {tgt.is_scope_rule}")

    asyncio.run(_run())


@app.command("scope")
def target_scope(
    project: Optional[str] = typer.Option(None, "--project", "-p", help="Project name or ID"),
):
    """Display the authorized scope boundaries for a project."""

    async def _run():
        async with async_session_factory() as session:
            proj = await _resolve_project(session, project)
            if not proj:
                console.print("[bold red]❌ No project found[/bold red]")
                raise typer.Exit(code=1)

            targets = (
                await session.scalars(select(Target).where(Target.project_id == proj.id))
            ).all()

            includes = [t.target for t in targets if t.in_scope]
            excludes = [t.target for t in targets if not t.in_scope]

            console.print(f"[bold cyan]Scope Boundaries for Project:[/bold cyan] {proj.name}")
            console.print("[bold green]Included Scope Targets / Rules:[/bold green]")
            if includes:
                for inc in includes:
                    console.print(f"  [green]• {inc}[/green]")
            else:
                console.print("  [dim]None specified (open to defined targets)[/dim]")

            console.print("[bold red]Excluded Targets / Blacklist:[/bold red]")
            if excludes:
                for exc in excludes:
                    console.print(f"  [red]• {exc}[/red]")
            else:
                console.print("  [dim]None specified[/dim]")

    asyncio.run(_run())
