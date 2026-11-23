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
from reconx.core.intelligence.enums import (
    AssetStatus,
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.history import TemporalIntelligenceEngine
from reconx.core.intelligence.models import AttackSurfaceNode
from reconx.core.intelligence.query import IntelligenceQueryService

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


@app.command("types")
def show_types():
    """List canonical reconnaissance asset types, observation types, and relationships."""
    table = Table(title="Canonical Intelligence Registries", border_style="cyan")
    table.add_column("Registry", style="bold yellow")
    table.add_column("Available Canonical Members", style="white")

    table.add_row("Asset Types", ", ".join(e.value for e in AssetType))
    table.add_row("Observation Types", ", ".join(e.value for e in ObservationType))
    table.add_row("Relationship Types", ", ".join(e.value for e in RelationshipType))
    table.add_row("Asset Statuses", ", ".join(e.value for e in AssetStatus))
    table.add_row("Confidence Levels", ", ".join(e.value for e in ConfidenceLevel))

    console.print(table)


@app.command("observations")
def list_observations(
    asset_id: Optional[str] = typer.Option(None, "--asset", "-a", help="Asset ID"),
    canonical_id: Optional[str] = typer.Option(None, "--canonical", "-c", help="Canonical ID (URN)"),
    obs_type: Optional[str] = typer.Option(None, "--type", "-t", help="Observation Type"),
    tool: Optional[str] = typer.Option(None, "--tool", help="Source Tool ID"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    limit: int = typer.Option(50, "--limit", "-l", help="Max observations to display"),
):
    """View time-aware, evidence-backed observations."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            service = IntelligenceQueryService(db)
            res = await service.query_observations(
                project_id=pid,
                asset_id=asset_id,
                canonical_id=canonical_id,
                observation_type=obs_type,
                source_tool_id=tool,
                limit=limit,
            )

            table = Table(title=f"Unified Observations (Total: {res['total']})", border_style="cyan")
            table.add_column("ID", style="dim", max_width=12)
            table.add_column("Canonical ID", style="bold yellow")
            table.add_column("Type", style="cyan")
            table.add_column("Observed Value", style="white")
            table.add_column("Tool", style="magenta")
            table.add_column("Confidence", style="green")
            table.add_column("Last Observed", style="dim")

            for o in res.get("observations", []):
                table.add_row(
                    o["id"][:10],
                    o["canonical_id"],
                    o["observation_type"],
                    o["observed_value"][:40],
                    o["source_tool_id"],
                    f"{o['confidence']} ({o['confidence_score']:.1f})",
                    o["last_observed_at"][:19] if o["last_observed_at"] else "-",
                )
            console.print(table)

    asyncio.run(_run())


@app.command("provenance")
def show_provenance(
    observation_id: Optional[str] = typer.Option(None, "--observation", "-o", help="Observation ID"),
    asset_id: Optional[str] = typer.Option(None, "--asset", "-a", help="Asset ID"),
    verify_id: Optional[str] = typer.Option(None, "--verify", "-v", help="Verify raw evidence SHA-256 for provenance ID"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """Inspect immutable provenance lineage, parameter fingerprints, and evidence digests."""
    async def _run():
        async with async_session_factory() as db:
            service = IntelligenceQueryService(db)
            if verify_id:
                ver = await service.verify_provenance_evidence(verify_id)
                if ver.get("verified"):
                    console.print(f"[bold green]✓ Evidence verified for {verify_id}[/bold green] (SHA-256: {ver.get('computed_sha256')})")
                else:
                    console.print(f"[bold red]✗ Evidence verification failed for {verify_id}: {ver.get('error', 'Checksum mismatch')}[/bold red]")
                return

            pid = await _get_project_id(db, project_id)
            records = await service.get_provenance_lineage(
                project_id=pid,
                observation_id=observation_id,
                asset_id=asset_id,
            )

            table = Table(title=f"Provenance Lineage Records ({len(records)})", border_style="cyan")
            table.add_column("Provenance ID", style="dim", max_width=12)
            table.add_column("Tool", style="bold magenta")
            table.add_column("Method", style="cyan")
            table.add_column("Param Fingerprint", style="yellow", max_width=16)
            table.add_column("Evidence SHA-256", style="white", max_width=16)
            table.add_column("Recorded At", style="dim")

            for p in records:
                table.add_row(
                    p["id"][:10],
                    f"{p['source_tool']} ({p['source_tool_version'] or 'v?'})",
                    p["collection_method"],
                    p["parameter_fingerprint"][:12] + "..." if p["parameter_fingerprint"] else "-",
                    p["raw_evidence_sha256"][:12] + "..." if p["raw_evidence_sha256"] else "-",
                    p["recorded_at"][:19] if p["recorded_at"] else "-",
                )
            console.print(table)

    asyncio.run(_run())


@app.command("diff")
def diff_executions(
    exec_1: str = typer.Argument(..., help="Baseline execution ID"),
    exec_2: str = typer.Argument(..., help="Comparison execution ID"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """Compute differential intelligence comparison between two tool executions."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            engine = TemporalIntelligenceEngine(db)
            diff = await engine.compare_executions(pid, exec_1, exec_2)

            counts = diff["counts"]
            console.print(Panel(
                f"[bold white]Baseline Exec:[/bold white] {exec_1} ({counts['baseline_observations']} obs)\n"
                f"[bold white]Comparison Exec:[/bold white] {exec_2} ({counts['comparison_observations']} obs)\n\n"
                f"[bold green]Added Assets:[/bold green] {counts['added_assets']}\n"
                f"[bold red]Missing Assets:[/bold red] {counts['missing_assets']}\n"
                f"[bold yellow]Changed Assets:[/bold yellow] {counts['changed_assets']}\n"
                f"[bold blue]Unchanged Assets:[/bold blue] {counts['unchanged_assets']}",
                title="[bold cyan]Execution Differential Analysis[/bold cyan]",
                border_style="cyan",
            ))

            if diff["added_assets"]:
                t_add = Table(title="[bold green]Added Assets[/bold green]", border_style="green")
                t_add.add_column("Canonical ID", style="bold white")
                t_add.add_column("Type", style="yellow")
                t_add.add_column("Observed Value", style="cyan")
                for a in diff["added_assets"][:20]:
                    t_add.add_row(a["canonical_id"], a["observation_type"], a["observed_value"][:40])
                console.print(t_add)

    asyncio.run(_run())


@app.command("traverse")
def traverse_topology(
    canonical_id: str = typer.Argument(..., help="Root canonical URN (e.g. domain:example.com)"),
    depth: int = typer.Option(2, "--depth", "-d", help="Traversal depth (1-4)"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """Depth-bounded breadth-first graph traversal from a root canonical entity."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            service = IntelligenceQueryService(db)
            res = await service.traverse_graph(
                project_id=pid,
                start_canonical_id=canonical_id,
                max_depth=depth,
            )
            if "error" in res:
                console.print(f"[bold red]{res['error']}[/bold red]")
                return

            console.print(Panel(
                f"[bold white]Root Entity:[/bold white] {canonical_id}\n"
                f"[bold white]Max Depth:[/bold white] {depth}\n"
                f"[bold white]Reachable Nodes:[/bold white] {res['nodes_count']}\n"
                f"[bold white]Connecting Edges:[/bold white] {res['edges_count']}",
                title="[bold cyan]Depth-Bounded Traversal Result[/bold cyan]",
                border_style="cyan",
            ))

            table = Table(title="Visited Nodes", border_style="cyan")
            table.add_column("Depth", style="bold yellow")
            table.add_column("Type", style="magenta")
            table.add_column("Canonical ID", style="bold white")
            table.add_column("Scope", style="green")

            for n in res.get("nodes", []):
                table.add_row(str(n.get("depth", 0)), n.get("entity_type", ""), n.get("canonical_id", ""), n.get("scope", ""))
            console.print(table)

    asyncio.run(_run())
