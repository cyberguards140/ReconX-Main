"""
ReconX Stage 22 — Network Relationship Mapping & Infrastructure Topology CLI Commands.
Provides command-line interfaces for topology view generation, bounded neighborhood traversal,
dependency & single point of failure analysis, historical comparisons, and relationship catalog inspection.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.topology.models import (
    TopologyGraphQuery,
    TopologyViewType,
)
from reconx.core.topology.service import topology_service

app = typer.Typer(
    name="topology",
    help="Network relationship mapping, infrastructure topology & asset graph intelligence",
    no_args_is_help=True,
)
console = Console()


@app.command("view")
def view_cmd(
    target: str = typer.Argument(..., help="Target domain, hostname, or IP address"),
    view_type: str = typer.Option("full", "-v", "--view", help="View type: full, domain, network, service, certificate, cloud, email"),
    project: str = typer.Option("default", "-p", "--project", help="Project workspace identifier"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Generate specialized infrastructure topology view for target asset."""
    vt_str = view_type.strip().upper()
    try:
        vt = TopologyViewType(vt_str)
    except ValueError:
        console.print(f"[bold red]Invalid view type '{view_type}'.[/bold red] Choices: full, domain, network, service, certificate, cloud, email")
        raise typer.Exit(code=1)

    if not json_out:
        console.print(f"[bold cyan]Generating {vt.value} Topology for:[/bold cyan] {target} [dim](project: {project})[/dim]")

    try:
        view = asyncio.run(
            topology_service.get_topology_view(
                target=target,
                view_type=vt,
                project_id=project,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Topology view error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        print(view.model_dump_json(indent=2))
        return

    # Render Summary Table
    table = Table(title=f"Topology Summary: {target} ({view.view_type.value})", border_style="cyan")
    table.add_column("Metric", style="bold white")
    table.add_column("Count", style="green")

    table.add_row("Total Nodes (Assets)", str(view.nodes_count))
    table.add_row("Total Edges (Relationships)", str(view.edges_count))
    table.add_row("External Dependencies", str(len(view.dependencies)))

    console.print(table)

    # Node Distribution Table
    if view.type_counts:
        node_tbl = Table(title="Asset Node Distribution", border_style="blue")
        node_tbl.add_column("Entity Type", style="bold yellow")
        node_tbl.add_column("Count", style="green")
        for ent_type, cnt in sorted(view.type_counts.items()):
            node_tbl.add_row(ent_type, str(cnt))
        console.print(node_tbl)

    # Relationship Distribution Table
    if view.relationship_counts:
        rel_tbl = Table(title="Relationship Edge Distribution", border_style="magenta")
        rel_tbl.add_column("Relationship Type", style="bold cyan")
        rel_tbl.add_column("Count", style="green")
        for r_type, cnt in sorted(view.relationship_counts.items()):
            rel_tbl.add_row(r_type, str(cnt))
        console.print(rel_tbl)

    # Dependencies Table
    if view.dependencies:
        dep_tbl = Table(title="Identified Dependencies & SPOFs", border_style="red")
        dep_tbl.add_column("Source Asset", style="bold white")
        dep_tbl.add_column("Upstream Provider", style="yellow")
        dep_tbl.add_column("Type", style="cyan")
        dep_tbl.add_column("Critical / SPOF", style="bold red")
        dep_tbl.add_column("Evidence", style="dim white")

        for d in view.dependencies:
            dep_tbl.add_row(
                d.source_asset,
                d.provider_asset,
                d.dependency_type,
                "YES (SPOF)" if d.is_critical else "No (Redundant)",
                d.evidence[:60] + "..." if len(d.evidence) > 60 else d.evidence,
            )
        console.print(dep_tbl)


@app.command("neighborhood")
def neighborhood_cmd(
    seed: str = typer.Argument(..., help="Seed node canonical ID or label (e.g. domain:example.com or 192.0.2.1)"),
    depth: int = typer.Option(2, "-d", "--depth", min=1, max=5, help="Traversal depth (1-5 hops)"),
    direction: str = typer.Option("both", "--direction", help="Traversal direction: in, out, both"),
    max_nodes: int = typer.Option(100, "--max-nodes", help="Max nodes in neighborhood"),
    min_confidence: float = typer.Option(0.1, "--min-conf", help="Minimum edge confidence score"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Traverse bounded BFS neighborhood around a seed asset."""
    if not json_out:
        console.print(f"[bold cyan]Exploring Topology Neighborhood for Seed:[/bold cyan] {seed} [dim](depth: {depth}, dir: {direction})[/dim]")

    query = TopologyGraphQuery(
        seed_asset=seed,
        max_depth=depth,
        direction=direction,
        max_nodes=max_nodes,
        min_confidence=min_confidence,
    )

    try:
        view = asyncio.run(topology_service.query_neighborhood(seed_id=seed, query=query))
    except Exception as e:
        console.print(f"[bold red]Neighborhood error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        print(view.model_dump_json(indent=2))
        return

    table = Table(title=f"Neighborhood Graph for {seed}", border_style="cyan")
    table.add_column("Node ID", style="bold white")
    table.add_column("Entity Type", style="cyan")
    table.add_column("Label", style="green")
    table.add_column("Scope", style="yellow")
    table.add_column("Confidence", style="magenta")

    for n in view.nodes[:30]:
        table.add_row(n.id, n.entity_type, n.label, n.scope, f"{n.confidence_score:.2f}")

    console.print(table)
    if len(view.nodes) > 30:
        console.print(f"[dim]Showing 30 of {len(view.nodes)} total nodes. Use --json for complete payload.[/dim]")


@app.command("dependencies")
def dependencies_cmd(
    target: str = typer.Argument(..., help="Target domain or hostname"),
    dep_type: Optional[str] = typer.Option(None, "-t", "--type", help="Filter dependency type: dns, cdn, mail, hosting, certificate"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Analyze external architectural dependencies and single points of failure (SPOFs)."""
    if not json_out:
        console.print(f"[bold cyan]Analyzing Upstream Dependencies for:[/bold cyan] {target}")

    try:
        deps = asyncio.run(topology_service.get_dependencies(target=target, filter_type=dep_type))
    except Exception as e:
        console.print(f"[bold red]Dependency analysis error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        print(json.dumps([d.model_dump(mode="json") for d in deps], indent=2))
        return

    table = Table(title=f"Infrastructure Dependencies for {target}", border_style="red")
    table.add_column("Source Asset", style="bold white")
    table.add_column("Upstream Provider", style="yellow")
    table.add_column("Type", style="cyan")
    table.add_column("SPOF Status", style="bold red")
    table.add_column("Observed Evidence", style="dim white")

    for d in deps:
        spof_text = "[bold red]CRITICAL (SPOF)[/bold red]" if d.is_critical else "[green]Redundant[/green]"
        table.add_row(
            d.source_asset,
            d.provider_asset,
            d.dependency_type,
            spof_text,
            d.evidence,
        )

    console.print(table)


@app.command("compare")
def compare_cmd(
    target: str = typer.Argument(..., help="Target domain or hostname"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON comparison"),
):
    """Compare current target topology against previous recorded baseline."""
    if not json_out:
        console.print(f"[bold cyan]Comparing Topology Deltas for:[/bold cyan] {target}")

    try:
        comparison = topology_service.compare_history(target=target)
    except Exception as e:
        console.print(f"[bold red]Comparison error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        print(comparison.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold white]{comparison.summary}[/bold white]", title="Topology Delta Summary", border_style="cyan"))

    table = Table(border_style="cyan")
    table.add_column("Metric", style="bold white")
    table.add_column("Value", style="green")

    table.add_row("Added Assets", f"+{comparison.added_nodes_count}")
    table.add_row("Removed Assets", f"-{comparison.removed_nodes_count}")
    table.add_row("Added Relationships", f"+{comparison.added_edges_count}")
    table.add_row("Removed Relationships", f"-{comparison.removed_edges_count}")

    console.print(table)


@app.command("catalogue")
def catalogue_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON catalog"),
):
    """Display the authoritative catalog of all supported relationship types."""
    catalogue = topology_service.get_relationship_catalogue()

    if json_out:
        print(json.dumps(catalogue, indent=2))
        return

    table = Table(title="Authoritative Topology Relationship Catalog (Stage 22)", border_style="cyan")
    table.add_column("Relationship Type", style="bold cyan")
    table.add_column("Display Name", style="bold white")
    table.add_column("Direction", style="yellow")
    table.add_column("Provenance", style="green")
    table.add_column("Dependency", style="magenta")
    table.add_column("Views", style="dim white")

    for entry in catalogue:
        dep_str = "YES" if entry["is_dependency"] else "NO"
        table.add_row(
            entry["relationship_type"],
            entry["display_name"],
            entry["direction"],
            entry["provenance"],
            dep_str,
            ", ".join(entry["views"]),
        )

    console.print(table)
    console.print(f"[bold green]Total Supported Relationship Types:[/bold green] {len(catalogue)}")


@app.command("export")
def export_cmd(
    target: str = typer.Argument(..., help="Target domain, hostname, or IP address"),
    view: str = typer.Option("full", "-v", "--view", help="View type: full, domain, network, service, certificate, cloud, email"),
    output: Optional[str] = typer.Option(None, "-o", "--output", help="Output file path"),
):
    """Export target infrastructure topology to JSON file or stdout."""
    vt = TopologyViewType(view.strip().upper())
    data = topology_service.export_topology(target=target, view_type=vt)

    json_str = json.dumps(data, indent=2, default=str)
    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(json_str)
        console.print(f"[bold green]Successfully exported topology to:[/bold green] {output}")
    else:
        print(json_str)


@app.command("explorer-bridge")
def explorer_bridge_cmd(
    target: str = typer.Argument(..., help="Target scope for unified Stage 46 projection"),
    projection: str = typer.Option("domain_infrastructure", "--projection", "-p"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON output"),
):
    """Project Stage 22 + Stage 44/43/7 topology through Stage 46's Graph Explorer engine."""
    from reconx.core.graph_explorer import graph_explorer_service

    res = graph_explorer_service.query_graph(
        workspace_id=workspace,
        explicit_overrides={"target_scope": target, "projection": projection},
        actor="cli-topology-bridge",
    )
    if json_out:
        print(json.dumps(res, indent=2, default=str))
        return
    console.print(
        f"[cyan]Stage 22->46 Explorer Projection ({res['projection']})[/cyan] target={target} "
        f"nodes={res['nodes_count']} edges={res['edges_count']} truncated={res['truncated']}"
    )
