"""ReconX CLI — Advanced Web Crawling & Resource Mapping Commands.

Provides comprehensive CLI controls for depth-bounded, scope-validated crawling,
robots.txt parsing, XML sitemap extraction, form harvesting, asset mapping,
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

from reconx.core.crawler.models import (
    CrawlConfig,
    CrawlStrategy,
    QueryHandlingPolicy,
    ResourceCategory,
    ScopeRuleType,
)
from reconx.core.crawler.service import crawl_service

app = typer.Typer(help="Web Crawling, Intelligent URL Discovery & Resource Mapping")
console = Console()


@app.command("start")
def start_crawl(
    target: str = typer.Argument(..., help="Target URL or hostname to crawl"),
    profile: Optional[str] = typer.Option(None, "--profile", "-P", help="Predefined crawl profile name"),
    depth: int = typer.Option(3, "--depth", "-d", help="Maximum crawl depth"),
    max_urls: int = typer.Option(100, "--max-urls", "--max-pages", "-u", help="Maximum URLs to discover and process"),
    max_per_host: int = typer.Option(50, "--max-per-host", help="Maximum URLs per host"),
    concurrency: int = typer.Option(5, "--concurrency", "-c", help="Concurrent fetch workers"),
    rate_limit: float = typer.Option(10.0, "--rate-limit", "-r", help="Max requests per second"),
    timeout: float = typer.Option(8.0, "--timeout", "-t", help="HTTP timeout per request in seconds"),
    scope_type: str = typer.Option("exact_hostname", "--scope", "-s", help="Scope rule: exact_hostname, exact_origin, domain_and_approved_subdomains"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow probing RFC 1918 / private addresses"),
    strategy: str = typer.Option("breadth_first", "--strategy", help="Strategy: breadth_first, depth_first, priority"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table, json, jsonl, csv, markdown"),
):
    """Execute depth-bounded web crawl to discover URLs, forms, parameters, and endpoints."""
    scope_enum = ScopeRuleType(scope_type) if scope_type in ScopeRuleType._value2member_map_ else ScopeRuleType.EXACT_HOSTNAME
    strategy_enum = CrawlStrategy(strategy) if strategy in CrawlStrategy._value2member_map_ else CrawlStrategy.BREADTH_FIRST

    if profile and profile in crawl_service.get_profiles():
        config = crawl_service.create_config_from_profile(
            target=target,
            profile_name=profile,
            allow_private=allow_private,
        )
    else:
        config = CrawlConfig(
            target=target,
            scope_type=scope_enum,
            max_depth=depth,
            max_urls=max_urls,
            max_urls_per_host=max_per_host,
            concurrency=concurrency,
            rate_limit_rps=rate_limit,
            timeout=timeout,
            allow_private=allow_private,
            strategy=strategy_enum,
        )

    console.print(f"[bold cyan]Initiating crawl on {target} (depth={config.max_depth}, max_urls={config.max_urls}, scope={config.scope_type.value})...[/bold cyan]")
    session = asyncio.run(crawl_service.execute_crawl(config))

    if format == "json":
        console.print(crawl_service.export_session(session.session_id, "json"))
        return
    elif format == "jsonl":
        console.print(crawl_service.export_session(session.session_id, "jsonl"))
        return
    elif format == "csv":
        console.print(crawl_service.export_session(session.session_id, "csv"))
        return
    elif format == "markdown":
        console.print(crawl_service.export_session(session.session_id, "markdown"))
        return

    # Render Rich Overview Table
    resources = crawl_service.get_resources(session.session_id)
    forms = crawl_service.get_forms(session.session_id)
    links = crawl_service.get_links(session.session_id)

    table = Table(title=f"Crawl Summary: {session.target}", border_style="cyan")
    table.add_column("Category", style="bold white")
    table.add_column("Value / Count", style="bold green")

    table.add_row("Session ID", session.session_id)
    table.add_row("Status", session.status)
    table.add_row("Duration", f"{session.duration_seconds}s")
    table.add_row("URLs Discovered", str(session.urls_discovered))
    table.add_row("URLs Processed", str(session.urls_processed))
    table.add_row("URLs Skipped", str(session.urls_skipped))
    table.add_row("Failed Requests", str(session.failed_count))
    table.add_row("Out of Scope References", str(session.out_of_scope_count))
    table.add_row("HTML Forms Discovered", str(len(forms)))
    table.add_row("Recorded Links / References", str(len(links)))

    console.print(table)

    if resources:
        res_table = Table(title="Discovered Resources (Sample)", border_style="blue")
        res_table.add_column("Status", style="yellow")
        res_table.add_column("Category", style="magenta")
        res_table.add_column("Normalized URL", style="cyan")
        res_table.add_column("Depth", style="white")

        for r in resources[:15]:
            res_table.add_row(str(r.status_code), r.category.value, r.normalized_url[:70], str(r.depth))
        console.print(res_table)


@app.command("urls")
def list_urls(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    depth: int = typer.Option(2, "--depth", "-d", help="Maximum crawl depth"),
    max_urls: int = typer.Option(50, "--max-urls", "-u", help="Maximum URLs to discover"),
):
    """Harvest internal URL paths and external domain links."""
    config = CrawlConfig(target=target, max_depth=depth, max_urls=max_urls)
    session = asyncio.run(crawl_service.execute_crawl(config))

    resources = crawl_service.get_resources(session.session_id)
    links = crawl_service.get_links(session.session_id)

    table = Table(title=f"Internal Resources ({len(resources)})", border_style="green")
    table.add_column("Category", style="magenta")
    table.add_column("Internal Endpoint / Path", style="bold cyan")
    for r in resources:
        table.add_row(r.category.value, r.normalized_url)
    console.print(table)

    ext_links = [l for l in links if not l.is_internal]
    if ext_links:
        ext_table = Table(title=f"External Domain Links ({len(ext_links)})", border_style="magenta")
        ext_table.add_column("Source URL", style="dim white")
        ext_table.add_column("External Destination", style="bold magenta")
        for ext in ext_links[:20]:
            ext_table.add_row(ext.source_url[:40], ext.normalized_target_url)
        console.print(ext_table)


@app.command("forms")
def list_forms(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    depth: int = typer.Option(1, "--depth", "-d", help="Maximum crawl depth"),
):
    """Harvest HTML form actions, methods, and input field names without submitting."""
    config = CrawlConfig(target=target, max_depth=depth, collect_forms=True)
    session = asyncio.run(crawl_service.execute_crawl(config))

    forms = crawl_service.get_forms(session.session_id)
    if not forms:
        console.print("[yellow]No HTML forms discovered.[/yellow]")
        return

    table = Table(title=f"Discovered HTML Forms ({len(forms)})", border_style="bright_blue")
    table.add_column("Page Found", style="dim white")
    table.add_column("Action URL", style="bold cyan")
    table.add_column("Method", style="bold yellow")
    table.add_column("Input Fields", style="green")

    for f in forms:
        field_names = [inp.name for inp in f.inputs]
        fields = ", ".join(field_names) or "None"
        table.add_row(f.associated_page_url[:50], f.normalized_action[:50], f.method, fields)

    console.print(table)


@app.command("resources")
def list_resources(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category (e.g. static_javascript, static_css, document_pdf)"),
    depth: int = typer.Option(2, "--depth", "-d", help="Maximum crawl depth"),
):
    """Inspect discovered static assets, scripts, stylesheets, and documents."""
    config = CrawlConfig(target=target, max_depth=depth, collect_static=True, collect_scripts=True)
    session = asyncio.run(crawl_service.execute_crawl(config))

    resources = crawl_service.get_resources(session.session_id)
    if category:
        resources = [r for r in resources if r.category.value == category]

    table = Table(title=f"Discovered Resources ({len(resources)})", border_style="blue")
    table.add_column("Category", style="magenta")
    table.add_column("Status", style="yellow")
    table.add_column("Size", style="dim white")
    table.add_column("URL", style="bold cyan")

    for r in resources:
        table.add_row(r.category.value, str(r.status_code), f"{r.size_bytes}B", r.normalized_url)
    console.print(table)


@app.command("robots")
def get_robots(
    target: str = typer.Argument(..., help="Target URL or hostname"),
):
    """Fetch and inspect parsed robots.txt directives and declared sitemaps."""
    config = CrawlConfig(target=target, max_depth=0, max_urls=1, parse_robots=True, parse_sitemaps=False)
    session = asyncio.run(crawl_service.execute_crawl(config))

    robots = crawl_service.get_robots(session.session_id)
    if not robots:
        console.print("[yellow]Robots.txt unavailable or not retrieved.[/yellow]")
        return

    table = Table(title=f"Robots.txt Directives ({robots.target_url})", border_style="cyan")
    table.add_column("User-Agent Group", style="bold cyan")
    table.add_column("Disallowed Paths", style="red")
    table.add_column("Allowed Paths", style="green")

    for ua, rules in robots.user_agents.items():
        dis = ", ".join(rules.get("disallow", [])) or "None"
        alw = ", ".join(rules.get("allow", [])) or "None"
        table.add_row(ua, dis, alw)

    console.print(table)

    if robots.sitemaps:
        sm_table = Table(title="Declared Sitemaps", border_style="magenta")
        sm_table.add_column("Sitemap URL", style="magenta")
        for sm in robots.sitemaps:
            sm_table.add_row(sm)
        console.print(sm_table)


@app.command("sitemap")
def get_sitemap(
    target: str = typer.Argument(..., help="Target URL or sitemap location"),
):
    """Fetch and parse XML sitemaps safely."""
    config = CrawlConfig(target=target, max_depth=0, max_urls=1, parse_robots=False, parse_sitemaps=True)
    session = asyncio.run(crawl_service.execute_crawl(config))

    sitemaps = crawl_service.get_sitemaps(session.session_id)
    if not sitemaps:
        console.print("[yellow]No sitemaps parsed.[/yellow]")
        return

    for sm in sitemaps:
        title = f"Sitemap: {sm.sitemap_url} ({'Index' if sm.is_index else 'URL Set'}, {sm.total_urls} URLs)"
        table = Table(title=title, border_style="green")
        table.add_column("URL / Sub-Sitemap", style="cyan")
        table.add_column("Last Modified", style="dim white")
        table.add_column("Priority", style="yellow")

        if sm.is_index:
            for sub in sm.sub_sitemaps:
                table.add_row(sub, "-", "-")
        else:
            for entry in sm.urls[:25]:
                table.add_row(entry.loc, entry.lastmod or "-", str(entry.priority or "-"))
        console.print(table)


@app.command("profiles")
def list_profiles():
    """List available pre-configured crawl configuration profiles."""
    profiles = crawl_service.get_profiles()
    table = Table(title="Pre-Configured Crawl Profiles", border_style="bright_blue")
    table.add_column("Profile ID", style="bold cyan")
    table.add_column("Name", style="bold white")
    table.add_column("Max Depth", style="yellow")
    table.add_column("Max URLs", style="green")
    table.add_column("Description", style="dim white")

    for pid, p in profiles.items():
        table.add_row(pid, p["name"], str(p.get("max_depth", "-")), str(p.get("max_urls", "-")), p["description"])

    console.print(table)


@app.command("compare")
def compare_crawls(
    session_a: str = typer.Argument(..., help="Baseline crawl session ID"),
    session_b: str = typer.Argument(..., help="Current crawl session ID"),
):
    """Perform differential comparison between two crawl sessions."""
    comp = crawl_service.compare_sessions(session_a, session_b)

    table = Table(title=f"Crawl Differential: {session_a} vs {session_b}", border_style="cyan")
    table.add_column("Metric", style="bold white")
    table.add_column("Value / Count", style="bold green")

    table.add_row("New URLs Discovered", str(len(comp.new_urls)))
    table.add_row("Unobserved / Removed URLs", str(len(comp.removed_urls)))
    table.add_row("Retained URLs", str(len(comp.retained_urls)))
    table.add_row("Status Changed URLs", str(len(comp.status_changed_urls)))
    table.add_row("New Forms Discovered", str(len(comp.new_forms)))
    table.add_row("Removed Forms", str(len(comp.removed_forms)))

    console.print(table)

    if comp.new_urls:
        new_table = Table(title="Newly Discovered Endpoints (Sample)", border_style="green")
        new_table.add_column("New URL", style="green")
        for u in comp.new_urls[:10]:
            new_table.add_row(u)
        console.print(new_table)


@app.command("export")
def export_crawl(
    session_id: str = typer.Argument(..., help="Crawl session ID"),
    format: str = typer.Option("json", "--format", "-f", help="Format: json, jsonl, csv, markdown, html"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="File path to write output"),
):
    """Export crawl session data to structured file or stdout."""
    res = crawl_service.export_session(session_id, format)
    if not res:
        console.print(f"[red]Failed to export session {session_id} or session not found.[/red]")
        return

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(res)
        console.print(f"[green]Export successfully saved to {output}[/green]")
    else:
        console.print(res)
