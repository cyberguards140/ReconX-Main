"""ReconX Stage 30 — Web Application Structure CLI Interface.

Provides terminal commands for operational profile inspection, structure mapping execution,
page inventory querying, client-side route review, API reference inspection, form metadata auditing,
URL hierarchy visualization, snapshot comparison, and multi-format exports.
"""

from __future__ import annotations

import asyncio
from typing import List, Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from reconx.core.app_structure.models import ApplicationStructureConfig
from reconx.core.app_structure.service import application_structure_service

app = typer.Typer(help="Web Application Structure Mapping & Architecture Intelligence Subsystem (Stage 30)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List operational Application Structure Mapping profiles."""
    profiles = application_structure_service.get_profiles()
    table = Table(title="Application Structure Mapping Profiles (Stage 30)")
    table.add_column("Profile Key", style="cyan", no_wrap=True)
    table.add_column("Name", style="green")
    table.add_column("Depth", style="yellow", justify="right")
    table.add_column("Max Pages", style="magenta", justify="right")
    table.add_column("JS Analysis", style="blue", justify="center")
    table.add_column("Description")

    for key, p in profiles.items():
        table.add_row(
            key,
            p["name"],
            str(p.get("depth", 3)),
            str(p.get("max_pages", 200)),
            "✓" if p.get("include_js_analysis", False) else "✗",
            p["description"],
        )
    console.print(table)


@app.command("map")
def map_application(
    target: str = typer.Argument(..., help="Seed URL or target domain to map"),
    profile: Optional[str] = typer.Option(None, "--profile", "-p", help="Named operational profile"),
    depth: int = typer.Option(3, "--depth", "-d", help="Maximum link crawl depth"),
    max_pages: int = typer.Option(200, "--max-pages", help="Maximum pages to index"),
    max_resources: int = typer.Option(500, "--max-resources", help="Maximum resources to catalog"),
    js: bool = typer.Option(True, "--js/--no-js", help="Include JavaScript intelligence"),
    routes: bool = typer.Option(True, "--routes/--no-routes", help="Include client-side route extraction"),
    apis: bool = typer.Option(True, "--apis/--no-apis", help="Include API endpoint mapping"),
    forms: bool = typer.Option(True, "--forms/--no-forms", help="Include form metadata extraction"),
    historical: bool = typer.Option(True, "--historical/--no-historical", help="Correlate with web archives"),
    concurrency: int = typer.Option(5, "--concurrency", "-t", help="Concurrent workers"),
    rate_limit: int = typer.Option(10, "--rate-limit", help="Max requests per second"),
    timeout: float = typer.Option(10.0, "--timeout", help="HTTP timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Permit private/loopback IP targets"),
):
    """Reconstruct web application structure, boundaries, and dependencies."""
    cfg = ApplicationStructureConfig(
        target=target,
        depth=depth,
        max_pages=max_pages,
        max_resources=max_resources,
        include_js_analysis=js,
        include_routes=routes,
        include_apis=apis,
        include_forms=forms,
        include_historical=historical,
        rate_limit=rate_limit,
        timeout=timeout,
        allow_private_ips=allow_private,
    )

    if profile and profile in application_structure_service.PROFILES:
        prof = application_structure_service.PROFILES[profile]
        cfg.depth = prof.get("depth", depth)
        cfg.max_pages = prof.get("max_pages", max_pages)
        cfg.max_resources = prof.get("max_resources", max_resources)
        cfg.include_js_analysis = prof.get("include_js_analysis", js)
        cfg.include_routes = prof.get("include_routes", routes)
        cfg.include_apis = prof.get("include_apis", apis)
        cfg.include_forms = prof.get("include_forms", forms)
        cfg.include_historical = prof.get("include_historical", historical)
        cfg.rate_limit = prof.get("rate_limit", rate_limit)
        cfg.timeout = prof.get("timeout", timeout)

    console.print(f"[bold cyan]Initiating Stage 30 Web Application Structure Mapping for [green]{target}[/]...[/]")

    snapshot = asyncio.run(application_structure_service.map_application_structure(cfg))

    pages = application_structure_service.get_pages(snapshot.snapshot_id)
    table = Table(title=f"Application Structure Map — {target} (Snapshot: {snapshot.snapshot_id})")
    table.add_column("Page Path", style="cyan")
    table.add_column("Category", style="yellow")
    table.add_column("Status", style="blue", justify="center")
    table.add_column("Title", style="green")
    table.add_column("Forms", style="magenta", justify="right")

    for p in pages[:25]:
        table.add_row(
            p.path,
            p.component_category.value,
            str(p.status_code),
            p.title or "—",
            str(p.forms_count),
        )

    console.print(table)
    console.print(
        f"[bold green]✓ Mapping Complete:[/] Reconstructed [bold cyan]{len(snapshot.boundaries)}[/] boundaries, "
        f"[bold cyan]{snapshot.pages_count}[/] pages, [bold yellow]{snapshot.routes_count}[/] routes, "
        f"[bold blue]{snapshot.resources_count}[/] resources, [bold magenta]{snapshot.apis_count}[/] APIs "
        f"([dim]Arch: {snapshot.architecture.value}[/])."
    )


@app.command("pages")
def list_pages(snapshot_id: str = typer.Argument(..., help="Application snapshot ID")):
    """List all pages indexed in an application snapshot."""
    pages = application_structure_service.get_pages(snapshot_id)
    table = Table(title=f"Pages Inventory — Snapshot: {snapshot_id}")
    table.add_column("Normalized URL", style="cyan")
    table.add_column("Category", style="yellow")
    table.add_column("Status", style="blue")
    table.add_column("Page Title")

    for p in pages:
        table.add_row(p.normalized_url, p.component_category.value, str(p.status_code), p.title or "—")
    console.print(table)


@app.command("routes")
def list_routes(snapshot_id: str = typer.Argument(..., help="Application snapshot ID")):
    """List client-side routes discovered for an application snapshot."""
    routes = application_structure_service.get_routes(snapshot_id)
    table = Table(title=f"Client-Side Routes — Snapshot: {snapshot_id}")
    table.add_column("Route Pattern", style="cyan")
    table.add_column("Framework", style="green")
    table.add_column("Dynamic", style="yellow", justify="center")
    table.add_column("Source Script", style="dim")

    for r in routes:
        table.add_row(r.route_pattern, r.framework or "generic", "✓" if r.is_dynamic else "✗", r.source_resource_url.split("/")[-1] or "—")
    console.print(table)


@app.command("apis")
def list_apis(snapshot_id: str = typer.Argument(..., help="Application snapshot ID")):
    """List API endpoint references extracted from application pages and scripts."""
    apis = application_structure_service.get_apis(snapshot_id)
    table = Table(title=f"API References — Snapshot: {snapshot_id}")
    table.add_column("URL / Reference", style="cyan")
    table.add_column("Method", style="green")
    table.add_column("Confidence", style="yellow", justify="right")

    for a in apis:
        table.add_row(a.normalized_url, a.http_method or "GET/ANY", f"{a.confidence:.2f}")
    console.print(table)


@app.command("tree")
def show_tree(snapshot_id: str = typer.Argument(..., help="Application snapshot ID")):
    """Visualize URL path hierarchy tree."""
    tree_data = application_structure_service.get_hierarchy(snapshot_id)
    rich_tree = Tree(f"[bold cyan]Application Root ({tree_data.get('pages_count', 0)} pages, {tree_data.get('resources_count', 0)} resources)[/]")

    def build_rich_tree(parent_node, data_dict):
        for child in data_dict.get("children", []):
            label = f"[green]{child['segment']}[/] [dim]({child['pages_count']}p / {child['resources_count']}r)[/]"
            sub = parent_node.add(label)
            build_rich_tree(sub, child)

    build_rich_tree(rich_tree, tree_data)
    console.print(rich_tree)


@app.command("export")
def export_snapshot(
    snapshot_id: str = typer.Argument(..., help="Application snapshot ID"),
    format: str = typer.Option("markdown", "--format", "-f", help="Export format: json, jsonl, csv, markdown, html"),
):
    """Export application structure snapshot data."""
    fmt = format.lower()
    if fmt == "json":
        out = application_structure_service.export_json(snapshot_id)
    elif fmt == "jsonl":
        out = application_structure_service.export_jsonl(snapshot_id)
    elif fmt == "csv":
        out = application_structure_service.export_csv(snapshot_id)
    elif fmt == "html":
        out = application_structure_service.export_html(snapshot_id)
    else:
        out = application_structure_service.export_markdown(snapshot_id)

    console.print(out)
