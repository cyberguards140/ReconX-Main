"""ReconX CLI — Crawl and Endpoint Discovery Commands."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.recon.crawler_discovery import CrawlerDiscoveryEngine

app = typer.Typer(help="Web Crawling and Attack Surface Endpoint Discovery")
console = Console()


@app.command("start")
def start_crawl(
    target: str = typer.Argument(..., help="Target URL or hostname to crawl"),
    max_pages: int = typer.Option(30, "--max-pages", "-p", help="Maximum pages to visit"),
    max_depth: int = typer.Option(2, "--max-depth", "-d", help="Maximum crawl depth"),
    timeout: float = typer.Option(4.0, "--timeout", "-t", help="HTTP timeout per request in seconds"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
):
    """Execute depth-bounded web crawl to discover URLs, forms, parameters, and endpoints."""
    engine = CrawlerDiscoveryEngine(timeout=timeout, max_pages=max_pages, max_depth=max_depth)

    console.print(f"[bold cyan]Initiating crawl on {target} (max_pages={max_pages}, max_depth={max_depth})...[/bold cyan]")
    res = asyncio.run(engine.crawl(target))

    if format == "json":
        import json
        console.print(json.dumps(res, indent=2))
        return

    # Render Rich Overview Table
    table = Table(title=f"Crawl Summary: {res['root_url']}", border_style="cyan")
    table.add_column("Category", style="bold white")
    table.add_column("Discovered Count", style="bold green")

    table.add_row("Pages Visited", str(res.get("pages_visited", 0)))
    table.add_row("Discovered Endpoints", str(len(res.get("endpoints", []))))
    table.add_row("Discovered Forms", str(len(res.get("forms", []))))
    table.add_row("Query / Input Parameters", str(len(res.get("parameters", []))))
    table.add_row("Identified API Routes", str(len(res.get("api_routes", []))))
    table.add_row("Discovered Script References", str(len(res.get("scripts", []))))
    table.add_row("External Domain Links", str(len(res.get("external_links", []))))
    table.add_row("Static Asset References", str(len(res.get("static_assets", []))))

    console.print(table)

    if res.get("endpoints"):
        ep_table = Table(title="Top Discovered Endpoints (Sample)", border_style="blue")
        ep_table.add_column("Path / URL", style="cyan")
        ep_table.add_column("Status", style="yellow")
        ep_table.add_column("Content-Type", style="white")

        for ep in res["endpoints"][:15]:
            ep_table.add_row(ep.get("path", ""), str(ep.get("status", "")), ep.get("content_type", "")[:30])
        console.print(ep_table)


@app.command("urls")
def list_urls(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    max_pages: int = typer.Option(30, "--max-pages", "-p", help="Maximum pages to visit"),
    max_depth: int = typer.Option(2, "--max-depth", "-d", help="Maximum crawl depth"),
):
    """Harvest internal URL paths and external domain links."""
    engine = CrawlerDiscoveryEngine(max_pages=max_pages, max_depth=max_depth)
    res = asyncio.run(engine.crawl(target))

    table = Table(title=f"Internal Endpoints ({len(res.get('endpoints', []))})", border_style="green")
    table.add_column("Internal Endpoint / Path", style="bold cyan")
    for ep in res.get("endpoints", []):
        table.add_row(ep.get("url", ep.get("path", "")))
    console.print(table)

    if res.get("external_links"):
        ext_table = Table(title=f"External Domain Links ({len(res['external_links'])})", border_style="magenta")
        ext_table.add_column("External Target", style="magenta")
        for ext in res["external_links"]:
            ext_table.add_row(ext)
        console.print(ext_table)


@app.command("forms")
def list_forms(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    max_pages: int = typer.Option(20, "--max-pages", "-p", help="Maximum pages to visit"),
):
    """Harvest HTML form actions, methods, and input field names."""
    engine = CrawlerDiscoveryEngine(max_pages=max_pages, max_depth=1)
    res = asyncio.run(engine.crawl(target))

    forms = res.get("forms", [])
    if not forms:
        console.print("[yellow]No HTML forms discovered.[/yellow]")
        return

    table = Table(title=f"Discovered HTML Forms ({len(forms)})", border_style="bright_blue")
    table.add_column("Page Found", style="dim white")
    table.add_column("Action URL", style="bold cyan")
    table.add_column("Method", style="bold yellow")
    table.add_column("Input Field Names", style="green")

    for f in forms:
        fields = ", ".join(f.get("inputs", [])) or "None"
        table.add_row(f.get("page_url", ""), f.get("action", ""), f.get("method", "GET"), fields)

    console.print(table)


@app.command("parameters")
def list_parameters(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    max_pages: int = typer.Option(20, "--max-pages", "-p", help="Maximum pages to visit"),
):
    """Harvest discovered query and form parameters."""
    engine = CrawlerDiscoveryEngine(max_pages=max_pages, max_depth=1)
    res = asyncio.run(engine.crawl(target))

    params = res.get("parameters", [])
    if not params:
        console.print("[yellow]No parameters discovered.[/yellow]")
        return

    table = Table(title=f"Discovered Parameters ({len(params)})", border_style="bright_yellow")
    table.add_column("Parameter Name", style="bold yellow")
    table.add_column("Associated Endpoints", style="white")

    for p in params:
        eps = ", ".join(p.get("endpoints", [])[:3])
        table.add_row(p.get("name", ""), eps)

    console.print(table)


@app.command("endpoints")
def list_endpoints(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    max_pages: int = typer.Option(30, "--max-pages", "-p", help="Maximum pages to visit"),
):
    """Extract unique web endpoints and paths."""
    engine = CrawlerDiscoveryEngine(max_pages=max_pages, max_depth=2)
    res = asyncio.run(engine.crawl(target))

    endpoints = res.get("endpoints", [])
    table = Table(title=f"Discovered Web Endpoints ({len(endpoints)})", border_style="cyan")
    table.add_column("Path", style="bold cyan")
    table.add_column("Full URL", style="dim white")

    for ep in endpoints:
        table.add_row(ep.get("path", "/"), ep.get("url", ""))

    console.print(table)


@app.command("api-references")
def list_api_references(
    target: str = typer.Argument(..., help="Target URL or hostname"),
    max_pages: int = typer.Option(30, "--max-pages", "-p", help="Maximum pages to visit"),
):
    """Harvest referenced API routes, GraphQL, and WebSocket endpoints."""
    engine = CrawlerDiscoveryEngine(max_pages=max_pages, max_depth=2)
    res = asyncio.run(engine.crawl(target))

    api_routes = res.get("api_routes", [])
    if not api_routes:
        console.print("[yellow]No API routes identified during crawl.[/yellow]")
        return

    table = Table(title=f"Discovered API Route References ({len(api_routes)})", border_style="bright_green")
    table.add_column("API Route", style="bold green")

    for r in api_routes:
        table.add_row(r)

    console.print(table)
