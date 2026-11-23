"""ReconX Stage 34 — API Endpoint Intelligence CLI.

Provides command-line commands for API endpoint discovery, method inference,
service grouping, temporal diffing, and OpenAPI/dossier export with full parameter parity.
"""

from __future__ import annotations

import asyncio
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table

from reconx.core.api_intelligence.models import ApiIntelligenceConfig
from reconx.core.api_intelligence.service import api_intel_service

app = typer.Typer(help="API Endpoint Intelligence & Service Grouping (Stage 34)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List available operational execution profiles for API intelligence."""
    profiles = api_intel_service.get_profiles()
    table = Table(title="API Endpoint Intelligence Profiles (Stage 34)", border_style="cyan")
    table.add_column("Profile Key", style="bold cyan", no_wrap=True)
    table.add_column("Methods", style="magenta", justify="center")
    table.add_column("Grouping", style="blue", justify="center")
    table.add_column("Validate (GET)", style="yellow", justify="center")
    table.add_column("JS Ingestion", style="green", justify="center")
    table.add_column("Crawl URLs", style="red", justify="center")
    table.add_column("Archives", style="cyan", justify="center")
    table.add_column("Max Endpoints", style="white", justify="right")

    for k, v in profiles.items():
        table.add_row(
            k,
            "✓" if v.get("enable_method_inference", False) else "✗",
            "✓" if v.get("enable_grouping", False) else "✗",
            "✓" if v.get("enable_validation", False) else "✗",
            "✓" if v.get("include_js_endpoints", False) else "✗",
            "✓" if v.get("include_crawl_urls", False) else "✗",
            "✓" if v.get("include_historical_urls", False) else "✗",
            str(v.get("max_endpoints", 2000)),
        )
    console.print(table)


@app.command("discover")
def discover_endpoints(
    target: str = typer.Argument(..., help="Seed URL, hostname, or API base"),
    profile: str = typer.Option("comprehensive_api_intelligence", "--profile", "-p", help="Profile preset"),
    max_endpoints: int = typer.Option(2000, "--max-endpoints", "-m", help="Maximum endpoints to extract"),
    method_inference: bool = typer.Option(True, "--method-inference/--no-method-inference", help="Enable heuristic and RESTful method inference"),
    grouping: bool = typer.Option(True, "--grouping/--no-grouping", help="Group endpoints by base origin, version, and noun"),
    validate: bool = typer.Option(False, "--validate/--no-validate", help="Execute safe read-only (GET/HEAD) validation probes"),
    validation_timeout: float = typer.Option(3.0, "--validation-timeout", help="Timeout in seconds for safe validation probes"),
    js_endpoints: bool = typer.Option(True, "--js-endpoints/--no-js-endpoints", help="Ingest Stage 33 JavaScript endpoint extractions"),
    crawl_urls: bool = typer.Option(True, "--crawl-urls/--no-crawl-urls", help="Ingest Stage 25 crawler URLs"),
    historical_urls: bool = typer.Option(True, "--historical-urls/--no-historical-urls", help="Ingest Stage 27 archive historical URLs"),
    http_intel: bool = typer.Option(True, "--http-intel/--no-http-intel", help="Ingest Stage 24 HTTP response data"),
    allow_private: bool = typer.Option(False, "--allow-private-ips/--no-allow-private-ips", help="Allow private/loopback IPs (Anti-SSRF override)"),
):
    """Execute API endpoint intelligence discovery, normalization, inference, and grouping."""
    console.print(f"[bold blue]Starting API Endpoint Intelligence on:[/] [cyan]{target}[/] (Profile: [yellow]{profile}[/])")

    config = ApiIntelligenceConfig(
        target=target,
        profile=profile,
        max_endpoints=max_endpoints,
        enable_method_inference=method_inference,
        enable_grouping=grouping,
        enable_validation=validate,
        validation_timeout=validation_timeout,
        include_js_endpoints=js_endpoints,
        include_crawl_urls=crawl_urls,
        include_historical_urls=historical_urls,
        include_http_intel=http_intel,
        allow_private_ips=allow_private,
    )

    try:
        session = asyncio.run(api_intel_service.discover_endpoints(config))
    except Exception as e:
        console.print(f"[bold red]Discovery failed:[/] {e}")
        raise typer.Exit(code=1)

    console.print(f"\n[bold green]✓ API Intelligence Completed![/] Session ID: [bold white on blue] {session.session_id} [/]")
    console.print(
        f"  Total Endpoints: [bold cyan]{session.total_endpoints}[/] | "
        f"Unique Paths: [bold green]{session.unique_paths}[/] | "
        f"Logical Groups: [bold magenta]{session.total_groups}[/] | "
        f"Parameters: [bold yellow]{session.total_parameters}[/]"
    )
    console.print(
        f"  Fidelity: [green]Resolved: {session.resolved_count}[/], "
        f"[yellow]Parameterized: {session.parameterized_count}[/], "
        f"[red]Partial: {session.partially_resolved_count}[/] | "
        f"Validated: [cyan]{session.validated_count}[/] | "
        f"Auth Required: [magenta]{session.auth_required_count}[/]"
    )


@app.command("list-sessions")
def list_sessions():
    """List all recorded API endpoint intelligence sessions."""
    sessions = api_intel_service.list_sessions()
    if not sessions:
        console.print("[yellow]No API intelligence sessions recorded yet.[/yellow]")
        return

    table = Table(title="Recorded API Intelligence Sessions", border_style="blue")
    table.add_column("Session ID", style="bold cyan")
    table.add_column("Target", style="white")
    table.add_column("Profile", style="yellow")
    table.add_column("Endpoints", justify="right", style="green")
    table.add_column("Groups", justify="right", style="magenta")
    table.add_column("Parameters", justify="right", style="cyan")
    table.add_column("Created", style="dim")

    for s in sessions:
        table.add_row(
            s["session_id"],
            s["target"],
            s["profile"],
            str(s["total_endpoints"]),
            str(s["total_groups"]),
            str(s["total_parameters"]),
            s["created_at"][:19],
        )
    console.print(table)


@app.command("show")
def show_session(
    session_id: str = typer.Argument(..., help="Session ID to inspect"),
    limit: int = typer.Option(50, "--limit", "-l", help="Maximum endpoints to display"),
):
    """Show detailed inventory and breakdown of an API intelligence session."""
    session = api_intel_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/bold red]")
        raise typer.Exit(code=1)

    console.print(f"\n[bold cyan]=== API Intelligence Dossier: {session.target} ===[/bold cyan]")
    console.print(f"Session ID: [white]{session.session_id}[/] | Profile: [yellow]{session.profile}[/]")
    console.print(f"Endpoints: [bold green]{session.total_endpoints}[/] | Groups: [bold magenta]{session.total_groups}[/] | Parameters: [bold yellow]{session.total_parameters}[/]")

    table = Table(title=f"Discovered Endpoints (Showing up to {limit})", border_style="cyan")
    table.add_column("Method", style="bold green", no_wrap=True)
    table.add_column("Canonical Path", style="bold white")
    table.add_column("Category", style="cyan")
    table.add_column("Version", style="yellow")
    table.add_column("Resource", style="magenta")
    table.add_column("Resolution", style="dim")
    table.add_column("Params", justify="right", style="cyan")
    table.add_column("Auth", justify="center")

    for ep in session.endpoints[:limit]:
        table.add_row(
            ep.http_method,
            ep.canonical_path,
            ep.category.value,
            ep.api_version or "-",
            ep.resource_noun or "root",
            ep.resolution_status.value,
            str(len(ep.parameters)),
            "🔒 Yes" if ep.auth_required else "No",
        )
    console.print(table)


@app.command("groups")
def show_groups(session_id: str = typer.Argument(..., help="Session ID to inspect")):
    """List clustered API service groups, versions, and resource nouns."""
    groups = api_intel_service.get_groups(session_id)
    if not groups:
        console.print(f"[yellow]No groups found for session '{session_id}'.[/yellow]")
        return

    table = Table(title=f"API Service Groups (Session: {session_id})", border_style="magenta")
    table.add_column("Group ID", style="bold cyan")
    table.add_column("Origin / Base", style="white")
    table.add_column("Version", style="yellow")
    table.add_column("Resource Noun", style="bold magenta")
    table.add_column("Style", style="cyan")
    table.add_column("Endpoints", justify="right", style="green")
    table.add_column("Methods", style="dim")
    table.add_column("Auth %", justify="right", style="yellow")

    for g in groups:
        table.add_row(
            g.group_id,
            g.base_url,
            g.version_prefix or "none",
            g.resource_noun,
            g.style.value,
            str(g.total_endpoints),
            ", ".join(g.methods_present),
            f"{g.auth_percentage}%",
        )
    console.print(table)


@app.command("diff")
def diff_sessions(
    session_id_1: str = typer.Argument(..., help="Baseline session ID"),
    session_id_2: str = typer.Argument(..., help="Current session ID"),
):
    """Compute differential delta between two API intelligence sessions."""
    try:
        delta = api_intel_service.diff_sessions(session_id_1, session_id_2)
    except KeyError as e:
        console.print(f"[bold red]Error:[/] {e}")
        raise typer.Exit(code=1)

    console.print(f"\n[bold cyan]=== API Intelligence Differential Delta ===[/bold cyan]")
    console.print(f"Baseline: [white]{session_id_1}[/] -> Current: [white]{session_id_2}[/]")
    console.print(f"New Endpoints: [bold green]+{len(delta.new_endpoints)}[/]")
    for p in delta.new_endpoints[:20]:
        console.print(f"  [green]+ {p}[/]")

    console.print(f"Removed Endpoints: [bold red]-{len(delta.removed_endpoints)}[/]")
    for p in delta.removed_endpoints[:20]:
        console.print(f"  [red]- {p}[/]")

    console.print(f"Method Modifications: [bold yellow]{len(delta.modified_methods)}[/]")
    for p, chg in list(delta.modified_methods.items())[:10]:
        console.print(f"  [yellow]~ {p}: {chg['previous']} -> {chg['current']}[/]")


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Session ID to export"),
    format: str = typer.Option("json", "--format", "-f", help="Export format: json, jsonl, csv, markdown, html, openapi"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="File path to save export"),
):
    """Export session data in JSON, JSONL, CSV, Markdown, HTML, or OpenAPI 3.0 specification."""
    try:
        content = api_intel_service.export_session(session_id, fmt=format)
    except KeyError as e:
        console.print(f"[bold red]Error:[/] {e}")
        raise typer.Exit(code=1)

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(content)
        console.print(f"[bold green]Successfully exported session {session_id} to {output}[/bold green] (Format: {format})")
    else:
        console.print(content)
