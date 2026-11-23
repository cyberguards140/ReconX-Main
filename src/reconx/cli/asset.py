"""ReconX Stage 31 — Web Asset Intelligence CLI Interface.

Provides terminal commands for asset discovery, classification analysis,
third-party library identification, dependency inspection, duplicate detection,
and multi-format reporting.
"""

from __future__ import annotations

import asyncio
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table

from reconx.core.assets.models import AssetDiscoveryConfig
from reconx.core.assets.service import asset_intelligence_service

app = typer.Typer(help="Web Asset Discovery, Resource Classification & Static Asset Intelligence (Stage 31)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List operational Web Asset Intelligence profiles."""
    profiles = asset_intelligence_service.get_supported_profiles()
    table = Table(title="Web Asset Intelligence Operational Profiles (Stage 31)")
    table.add_column("Profile Key", style="cyan", no_wrap=True)
    table.add_column("JS Analysis", style="blue", justify="center")
    table.add_column("CSS Analysis", style="magenta", justify="center")
    table.add_column("Libraries", style="green", justify="center")
    table.add_column("CDN Correlation", style="yellow", justify="center")
    table.add_column("Historical", style="red", justify="center")

    for p in profiles:
        cfg = asset_intelligence_service.PROFILES.get(p, {})
        table.add_row(
            p,
            "✓" if cfg.get("include_js_analysis", False) else "✗",
            "✓" if cfg.get("include_css_analysis", False) else "✗",
            "✓" if cfg.get("include_libraries", False) else "✗",
            "✓" if cfg.get("include_cdn_correlation", False) else "✗",
            "✓" if cfg.get("include_historical", False) else "✗",
        )
    console.print(table)


@app.command("discover")
def discover_assets(
    target: str = typer.Argument(..., help="Seed URL or target application host"),
    profile: str = typer.Option("comprehensive_asset_intelligence", "--profile", "-p", help="Operational profile preset"),
    max_assets: int = typer.Option(1000, "--max-assets", "-m", help="Maximum asset inventory budget"),
    js: bool = typer.Option(True, "--js/--no-js", help="Analyze JavaScript chunks and modules"),
    css: bool = typer.Option(True, "--css/--no-css", help="Analyze CSS fonts, backgrounds, and imports"),
    libraries: bool = typer.Option(True, "--libs/--no-libs", help="Fingerprint third-party libraries"),
    cdn: bool = typer.Option(True, "--cdn/--no-cdn", help="Correlate CDN infrastructure"),
    historical: bool = typer.Option(True, "--historical/--no-historical", help="Compare against web archives"),
    allow_private: bool = typer.Option(False, "--allow-private-ips", help="Allow private/loopback IP scanning"),
):
    """Execute web asset discovery, classification, and intelligence gathering."""
    console.print(f"[bold blue]Starting Web Asset Intelligence on:[/] [cyan]{target}[/] (Profile: [yellow]{profile}[/])")

    config = AssetDiscoveryConfig(
        target=target,
        profile=profile,
        max_assets=max_assets,
        include_js_analysis=js,
        include_css_analysis=css,
        include_libraries=libraries,
        include_cdn_correlation=cdn,
        include_historical=historical,
        allow_private_ips=allow_private,
    )

    try:
        session = asyncio.run(asset_intelligence_service.discover_assets(config))
    except Exception as e:
        console.print(f"[bold red]Discovery Error:[/] {e}")
        raise typer.Exit(code=1)

    table = Table(title=f"Asset Discovery Summary — {target}")
    table.add_column("Session ID", style="cyan")
    table.add_column("Discovered Assets", style="green", justify="right")
    table.add_column("Dependencies", style="magenta", justify="right")
    table.add_column("Libraries", style="yellow", justify="right")
    table.add_column("CDN Hosted", style="blue", justify="right")
    table.add_column("Duplicates", style="red", justify="right")

    cdn_count = sum(1 for a in session.assets if a.is_cdn)
    table.add_row(
        session.session_id,
        str(len(session.assets)),
        str(len(session.dependencies)),
        str(len(session.libraries)),
        str(cdn_count),
        str(len(session.duplicates)),
    )
    console.print(table)
    console.print(f"\n[green]Session saved:[/] [bold]{session.session_id}[/]. Use 'reconx asset inventory {session.session_id}' to view assets.")


@app.command("inventory")
def show_inventory(
    session_id: str = typer.Argument(..., help="Session ID from discover command"),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category (javascript, css, image, font, document)"),
):
    """Display cataloged web assets for a discovery session."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Web Asset Inventory — {session.target} ({session_id})")
    table.add_column("Path / URL", style="cyan", max_width=45, overflow="fold")
    table.add_column("Category", style="green")
    table.add_column("Subtype", style="magenta")
    table.add_column("MIME", style="yellow")
    table.add_column("Size", style="blue", justify="right")
    table.add_column("Hosting", style="white")
    table.add_column("Libraries", style="bold green")

    for a in session.assets:
        if category and a.category.value != category.lower():
            continue
        table.add_row(
            a.path or a.url,
            a.category.value,
            a.subtype.value,
            a.mime_type,
            str(a.content_length) if a.content_length else "-",
            a.hosting_type.value,
            ", ".join(a.libraries) if a.libraries else "-",
        )
    console.print(table)


@app.command("libraries")
def show_libraries(session_id: str = typer.Argument(..., help="Session ID")):
    """List third-party frameworks and client libraries identified in the session."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Identified Third-Party Libraries — {session.target}")
    table.add_column("Library", style="bold green")
    table.add_column("Version", style="yellow")
    table.add_column("Confidence", style="cyan", justify="right")
    table.add_column("Detection Evidence", style="white")

    for lib in session.libraries:
        table.add_row(
            lib.name,
            lib.version or "detected",
            f"{lib.confidence * 100:.0f}%",
            "; ".join(lib.evidence[:2]),
        )
    console.print(table)


@app.command("dependencies")
def show_dependencies(session_id: str = typer.Argument(..., help="Session ID")):
    """List resource dependencies mapped across pages, scripts, and stylesheets."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Resource Dependencies — {session.target}")
    table.add_column("Source", style="cyan", max_width=35, overflow="fold")
    table.add_column("Relationship", style="yellow")
    table.add_column("Target Dependency", style="green", max_width=35, overflow="fold")
    table.add_column("Context", style="blue")

    for dep in session.dependencies:
        table.add_row(
            dep.source_url.split("/")[-1] or dep.source_url,
            dep.relationship_type.value,
            dep.target_url.split("/")[-1] or dep.target_url,
            dep.context or "-",
        )
    console.print(table)


@app.command("duplicates")
def show_duplicates(session_id: str = typer.Argument(..., help="Session ID")):
    """List duplicate assets sharing identical cryptographic hashes across distinct URLs."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    if not session.duplicates:
        console.print("[green]No exact duplicate assets detected across distinct URLs.[/]")
        return

    table = Table(title=f"Exact Content Duplicates — {session.target}")
    table.add_column("SHA-256 Hash", style="cyan")
    table.add_column("Duplicate URLs", style="yellow")

    for h, urls in session.duplicates.items():
        table.add_row(h[:16] + "...", "\n".join(urls))
    console.print(table)


@app.command("export")
def export_assets(
    session_id: str = typer.Argument(..., help="Session ID"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, jsonl, csv, markdown, html"),
):
    """Export asset intelligence session data."""
    try:
        content = asset_intelligence_service.export_session(session_id, format)
        console.print(content)
    except Exception as e:
        console.print(f"[bold red]Export Error:[/] {e}")
        raise typer.Exit(code=1)
