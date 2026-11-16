"""ReconX CLI: Project Management Commands."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import or_, select

from reconx.core.database.models import Project, Target, User
from reconx.core.database.session import async_session_factory

app = typer.Typer(help="Manage reconnaissance projects")
console = Console()


@app.command("list")
def list_projects(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """List all registered projects."""

    async def _run():
        async with async_session_factory() as session:
            projects = (
                await session.scalars(select(Project).order_by(Project.created_at.desc()))
            ).all()
            if as_json:
                data = [
                    {
                        "id": p.id,
                        "name": p.name,
                        "description": p.description,
                        "status": p.status,
                        "created_at": str(p.created_at),
                    }
                    for p in projects
                ]
                console.print(json.dumps(data, indent=2))
                return

            table = Table(title="ReconX Projects")
            table.add_column("ID", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Status", style="magenta")
            table.add_column("Created At", style="white")

            for p in projects:
                table.add_row(p.id[:12] + "...", p.name, p.status, str(p.created_at)[:19])
            console.print(table)

    asyncio.run(_run())


@app.command("create")
def create_project(
    name: str = typer.Argument(..., help="Name of the project"),
    description: str = typer.Option("", "--description", "-d", help="Project description"),
):
    """Create a new reconnaissance project."""

    async def _run():
        async with async_session_factory() as session:
            user = await session.scalar(select(User).order_by(User.created_at.asc()))
            if not user:
                import hashlib
                user = User(
                    username="admin",
                    email="admin@reconx.local",
                    password_hash=hashlib.sha256(b"admin").hexdigest(),
                    role="admin",
                    is_active=True,
                )
                session.add(user)
                await session.flush()
            proj = Project(name=name, description=description, owner_id=user.id)
            session.add(proj)
            await session.commit()
            console.print(f"[bold green]✔ Created project:[/bold green] {proj.name} (ID: {proj.id})")

    asyncio.run(_run())


@app.command("show")
def show_project(
    identifier: str = typer.Argument(..., help="Project ID or Name"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Show detailed project information and associated targets."""

    async def _run():
        async with async_session_factory() as session:
            proj = await session.scalar(
                select(Project).where(or_(Project.id == identifier, Project.name == identifier))
            )
            if not proj:
                console.print(f"[bold red]❌ Project '{identifier}' not found[/bold red]")
                raise typer.Exit(code=1)

            targets = (
                await session.scalars(select(Target).where(Target.project_id == proj.id))
            ).all()

            if as_json:
                data = {
                    "id": proj.id,
                    "name": proj.name,
                    "description": proj.description,
                    "status": proj.status,
                    "created_at": str(proj.created_at),
                    "targets": [
                        {
                            "id": t.id,
                            "target": t.target,
                            "type": t.target_type,
                            "in_scope": t.in_scope,
                            "is_scope_rule": t.is_scope_rule,
                        }
                        for t in targets
                    ],
                }
                console.print(json.dumps(data, indent=2))
                return

            console.print(f"[bold cyan]Project:[/bold cyan] {proj.name} [dim]({proj.id})[/dim]")
            console.print(f"[bold]Status:[/bold] {proj.status} | [bold]Created:[/bold] {str(proj.created_at)[:19]}")
            if proj.description:
                console.print(f"[bold]Description:[/bold] {proj.description}")

            table = Table(title="Authorized Targets & Scope Rules")
            table.add_column("Target", style="green")
            table.add_column("Type", style="cyan")
            table.add_column("In Scope", style="magenta")
            table.add_column("Rule", style="yellow")

            for t in targets:
                table.add_row(t.target, t.target_type, str(t.in_scope), str(t.is_scope_rule))
            console.print(table)

    asyncio.run(_run())
