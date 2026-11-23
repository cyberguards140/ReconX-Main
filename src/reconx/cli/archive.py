"""ReconX CLI — Historical URL Discovery & Web Archive Intelligence Commands.

Provides comprehensive CLI controls for discovering historical URLs, querying
public web archives (Wayback Machine, Common Crawl, urlscan.io, AlienVault OTX),
aggregating capture timelines, sanitizing query parameters, and comparing
historical vs live crawl discoveries.
"""

from __future__ import annotations

import asyncio
import json
from typing import List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveSourceId,
    QueryMatchType,
)
from reconx.core.archive.service import archive_service

app = typer.Typer(help="Historical URL Discovery, Web Archive Intelligence & Temporal Analysis")
console = Console()


@app.command("profiles")
def list_profiles():
    """List available historical discovery configuration profiles."""
    profiles = archive_service.get_profiles()
    table = Table(title="Historical Archive Discovery Profiles (Stage 27)", border_style="cyan")
    table.add_column("Profile Key", style="bold cyan")
    table.add_column("Name", style="white")
    table.add_column("Limit / Source", style="green")
    table.add_column("Sources", style="yellow")
    table.add_column("Description", style="dim")

    for key, p in profiles.items():
        src_names = ", ".join([s.value for s in p.get("sources", [])])
        table.add_row(
            key,
            p.get("name", key),
            str(p.get("limit_per_source", 500)),
            src_names,
            p.get("description", "")[:50],
        )

    console.print(table)


@app.command("sources")
def list_sources():
    """List supported public web archive sources and their operational metadata."""
    sources = archive_service.get_sources_metadata()
    table = Table(title="Public Web Archive Sources Registry", border_style="cyan")
    table.add_column("Source ID", style="bold cyan")
    table.add_column("Source Name", style="white")
    table.add_column("Category", style="yellow")
    table.add_column("Health Status", style="green")
    table.add_column("Auth Type", style="magenta")
    table.add_column("Rate Limit Policy", style="dim")

    for s in sources:
        health_color = "green" if s.health_status.value == "operational" else "yellow"
        table.add_row(
            s.source_id.value,
            s.name,
            s.category,
            f"[{health_color}]{s.health_status.value.upper()}[/{health_color}]",
            s.auth_type,
            s.rate_limit_desc[:35],
        )

    console.print(table)


@app.command("health")
def check_sources_health():
    """Verify live endpoint reachability of all registered archive sources."""
    console.print("[bold cyan]Probing archive source endpoints for operational status...[/bold cyan]")
    health = asyncio.run(archive_service.check_sources_health())
    table = Table(title="Archive Sources Live Health Check", border_style="cyan")
    table.add_column("Source", style="bold cyan")
    table.add_column("Status", style="bold white")

    for src_id, status in health.items():
        color = "green" if status.value == "operational" else "red"
        table.add_row(src_id, f"[{color}]{status.value.upper()}[/{color}]")

    console.print(table)


@app.command("discover")
def discover_historical(
    target: str = typer.Argument(..., help="Target domain, hostname, or URL to query"),
    profile: Optional[str] = typer.Option(None, "--profile", "-P", help="Predefined archive profile name"),
    sources: Optional[List[str]] = typer.Option(None, "--source", "-s", help="Specific sources to query (wayback, common_crawl, urlscan, alienvault_otx)"),
    limit: int = typer.Option(500, "--limit", "-l", help="Maximum records per source"),
    match_type: str = typer.Option("domain", "--match", "-m", help="Match scope: domain, host, prefix, exact"),
    from_date: Optional[str] = typer.Option(None, "--from-date", help="Start date filter (YYYYMMDD)"),
    to_date: Optional[str] = typer.Option(None, "--to-date", help="End date filter (YYYYMMDD)"),
    redact_params: bool = typer.Option(True, "--redact/--no-redact", help="Redact sensitive query parameter values"),
    timeout: float = typer.Option(15.0, "--timeout", "-t", help="Timeout per source in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow probing private addresses"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json, jsonl, csv, markdown, html"),
):
    """Harvest historical URL metadata and reconstruct attack surface timeline."""
    match_enum = QueryMatchType(match_type) if match_type in QueryMatchType._value2member_map_ else QueryMatchType.DOMAIN

    if profile and profile in archive_service.get_profiles():
        config = archive_service.create_config_from_profile(
            target=target,
            profile_name=profile,
            allow_private=allow_private,
            timeout=timeout,
        )
    else:
        src_enums = []
        if sources:
            for s in sources:
                if s in ArchiveSourceId._value2member_map_:
                    src_enums.append(ArchiveSourceId(s))
        if not src_enums:
            src_enums = [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL]

        config = ArchiveDiscoveryConfig(
            target=target,
            sources=src_enums,
            match_type=match_enum,
            limit_per_source=limit,
            from_date=from_date,
            to_date=to_date,
            redact_parameters=redact_params,
            timeout=timeout,
            allow_private=allow_private,
        )

    console.print(f"[bold cyan]Initiating historical URL discovery for {target}...[/bold cyan]")
    session = asyncio.run(archive_service.discover_urls(config))

    if format != "table":
        exported = archive_service.export_session(session.session_id, export_format=format)
        console.print(exported)
        return

    # Table Summary Display
    console.print(Panel(
        f"[bold white]Session ID:[/bold white] {session.session_id}\n"
        f"[bold white]Target:[/bold white] {session.target}\n"
        f"[bold white]Status:[/bold white] [bold green]{session.status.upper()}[/bold green]\n"
        f"[bold white]Duration:[/bold white] {session.duration_seconds:.2f}s\n"
        f"[bold white]Total Records Ingested:[/bold white] {session.total_records_ingested}\n"
        f"[bold white]Unique URLs Discovered:[/bold white] {session.unique_urls_discovered}\n"
        f"[bold white]Sources Succeeded:[/bold white] {', '.join(session.sources_successful) or 'None'}",
        title="[bold cyan]Historical Web Archive Intelligence Summary[/bold cyan]",
        border_style="cyan",
    ))

    summaries = archive_service.get_summaries(session.session_id)
    if summaries:
        t_url = Table(title=f"Discovered Historical URLs ({len(summaries)}) — Sample", border_style="blue")
        t_url.add_column("Category", style="cyan")
        t_url.add_column("Normalized URL / Path", style="bold white")
        t_url.add_column("Captures", style="yellow")
        t_url.add_column("First Seen", style="dim")
        t_url.add_column("Last Seen", style="dim")
        t_url.add_column("Sources", style="magenta")

        for s in summaries[:20]:
            first_s = s.first_observed.strftime("%Y-%m-%d") if s.first_observed else "-"
            last_s = s.last_observed.strftime("%Y-%m-%d") if s.last_observed else "-"
            src_str = ", ".join([src.value for src in s.sources_observed])
            t_url.add_row(
                s.resource_category.value,
                s.normalized_url[:50],
                str(s.total_observations),
                first_s,
                last_s,
                src_str,
            )
        console.print(t_url)


@app.command("params")
def list_parameters(
    session_id: str = typer.Argument(..., help="Session ID to inspect parameters for"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Inspect query string parameters discovered during a historical session."""
    params = archive_service.get_parameters(session_id)
    if not params:
        console.print(f"[yellow]No query parameters found for session {session_id}.[/yellow]")
        return

    if format == "json":
        console.print(json.dumps([p.model_dump(mode="json") for p in params], indent=2))
        return

    table = Table(title=f"Historical Query Parameters ({len(params)})", border_style="yellow")
    table.add_column("Parameter Name", style="bold cyan")
    table.add_column("Occurrences", style="green")
    table.add_column("Sensitive", style="bold red")
    table.add_column("Sample Sanitized Value", style="white")

    for p in params:
        sens_badge = "[red]YES[/red]" if p.is_sensitive else "[dim]no[/dim]"
        table.add_row(
            p.param_name,
            str(p.occurrence_count),
            sens_badge,
            p.example_value[:35],
        )

    console.print(table)


@app.command("compare")
def compare_live(
    session_id: str = typer.Argument(..., help="Historical session ID"),
    live_crawl_session: Optional[str] = typer.Option(None, "--live-session", "-s", help="Optional Stage 25 live crawl session ID to compare against"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json"),
):
    """Compare historical archive observations against active live crawl discoveries."""
    # Obtain live URLs from Stage 25 crawl service if available
    live_records: List[dict] = []
    if live_crawl_session:
        from reconx.core.crawler.service import crawl_service
        live_session = crawl_service.get_session(live_crawl_session)
        if live_session:
            discovered = crawl_service.get_discovered_resources(live_crawl_session)
            live_records = [
                {
                    "url": r.url,
                    "normalized_url": r.normalized_url,
                    "status_code": r.status_code,
                    "content_type": r.content_type,
                    "content_hash": r.content_hash,
                }
                for r in discovered
            ]

    report = archive_service.compare_with_live(session_id, live_records)
    if not report:
        console.print(f"[red]Could not execute comparison for session {session_id}. Session not found.[/red]")
        return

    if format == "json":
        console.print(json.dumps(report.model_dump(mode="json"), indent=2))
        return

    console.print(Panel(
        f"[bold white]Historical Session:[/bold white] {report.session_id}\n"
        f"[bold white]Target:[/bold white] {report.target}\n"
        f"[bold white]Historical Total:[/bold white] {report.historical_total}\n"
        f"[bold white]Live Total:[/bold white] {report.current_total}\n"
        f"[bold white]Historical Only:[/bold white] [bold yellow]{report.historical_only_count}[/bold yellow]\n"
        f"[bold white]Live Only:[/bold white] [bold cyan]{report.currently_observed_only_count}[/bold cyan]\n"
        f"[bold white]Observed Both:[/bold white] [bold green]{report.observed_both_count}[/bold green]\n"
        f"[bold white]Drift / Divergence:[/bold white] [bold red]{report.drift_count}[/bold red]",
        title="[bold cyan]Temporal Comparison & Attack Surface Drift[/bold cyan]",
        border_style="cyan",
    ))


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Session ID to export"),
    format: str = typer.Option("json", "--format", "-f", help="Export format: json, jsonl, csv, markdown, html"),
    output_file: Optional[str] = typer.Option(None, "--output", "-o", help="Optional output file path"),
):
    """Export historical intelligence findings into structured report formats."""
    res = archive_service.export_session(session_id, export_format=format)
    if not res:
        console.print(f"[red]Failed to export session {session_id}. Session not found.[/red]")
        return

    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(res)
        console.print(f"[bold green]Export successfully written to {output_file}[/bold green]")
    else:
        console.print(res)
