"""ReconX CLI — JavaScript Intelligence Commands."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.recon.crawler_discovery import CrawlerDiscoveryEngine
from reconx.core.recon.js_intel import JavaScriptIntelligenceEngine

app = typer.Typer(help="JavaScript Bundle Analysis and Static Intelligence")
console = Console()


@app.command("inventory")
def script_inventory(
    target: str = typer.Argument(..., help="Target URL to extract and inspect script files from"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Harvest and inventory JavaScript bundles from a target web application."""
    crawler = CrawlerDiscoveryEngine(timeout=timeout, max_pages=5, max_depth=1)
    console.print(f"[bold cyan]Harvesting script references from {target}...[/bold cyan]")
    crawl_res = asyncio.run(crawler.crawl(target))

    scripts = crawl_res.get("scripts", [])
    if not scripts:
        console.print("[yellow]No JavaScript script references discovered on target.[/yellow]")
        return

    engine = JavaScriptIntelligenceEngine(timeout=timeout)
    analyses = asyncio.run(engine.analyze_script_batch(scripts, concurrency=4))

    table = Table(title=f"JavaScript Bundle Inventory ({len(analyses)})", border_style="cyan")
    table.add_column("Filename / URL", style="bold cyan")
    table.add_column("Size (bytes)", style="white")
    table.add_column("Source Map", style="bold yellow")
    table.add_column("Detected Libraries", style="bold green")
    table.add_column("Extracted Endpoints", style="magenta")

    for a in analyses:
        smap = "[green]YES[/green]" if a.get("has_source_map") else "[dim]NO[/dim]"
        libs = ", ".join(a.get("detected_libraries", [])) or "[dim]None[/dim]"
        eps = str(len(a.get("extracted_endpoints", [])))
        table.add_row(
            a.get("script_url", ""),
            str(a.get("size_bytes", 0)),
            smap,
            libs,
            eps,
        )

    console.print(table)


@app.command("analyze")
def analyze_script(
    script_url: str = typer.Argument(..., help="Direct URL of the JavaScript file to analyze"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
):
    """Deeply inspect a JavaScript bundle for endpoints, SPA routes, source maps, and libraries."""
    engine = JavaScriptIntelligenceEngine(timeout=timeout)
    res = asyncio.run(engine.analyze_script_url(script_url))

    if format == "json":
        import json
        console.print(json.dumps(res, indent=2))
        return

    console.print(Panel(
        f"[bold white]File:[/bold white] {res.get('filename')}\n"
        f"[bold white]URL:[/bold white] {res.get('script_url')}\n"
        f"[bold white]Size:[/bold white] {res.get('size_bytes')} bytes | "
        f"[bold white]SHA-256:[/bold white] {res.get('sha256')}\n"
        f"[bold white]Source Map Available:[/bold white] {res.get('has_source_map')} "
        f"({res.get('source_map_url') or 'None'})\n"
        f"[bold white]Detected Libraries:[/bold white] {', '.join(res.get('detected_libraries', [])) or 'None'}\n"
        f"[bold yellow]Classification:[/bold yellow] [dim]{res.get('classification')}[/dim]",
        title="[bold cyan]JavaScript Bundle Analysis[/bold cyan]",
        border_style="cyan",
    ))

    if res.get("extracted_endpoints"):
        t_ep = Table(title="Extracted API Endpoints", border_style="blue")
        t_ep.add_column("Endpoint", style="bold cyan")
        for ep in res["extracted_endpoints"][:25]:
            t_ep.add_row(ep)
        console.print(t_ep)

    if res.get("extracted_routes"):
        t_rt = Table(title="Client-Side SPA Routes (Unverified Observations)", border_style="yellow")
        t_rt.add_column("Route Pattern", style="bold yellow")
        t_rt.add_column("Verification Required", style="dim")
        for r in res["extracted_routes"][:20]:
            t_rt.add_row(r.get("route", ""), str(r.get("requires_active_verification", True)))
        console.print(t_rt)

    if res.get("config_keys"):
        t_cfg = Table(title="Configuration Keys (Redacted)", border_style="red")
        t_cfg.add_column("Key Name", style="bold red")
        t_cfg.add_column("Redacted Preview", style="dim white")
        for c in res["config_keys"][:10]:
            t_cfg.add_row(c.get("key", ""), c.get("value_preview", ""))
        console.print(t_cfg)


@app.command("endpoints")
def extract_endpoints(
    script_url: str = typer.Argument(..., help="Direct URL of the JavaScript file"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Extract API endpoints referenced in a JavaScript file."""
    engine = JavaScriptIntelligenceEngine(timeout=timeout)
    res = asyncio.run(engine.analyze_script_url(script_url))
    endpoints = res.get("extracted_endpoints", [])

    table = Table(title=f"Extracted Endpoints ({len(endpoints)})", border_style="cyan")
    table.add_column("Endpoint", style="bold cyan")
    for ep in endpoints:
        table.add_row(ep)
    console.print(table)


@app.command("routes")
def extract_routes(
    script_url: str = typer.Argument(..., help="Direct URL of the JavaScript file"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Extract client-side route patterns from single-page application bundles."""
    engine = JavaScriptIntelligenceEngine(timeout=timeout)
    res = asyncio.run(engine.analyze_script_url(script_url))
    routes = res.get("extracted_routes", [])

    table = Table(title=f"Extracted Client Routes ({len(routes)})", border_style="yellow")
    table.add_column("Route", style="bold yellow")
    table.add_column("Status", style="dim")
    for r in routes:
        table.add_row(r.get("route", ""), r.get("status", "UNVERIFIED"))
    console.print(table)


@app.command("sourcemaps")
def check_sourcemaps(
    script_url: str = typer.Argument(..., help="Direct URL of the JavaScript file"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Check for source map annotations and URLs."""
    engine = JavaScriptIntelligenceEngine(timeout=timeout)
    res = asyncio.run(engine.analyze_script_url(script_url))

    if res.get("has_source_map"):
        console.print(f"[bold green]Source map detected![/bold green]")
        console.print(f"URL: [cyan]{res.get('source_map_url')}[/cyan]")
    else:
        console.print("[yellow]No source map reference found in bundle.[/yellow]")


@app.command("technologies")
def detect_tech(
    script_url: str = typer.Argument(..., help="Direct URL of the JavaScript file"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Identify frontend framework and library signatures in bundle."""
    engine = JavaScriptIntelligenceEngine(timeout=timeout)
    res = asyncio.run(engine.analyze_script_url(script_url))
    libs = res.get("detected_libraries", [])

    if libs:
        table = Table(title="Detected Libraries", border_style="green")
        table.add_column("Library / Framework", style="bold green")
        for lib in libs:
            table.add_row(lib)
        console.print(table)
    else:
        console.print("[dim]No recognizable library signatures detected.[/dim]")
