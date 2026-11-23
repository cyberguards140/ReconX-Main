"""ReconX CLI — JavaScript Intelligence & Client-Side Application Mapping Commands.

Provides comprehensive CLI controls for client-side JavaScript inventory,
static AST/regex endpoint extraction, client-side SPA route mapping,
frontend framework fingerprinting, source map auditing, worker tracking,
and historical comparison.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.crawler.models import CrawlConfig
from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.js.models import (
    JsCrawlConfig,
    ScriptType,
)
from reconx.core.js.parser import StaticJavaScriptParser
from reconx.core.js.service import js_intelligence_service

app = typer.Typer(help="JavaScript Intelligence, Dynamic Resource Discovery & Client Mapping")
console = Console()


@app.command("profiles")
def list_profiles():
    """List available JavaScript analysis configuration profiles."""
    profiles = js_intelligence_service.get_profiles()
    table = Table(title="JavaScript Analysis Profiles (Stage 26)", border_style="cyan")
    table.add_column("Profile Key", style="bold cyan")
    table.add_column("Name", style="white")
    table.add_column("Max Scripts", style="green")
    table.add_column("Routes", style="yellow")
    table.add_column("Workers", style="magenta")
    table.add_column("Description", style="dim")

    for key, p in profiles.items():
        table.add_row(
            key,
            p.get("name", key),
            str(p.get("max_scripts", 30)),
            "✓" if p.get("extract_routes") else "-",
            "✓" if p.get("discover_workers") else "-",
            p.get("description", "")[:50],
        )

    console.print(table)


@app.command("analyze")
def analyze_target(
    target: str = typer.Argument(..., help="Target URL or JavaScript file URL to analyze"),
    profile: Optional[str] = typer.Option(None, "--profile", "-P", help="Predefined JS analysis profile name"),
    max_scripts: int = typer.Option(30, "--max-scripts", "-m", help="Maximum scripts to analyze"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout per script fetch in seconds"),
    extract_routes: bool = typer.Option(True, "--routes/--no-routes", help="Extract client-side SPA routes"),
    detect_frameworks: bool = typer.Option(True, "--frameworks/--no-frameworks", help="Detect frontend frameworks"),
    extract_source_maps: bool = typer.Option(True, "--sourcemaps/--no-sourcemaps", help="Extract source map references"),
    collect_source_maps: bool = typer.Option(False, "--collect-maps", help="Fetch and parse source map file trees"),
    discover_workers: bool = typer.Option(True, "--workers/--no-workers", help="Discover worker registrations"),
    parse_inline: bool = typer.Option(True, "--inline/--no-inline", help="Parse inline <script> blocks"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow probing private RFC 1918 addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json, jsonl, csv, markdown, html"),
):
    """Execute client-side application analysis on target website or script bundle."""
    if profile and profile in js_intelligence_service.get_profiles():
        config = js_intelligence_service.create_config_from_profile(
            target=target,
            profile_name=profile,
            allow_private=allow_private,
            timeout=timeout,
        )
    else:
        config = JsCrawlConfig(
            target=target,
            max_scripts=max_scripts,
            timeout=timeout,
            extract_routes=extract_routes,
            detect_frameworks=detect_frameworks,
            extract_source_maps=extract_source_maps,
            collect_source_maps=collect_source_maps,
            discover_workers=discover_workers,
            parse_inline_scripts=parse_inline,
            allow_private=allow_private,
        )

    console.print(f"[bold cyan]Initiating JavaScript intelligence sweep for {target}...[/bold cyan]")
    session = asyncio.run(js_intelligence_service.analyze_target(config))

    if format != "table":
        exported = js_intelligence_service.export_session(session.session_id, export_format=format)
        console.print(exported)
        return

    # Table Summary Display
    arch_str = session.architecture.architecture_type.value if session.architecture else "UNKNOWN"
    fws_str = ", ".join(session.frameworks_identified) or "None detected"

    console.print(Panel(
        f"[bold white]Session ID:[/bold white] {session.session_id}\n"
        f"[bold white]Target:[/bold white] {session.target}\n"
        f"[bold white]Architecture:[/bold white] [bold yellow]{arch_str}[/bold yellow]\n"
        f"[bold white]Frameworks:[/bold white] [bold green]{fws_str}[/bold green]\n"
        f"[bold white]Scripts Analyzed:[/bold white] {session.scripts_analyzed}\n"
        f"[bold white]Endpoints Discovered:[/bold white] {session.endpoints_discovered}\n"
        f"[bold white]Routes Discovered:[/bold white] {session.routes_discovered}\n"
        f"[bold white]Workers Discovered:[/bold white] {session.workers_discovered}\n"
        f"[bold white]Source Maps:[/bold white] {session.sourcemaps_discovered}\n"
        f"[bold white]Execution Duration:[/bold white] {session.duration_seconds:.2f}s",
        title="[bold cyan]Client-Side Application Intelligence Summary[/bold cyan]",
        border_style="cyan",
    ))

    endpoints = js_intelligence_service.get_endpoints(session.session_id)
    if endpoints:
        t_ep = Table(title=f"Discovered Endpoints ({len(endpoints)}) — Sample", border_style="blue")
        t_ep.add_column("Category", style="cyan")
        t_ep.add_column("Normalized URL / Path", style="bold white")
        t_ep.add_column("Confidence", style="green")
        t_ep.add_column("Source", style="dim")
        for ep in endpoints[:20]:
            t_ep.add_row(ep.category.value, ep.normalized_url, ep.confidence.value, ep.source_script_url[:35])
        console.print(t_ep)

    routes = js_intelligence_service.get_routes(session.session_id)
    if routes:
        t_rt = Table(title=f"Client-Side SPA Routes ({len(routes)}) — Sample", border_style="yellow")
        t_rt.add_column("Path Pattern", style="bold yellow")
        t_rt.add_column("Framework", style="cyan")
        t_rt.add_column("Dynamic Segments", style="magenta")
        for rt in routes[:15]:
            dyn = ", ".join(rt.dynamic_segments) or "None"
            t_rt.add_row(rt.path_pattern, rt.framework.value, dyn)
        console.print(t_rt)


@app.command("inventory")
def script_inventory(
    target: str = typer.Argument(..., help="Target URL to inspect script inventory from"),
    profile: Optional[str] = typer.Option("static_js_discovery", "--profile", "-P", help="Analysis profile"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Harvest and inventory JavaScript bundles from a target web application."""
    config = js_intelligence_service.create_config_from_profile(
        target=target,
        profile_name=profile or "static_js_discovery",
        allow_private=allow_private,
        timeout=timeout,
    )
    console.print(f"[bold cyan]Harvesting script references from {target}...[/bold cyan]")
    session = asyncio.run(js_intelligence_service.analyze_target(config))
    assets = js_intelligence_service.get_assets(session.session_id)

    if not assets:
        console.print("[yellow]No JavaScript assets discovered on target.[/yellow]")
        return

    if format == "json":
        console.print(json.dumps([a.model_dump(mode="json") for a in assets], indent=2))
        return

    table = Table(title=f"Discovered JavaScript Assets ({len(assets)})", border_style="cyan")
    table.add_column("Asset ID", style="dim")
    table.add_column("URL / Resource", style="bold cyan")
    table.add_column("Type", style="yellow")
    table.add_column("Size", style="white")
    table.add_column("Source Map", style="bold green")

    for a in assets:
        smap = "[green]YES[/green]" if a.has_source_map else "[dim]NO[/dim]"
        table.add_row(
            a.asset_id,
            a.normalized_url[:60],
            a.script_type.value,
            f"{a.size_bytes}B" if a.size_bytes else "unknown",
            smap,
        )

    console.print(table)


@app.command("endpoints")
def extract_endpoints(
    target: str = typer.Argument(..., help="Target URL or JavaScript file URL"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Extract API endpoints referenced in target or JavaScript file."""
    config = js_intelligence_service.create_config_from_profile(
        target=target,
        profile_name="url_reference_extraction",
        allow_private=allow_private,
        timeout=timeout,
    )
    session = asyncio.run(js_intelligence_service.analyze_target(config))
    endpoints = js_intelligence_service.get_endpoints(session.session_id)

    if format == "json":
        console.print(json.dumps([e.model_dump(mode="json") for e in endpoints], indent=2))
        return

    table = Table(title=f"Extracted Endpoints ({len(endpoints)})", border_style="cyan")
    table.add_column("Category", style="yellow")
    table.add_column("Method", style="bold green")
    table.add_column("Endpoint", style="bold cyan")
    table.add_column("Confidence", style="magenta")

    for ep in endpoints:
        table.add_row(ep.category.value, ep.http_method or "ANY", ep.normalized_url, ep.confidence.value)
    console.print(table)


@app.command("routes")
def extract_routes(
    target: str = typer.Argument(..., help="Target URL or JavaScript file URL"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Extract client-side route patterns from single-page application bundles."""
    config = js_intelligence_service.create_config_from_profile(
        target=target,
        profile_name="frontend_route_discovery",
        allow_private=allow_private,
        timeout=timeout,
    )
    session = asyncio.run(js_intelligence_service.analyze_target(config))
    routes = js_intelligence_service.get_routes(session.session_id)

    if format == "json":
        console.print(json.dumps([r.model_dump(mode="json") for r in routes], indent=2))
        return

    table = Table(title=f"Extracted Client Routes ({len(routes)})", border_style="yellow")
    table.add_column("Route Pattern", style="bold yellow")
    table.add_column("Framework", style="cyan")
    table.add_column("Dynamic Segments", style="magenta")
    for r in routes:
        dyn = ", ".join(r.dynamic_segments) or "None"
        table.add_row(r.path_pattern, r.framework.value, dyn)
    console.print(table)


@app.command("frameworks")
def detect_frameworks(
    target: str = typer.Argument(..., help="Target URL or JavaScript file URL"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Identify frontend framework, bundler, and library signatures."""
    config = js_intelligence_service.create_config_from_profile(
        target=target,
        profile_name="framework_fingerprinting",
        allow_private=allow_private,
        timeout=timeout,
    )
    session = asyncio.run(js_intelligence_service.analyze_target(config))
    frameworks = js_intelligence_service.get_frameworks(session.session_id)

    if format == "json":
        console.print(json.dumps([f.model_dump(mode="json") for f in frameworks], indent=2))
        return

    if frameworks:
        table = Table(title=f"Detected Frameworks & Tools ({len(frameworks)})", border_style="green")
        table.add_column("Framework", style="bold green")
        table.add_column("Confidence", style="yellow")
        table.add_column("Version", style="white")
        table.add_column("Detection Signal", style="dim")
        for f in frameworks:
            table.add_row(f.framework.value, f.confidence.value, f.detected_version or "unknown", f.detection_signal)
        console.print(table)
    else:
        console.print("[dim]No recognizable framework signatures detected.[/dim]")


@app.command("technologies")
def detect_tech_alias(
    target: str = typer.Argument(..., help="Target URL or JavaScript file URL"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Alias for 'frameworks' command (backwards compatibility)."""
    detect_frameworks(target=target, timeout=timeout)


@app.command("workers")
def discover_workers(
    target: str = typer.Argument(..., help="Target URL to inspect for worker registrations"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Discover Web Worker and Service Worker background registrations."""
    config = js_intelligence_service.create_config_from_profile(
        target=target,
        profile_name="worker_discovery",
        allow_private=allow_private,
        timeout=timeout,
    )
    session = asyncio.run(js_intelligence_service.analyze_target(config))
    workers = js_intelligence_service.get_workers(session.session_id)

    if format == "json":
        console.print(json.dumps([w.model_dump(mode="json") for w in workers], indent=2))
        return

    table = Table(title=f"Discovered Worker Registrations ({len(workers)})", border_style="magenta")
    table.add_column("Worker Type", style="bold magenta")
    table.add_column("Worker Script", style="bold white")
    table.add_column("Scope / Options", style="cyan")
    table.add_column("Declared In", style="dim")

    for w in workers:
        table.add_row(w.worker_type, w.script_url, w.scope_path or "default", w.source_script_url[:35])
    console.print(table)


@app.command("sourcemaps")
def check_sourcemaps(
    target: str = typer.Argument(..., help="Target URL or JavaScript file URL"),
    collect_tree: bool = typer.Option(False, "--collect-tree", "-c", help="Safely fetch source map and extract original file tree"),
    timeout: float = typer.Option(10.0, "--timeout", "-t", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Check for source map annotations and audit source tree layout."""
    profile_name = "controlled_sourcemap_collection" if collect_tree else "sourcemap_reference_discovery"
    config = js_intelligence_service.create_config_from_profile(
        target=target,
        profile_name=profile_name,
        allow_private=allow_private,
        timeout=timeout,
    )
    session = asyncio.run(js_intelligence_service.analyze_target(config))
    maps = js_intelligence_service.get_sourcemaps(session.session_id)

    if format == "json":
        console.print(json.dumps([m.model_dump(mode="json") for m in maps], indent=2))
        return

    if maps:
        table = Table(title=f"Source Map Observations ({len(maps)})", border_style="green")
        table.add_column("Script URL", style="cyan")
        table.add_column("Map URL", style="bold yellow")
        table.add_column("Sources Discovered", style="white")
        table.add_column("Project Source Tree", style="dim")

        for m in maps:
            tree_sample = ", ".join(m.original_sources[:3]) if m.original_sources else "Not collected"
            table.add_row(
                m.script_url[:40],
                m.map_url[:40],
                str(len(m.original_sources)),
                tree_sample[:40],
            )
        console.print(table)
    else:
        console.print("[yellow]No source map references found.[/yellow]")


@app.command("compare")
def compare_sessions(
    session_a: str = typer.Argument(..., help="Baseline session ID"),
    session_b: str = typer.Argument(..., help="Target session ID"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Compare two historical JavaScript analysis sessions to observe deltas."""
    diff = js_intelligence_service.compare_sessions(session_a, session_b)
    if not diff:
        console.print("[red]Could not compare sessions. Ensure both session IDs exist.[/red]")
        return

    if format == "json":
        console.print(json.dumps(diff.model_dump(mode="json"), indent=2))
        return

    console.print(Panel(
        f"[bold white]Baseline Session:[/bold white] {diff.baseline_session_id}\n"
        f"[bold white]Current Session:[/bold white] {diff.current_session_id}\n"
        f"[bold white]New Endpoints:[/bold white] [bold green]+{len(diff.new_endpoints)}[/bold green]\n"
        f"[bold white]Removed Endpoints:[/bold white] [bold red]-{len(diff.removed_endpoints)}[/bold red]\n"
        f"[bold white]New Routes:[/bold white] [bold green]+{len(diff.new_routes)}[/bold green]\n"
        f"[bold white]Removed Routes:[/bold white] [bold red]-{len(diff.removed_routes)}[/bold red]\n"
        f"[bold white]New Scripts:[/bold white] [bold green]+{len(diff.new_scripts)}[/bold green]\n"
        f"[bold white]Modified Frameworks:[/bold white] {diff.framework_changes}",
        title="[bold cyan]Longitudinal JavaScript Intelligence Delta[/bold cyan]",
        border_style="cyan",
    ))


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Session ID to export"),
    format: str = typer.Option("json", "--format", "-f", help="Format: json, jsonl, csv, markdown, html"),
    output_file: Optional[str] = typer.Option(None, "--output", "-o", help="Optional output file path"),
):
    """Export analysis session findings to structured file or stdout."""
    res = js_intelligence_service.export_session(session_id, export_format=format)
    if not res:
        console.print(f"[red]Failed to export session {session_id}. Session not found.[/red]")
        return

    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(res)
        console.print(f"[bold green]Export successfully written to {output_file}[/bold green]")
    else:
        console.print(res)
