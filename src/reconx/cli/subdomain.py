"""
ReconX Stage 10 — Subdomain Enumeration CLI Subsystem.
Provides operators with commands to execute multi-source passive and active enumeration,
inspect discovery sources, examine execution telemetry, and manage candidate wordlists.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.subdomains.coordinator import subdomain_coordinator
from reconx.core.subdomains.models import EnumerationPlan
from reconx.core.subdomains.source_registry import subdomain_source_registry

app = typer.Typer(
    name="subdomain",
    help="Advanced multi-source subdomain enumeration, CT, passive DNS & active probing",
    no_args_is_help=True,
)
console = Console()


@app.command("enum")
def enum_cmd(
    target: str = typer.Argument(..., help="Target domain to enumerate subdomains for (e.g. example.com)"),
    passive: bool = typer.Option(True, "--passive/--no-passive", help="Enable passive OSINT sources"),
    active: bool = typer.Option(False, "--active", help="Enable active DNS candidate probing"),
    sources: Optional[str] = typer.Option(None, "--sources", "-s", help="Comma-separated source IDs to execute"),
    wordlist: Optional[str] = typer.Option(None, "--wordlist", "-w", help="Custom candidate wordlist path"),
    limit: int = typer.Option(50, "--limit", "-l", help="Candidate active probing limit"),
    validate_dns: bool = typer.Option(True, "--validate-dns/--no-validate-dns", help="Perform live DNS resolution on candidates"),
    filter_wildcards: bool = typer.Option(True, "--filter-wildcards/--no-filter-wildcards", help="Tag and isolate wildcard DNS responses"),
    persist: bool = typer.Option(False, "--persist", "-p", help="Persist verified assets to Stage 7 intelligence graph"),
    project_id: str = typer.Option("default", "--project", help="Project workspace identifier"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Execute multi-source subdomain enumeration across passive OSINT, tools, CT, and active DNS."""
    enabled_srcs = [s.strip().lower() for s in sources.split(",") if s.strip()] if sources else []

    plan = EnumerationPlan(
        target=target,
        project_id=project_id,
        enabled_sources=enabled_srcs,
        run_passive=passive,
        run_active=active,
        active_wordlist=wordlist,
        active_limit=limit,
        validate_dns=validate_dns,
        filter_wildcards=filter_wildcards,
        persist_results=persist,
    )

    try:
        result = asyncio.run(subdomain_coordinator.enumerate(plan))
    except Exception as exc:
        console.print(f"[bold red]Enumeration Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(result.model_dump_json(indent=2))
        return

    # Visual Presentation
    console.print(Panel(f"[bold cyan]Subdomain Enumeration Dossier:[/bold cyan] [bold yellow]{result.target}[/bold yellow]"))

    # Metrics Summary Table
    t_stats = Table(title="Execution Telemetry & Statistics", show_header=True)
    t_stats.add_column("Metric", style="cyan")
    t_stats.add_column("Value", style="green")

    t_stats.add_row("Root Domain", result.root_domain)
    t_stats.add_row("Total Raw Records Collected", str(result.stats.raw_records_collected))
    t_stats.add_row("Unique Subdomains Identified", str(result.stats.unique_subdomains_count))
    t_stats.add_row("Duplicate Records Deduplicated", str(result.stats.duplicate_records_count))
    t_stats.add_row("DNS Resolvable Hosts", str(result.stats.dns_resolvable_count))
    t_stats.add_row("Unresolved Hosts", str(result.stats.dns_unresolved_count))
    t_stats.add_row("Wildcard-Associated Hostnames", str(result.stats.wildcard_associated_count))
    t_stats.add_row("Newly Discovered Subdomains", str(result.stats.newly_discovered_count))
    t_stats.add_row("Historical Matches", str(result.stats.historical_matches_count))
    t_stats.add_row("Execution Duration", f"{result.stats.execution_duration_ms:.2f} ms")
    console.print(t_stats)

    # Source Breakdown
    t_sources = Table(title="Source Attribution Breakdown", show_header=True)
    t_sources.add_column("Source Identifier", style="yellow")
    t_sources.add_column("Findings Collected", style="white")
    for src_id, count in result.stats.source_breakdown.items():
        t_sources.add_row(src_id, str(count))
    console.print(t_sources)

    # Discovered Subdomains Sample
    if result.subdomains:
        t_sub = Table(title=f"Discovered Subdomains ({len(result.subdomains)} Total)", show_header=True)
        t_sub.add_column("Subdomain", style="cyan bold")
        t_sub.add_column("IP Address", style="green")
        t_sub.add_column("DNS Status", style="yellow")
        t_sub.add_column("Sources", style="magenta")
        t_sub.add_column("Confidence", style="white")

        for r in result.subdomains[:25]:
            ip_str = ", ".join(r.resolved_ips[:2]) if r.resolved_ips else "-"
            t_sub.add_row(
                r.canonical_domain,
                ip_str,
                r.dns_validation_status,
                ", ".join(r.sources[:2]),
                f"{r.confidence_score * 100:.0f}% ({r.confidence_level})",
            )
        if len(result.subdomains) > 25:
            t_sub.add_row(f"[dim]... and {len(result.subdomains) - 25} more[/dim]", "", "", "", "")
        console.print(t_sub)


@app.command("sources")
def sources_cmd(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List all registered passive, active, CT, and tool discovery sources."""
    sources = subdomain_source_registry.list_sources()

    if as_json:
        console.print_json(json.dumps([s.model_dump() for s in sources], indent=2))
        return

    table = Table(title="Subdomain Enumeration Sources Catalog", show_header=True)
    table.add_column("Source ID", style="cyan bold")
    table.add_column("Name", style="white")
    table.add_column("Type", style="yellow")
    table.add_column("Reliability", style="green")
    table.add_column("Passive", style="magenta")
    table.add_column("Status", style="bold")
    table.add_column("Description", style="dim")

    for s in sources:
        status_color = "green" if s.status.value == "AVAILABLE" else "yellow"
        table.add_row(
            s.source_id,
            s.name,
            s.source_type.value,
            f"{s.reliability_weight * 100:.0f}%",
            str(s.is_passive),
            f"[{status_color}]{s.status.value}[/{status_color}]",
            s.description,
        )

    console.print(table)


@app.command("stats")
def stats_cmd(
    target: str = typer.Argument(..., help="Target domain to inspect enumeration statistics for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Display quick telemetry summary for a target domain."""
    plan = EnumerationPlan(target=target, run_passive=True, run_active=False, validate_dns=False)
    result = asyncio.run(subdomain_coordinator.enumerate(plan))

    if as_json:
        console.print_json(result.stats.model_dump_json(indent=2))
        return

    table = Table(title=f"Subdomain Discovery Summary: {target}", show_header=True)
    table.add_column("Telemetry Field", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Target", result.target)
    table.add_row("Root Domain", result.root_domain)
    table.add_row("Raw Records", str(result.stats.raw_records_collected))
    table.add_row("Unique Subdomains", str(result.stats.unique_subdomains_count))
    table.add_row("Duplicates Filtered", str(result.stats.duplicate_records_count))
    console.print(table)
