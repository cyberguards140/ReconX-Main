"""ReconX CLI — Attack Surface Intelligence and Graph Commands."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sqlalchemy import desc, select

from reconx.core.database.models import Project, User
from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.models import AttackSurfaceNode

app = typer.Typer(help="Attack Surface Intelligence Graph and Asset Correlation")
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


@app.command("overview")
def overview(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """View high-level attack surface entity and topology metrics."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            graph = AttackSurfaceGraph(db)
            surface = await graph.get_attack_surface(pid, limit=1000)

            type_counts = surface.get("type_counts", {})
            table = Table(title=f"Attack Surface Overview (Project: {pid})", border_style="cyan")
            table.add_column("Asset / Entity Type", style="bold white")
            table.add_column("Count", style="bold green")

            for k, v in sorted(type_counts.items()):
                table.add_row(k, str(v))

            table.add_section()
            table.add_row("Total Graph Nodes", str(surface.get("nodes_count", 0)), style="bold cyan")
            table.add_row("Total Graph Edges", str(surface.get("edges_count", 0)), style="bold magenta")

            console.print(table)

    asyncio.run(_run())


@app.command("graph")
def graph_dump(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    entity_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by entity type (DOMAIN, IP, HOST, ENDPOINT, etc.)"),
    limit: int = typer.Option(100, "--limit", "-l", help="Maximum nodes to fetch"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
):
    """Fetch attack-surface graph nodes and edges."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            graph = AttackSurfaceGraph(db)
            surface = await graph.get_attack_surface(pid, entity_type=entity_type, limit=limit)

            if format == "json":
                import json
                console.print(json.dumps(surface, indent=2))
                return

            table = Table(title=f"Attack Surface Graph Nodes ({surface['nodes_count']})", border_style="cyan")
            table.add_column("Type", style="bold yellow")
            table.add_column("Canonical Value", style="bold cyan")
            table.add_column("Confidence", style="green")
            table.add_column("Last Seen", style="dim white")

            for n in surface.get("nodes", [])[:limit]:
                table.add_row(
                    n.get("entity_type", ""),
                    n.get("value", ""),
                    f"{n.get('confidence_level')} ({n.get('confidence_score', 0):.2f})",
                    n.get("last_seen", "")[:19] if n.get("last_seen") else "N/A",
                )
            console.print(table)

            if surface.get("edges"):
                edge_table = Table(title=f"Attack Surface Edges ({surface['edges_count']})", border_style="magenta")
                edge_table.add_column("Relationship", style="bold magenta")
                edge_table.add_column("Source Node ID", style="dim white")
                edge_table.add_column("Target Node ID", style="dim white")
                edge_table.add_column("Confidence", style="green")

                for e in surface.get("edges", [])[:30]:
                    edge_table.add_row(
                        e.get("relationship", ""),
                        str(e.get("source", ""))[:12],
                        str(e.get("target", ""))[:12],
                        f"{e.get('confidence', 0):.2f}",
                    )
                console.print(edge_table)

    asyncio.run(_run())


@app.command("assets")
def list_assets(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    asset_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter: DOMAIN, SUBDOMAIN, IP, HOST"),
    limit: int = typer.Option(100, "--limit", "-l", help="Maximum assets to return"),
):
    """Query asset inventory with confidence levels and timestamps."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            query = select(AttackSurfaceNode).where(AttackSurfaceNode.project_id == pid)
            if asset_type:
                query = query.where(AttackSurfaceNode.entity_type == asset_type.upper())
            else:
                query = query.where(AttackSurfaceNode.entity_type.in_(["DOMAIN", "SUBDOMAIN", "IP", "HOST"]))
            query = query.order_by(desc(AttackSurfaceNode.last_seen)).limit(limit)

            res = await db.execute(query)
            nodes = res.scalars().all()

            table = Table(title=f"Asset Inventory ({len(nodes)})", border_style="green")
            table.add_column("Type", style="bold yellow")
            table.add_column("Asset Value", style="bold cyan")
            table.add_column("Scope", style="white")
            table.add_column("Confidence", style="bold green")
            table.add_column("First Seen", style="dim")
            table.add_column("Last Seen", style="dim")

            for n in nodes:
                table.add_row(
                    n.entity_type,
                    n.canonical_value,
                    n.scope,
                    f"{n.confidence_level} ({n.confidence_score:.2f})",
                    n.first_seen.strftime("%Y-%m-%d %H:%M") if n.first_seen else "N/A",
                    n.last_seen.strftime("%Y-%m-%d %H:%M") if n.last_seen else "N/A",
                )
            console.print(table)

    asyncio.run(_run())


@app.command("relationships")
def list_relationships(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    limit: int = typer.Option(100, "--limit", "-l", help="Maximum relationships to return"),
):
    """List discovered topology relationships between assets."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            graph = AttackSurfaceGraph(db)
            surface = await graph.get_attack_surface(pid, limit=limit)

            edges = surface.get("edges", [])
            table = Table(title=f"Asset Relationships ({len(edges)})", border_style="magenta")
            table.add_column("Source", style="bold cyan")
            table.add_column("Relationship", style="bold magenta")
            table.add_column("Target", style="bold cyan")
            table.add_column("Confidence", style="green")
            table.add_column("Source System", style="dim")

            for e in edges[:limit]:
                table.add_row(
                    str(e.get("source", ""))[:16],
                    e.get("relationship", ""),
                    str(e.get("target", ""))[:16],
                    f"{e.get('confidence', 0):.2f}",
                    e.get("source_system", ""),
                )
            console.print(table)

    asyncio.run(_run())


@app.command("technologies")
def list_technologies(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """List fingerprinted technologies across discovered infrastructure."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            stmt = select(AttackSurfaceNode).where(
                AttackSurfaceNode.project_id == pid,
                AttackSurfaceNode.entity_type == "TECHNOLOGY",
            ).order_by(AttackSurfaceNode.canonical_value)
            res = await db.execute(stmt)
            nodes = res.scalars().all()

            if not nodes:
                console.print("[yellow]No technologies recorded in project graph.[/yellow]")
                return

            table = Table(title=f"Fingerprinted Technologies ({len(nodes)})", border_style="cyan")
            table.add_column("Technology", style="bold green")
            table.add_column("Confidence", style="cyan")
            table.add_column("First Observed", style="dim white")

            for n in nodes:
                table.add_row(
                    n.canonical_value,
                    f"{n.confidence_level} ({n.confidence_score:.2f})",
                    n.first_seen.strftime("%Y-%m-%d %H:%M") if n.first_seen else "N/A",
                )
            console.print(table)

    asyncio.run(_run())


@app.command("neighborhood")
def get_neighborhood(
    node_id: str = typer.Argument(..., help="Node ID or canonical value"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    max_depth: int = typer.Option(2, "--depth", "-d", help="Traversal depth (1-4)"),
):
    """Inspect local neighborhood subgraph surrounding an asset or entity."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            graph = AttackSurfaceGraph(db)
            subgraph = await graph.get_neighborhood(pid, node_id, max_depth=max_depth)

            console.print(Panel(
                f"[bold white]Seed Node:[/bold white] {subgraph.get('seed_node_id')}\n"
                f"[bold white]Depth:[/bold white] {subgraph.get('max_depth')}\n"
                f"[bold white]Reachable Nodes:[/bold white] {len(subgraph.get('nodes', []))}\n"
                f"[bold white]Connected Edges:[/bold white] {len(subgraph.get('edges', []))}",
                title="[bold cyan]Neighborhood Subgraph[/bold cyan]",
                border_style="cyan",
            ))

            if subgraph.get("nodes"):
                table = Table(title="Connected Subgraph Entities", border_style="cyan")
                table.add_column("Entity ID", style="dim")
                table.add_column("Type", style="bold yellow")
                table.add_column("Value", style="bold cyan")

                for n in subgraph.get("nodes", []):
                    table.add_row(n.get("id", "")[:12], n.get("entity_type", ""), n.get("value", ""))
                console.print(table)

    asyncio.run(_run())
