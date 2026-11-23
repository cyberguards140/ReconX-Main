"""ReconX Stage 32 — JavaScript Asset Discovery & Deep Script Inventory CLI.

Provides command-line controls for JavaScript asset discovery, inline script auditing,
modulepreload inspection, build manifest analysis, bundler chunk classification, and exports.
"""

from __future__ import annotations

import asyncio
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table

from reconx.core.js_discovery.models import JsDiscoveryConfig
from reconx.core.js_discovery.service import js_discovery_service

app = typer.Typer(help="JavaScript Asset Discovery & Deep Script Inventory Intelligence (Stage 32)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List available operational JavaScript discovery profiles."""
    profiles = js_discovery_service.get_supported_profiles()
    table = Table(title="JavaScript Asset Discovery Profiles (Stage 32)", border_style="cyan")
    table.add_column("Profile Key", style="bold cyan", no_wrap=True)
    table.add_column("Inline", style="magenta", justify="center")
    table.add_column("Modules", style="blue", justify="center")
    table.add_column("Manifests", style="yellow", justify="center")
    table.add_column("Workers", style="green", justify="center")
    table.add_column("SourceMaps", style="red", justify="center")
    table.add_column("Historical", style="white", justify="center")

    for p in profiles:
        cfg = js_discovery_service.PROFILES.get(p, {})
        table.add_row(
            p,
            "✓" if cfg.get("include_inline", False) else "✗",
            "✓" if cfg.get("include_modules", False) else "✗",
            "✓" if cfg.get("include_manifests", False) else "✗",
            "✓" if cfg.get("include_workers", False) else "✗",
            "✓" if cfg.get("include_sourcemaps", False) else "✗",
            "✓" if cfg.get("include_historical", False) else "✗",
        )
    console.print(table)


@app.command("discover")
def discover_scripts(
    target: str = typer.Argument(..., help="Seed URL or target application host"),
    profile: str = typer.Option("comprehensive_js_intelligence", "--profile", "-p", help="Operational profile preset"),
    max_scripts: int = typer.Option(500, "--max-scripts", "-m", help="Maximum scripts to inventory"),
    inline: bool = typer.Option(True, "--inline/--no-inline", help="Audit and hash inline script blocks"),
    modules: bool = typer.Option(True, "--modules/--no-modules", help="Extract ES modulepreloads and import maps"),
    manifests: bool = typer.Option(True, "--manifests/--no-manifests", help="Inspect framework build manifests"),
    workers: bool = typer.Option(True, "--workers/--no-workers", help="Track Web Workers and Service Workers"),
    sourcemaps: bool = typer.Option(True, "--sourcemaps/--no-sourcemaps", help="Audit sourceMappingURL comments"),
    libraries: bool = typer.Option(True, "--libs/--no-libs", help="Fingerprint third-party libraries"),
    cdn: bool = typer.Option(True, "--cdn/--no-cdn", help="Correlate CDN infrastructure"),
    historical: bool = typer.Option(True, "--historical/--no-historical", help="Compare against web archives"),
    allow_private: bool = typer.Option(False, "--allow-private-ips", help="Allow private/loopback IP scanning"),
):
    """Execute deep JavaScript asset discovery, classification, and inventory gathering."""
    console.print(f"[bold blue]Starting Deep JavaScript Discovery on:[/] [cyan]{target}[/] (Profile: [yellow]{profile}[/])")

    config = JsDiscoveryConfig(
        target=target,
        profile=profile,
        max_scripts=max_scripts,
        include_inline=inline,
        include_modules=modules,
        include_manifests=manifests,
        include_workers=workers,
        include_sourcemaps=sourcemaps,
        include_libraries=libraries,
        include_cdn_correlation=cdn,
        include_historical=historical,
        allow_private_ips=allow_private,
    )

    try:
        session = asyncio.run(js_discovery_service.discover_javascript_assets(config))
    except Exception as e:
        console.print(f"[bold red]Discovery Error:[/] {e}")
        raise typer.Exit(code=1)

    table = Table(title=f"JavaScript Discovery Summary — {target}")
    table.add_column("Session ID", style="cyan")
    table.add_column("Scripts", style="green", justify="right")
    table.add_column("Inline Blocks", style="magenta", justify="right")
    table.add_column("Chunks", style="yellow", justify="right")
    table.add_column("Modules", style="blue", justify="right")
    table.add_column("CDN Hosted", style="white", justify="right")
    table.add_column("SourceMaps", style="red", justify="right")

    table.add_row(
        session.session_id,
        str(session.total_scripts_discovered),
        str(session.total_inline_blocks),
        str(session.total_chunks_identified),
        str(session.total_modules_discovered),
        str(session.cdn_hosted_count),
        str(session.sourcemap_count),
    )
    console.print(table)
    console.print(f"\n[green]Session saved:[/] [bold]{session.session_id}[/]. Use 'reconx js-discovery inventory {session.session_id}' to view assets.")


@app.command("inventory")
def show_inventory(
    session_id: str = typer.Argument(..., help="Session ID from discover command"),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by script category"),
    hosting: Optional[str] = typer.Option(None, "--hosting", help="Filter by hosting classification"),
):
    """Display cataloged JavaScript assets for a discovery session."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"JavaScript Asset Inventory — {session.target} ({session_id})")
    table.add_column("Script URL", style="cyan", max_width=45, overflow="fold")
    table.add_column("Category", style="green")
    table.add_column("Hosting", style="magenta")
    table.add_column("Build Tool", style="yellow")
    table.add_column("Size", style="blue", justify="right")
    table.add_column("SourceMap", style="red", justify="center")
    table.add_column("Libraries", style="bold green")

    for item in session.items:
        if category and item.script_category.value != category.lower():
            continue
        if hosting and item.hosting_classification.value != hosting.lower():
            continue
        table.add_row(
            item.url.split("/")[-1] or item.url,
            item.script_category.value,
            item.hosting_classification.value,
            item.build_tool.value,
            str(item.content_length) if item.content_length else "-",
            "✓" if item.has_source_map else "✗",
            ", ".join(item.libraries) if item.libraries else "-",
        )
    console.print(table)


@app.command("inline")
def show_inline(session_id: str = typer.Argument(..., help="Session ID")):
    """List audited inline script blocks with hashes and module syntax markers."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Inline Script Blocks — {session.target}")
    table.add_column("Index", style="cyan", justify="right")
    table.add_column("Type", style="green")
    table.add_column("Length (chars)", style="yellow", justify="right")
    table.add_column("SHA-256 Digest", style="magenta")
    table.add_column("Module Syntax", style="blue", justify="center")
    table.add_column("Snippet Preview", style="white", max_width=40, overflow="fold")

    for inl in session.inline_scripts:
        table.add_row(
            str(inl.position_index),
            inl.script_type,
            str(inl.char_length),
            inl.hash_sha256[:16] + "...",
            "✓" if inl.has_module_syntax else "✗",
            inl.raw_snippet,
        )
    console.print(table)


@app.command("manifests")
def show_manifests(session_id: str = typer.Argument(..., help="Session ID")):
    """List identified framework build manifests and chunk mappings."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    if not session.manifests:
        console.print("[green]No framework build manifests identified in this session.[/]")
        return

    table = Table(title=f"Build Manifests — {session.target}")
    table.add_column("Manifest ID", style="cyan")
    table.add_column("Framework / Tool", style="bold green")
    table.add_column("Manifest URL", style="yellow", max_width=40, overflow="fold")
    table.add_column("Chunks Count", style="magenta", justify="right")
    table.add_column("Evidence", style="white")

    for man in session.manifests:
        table.add_row(
            man.manifest_id,
            man.manifest_type.value,
            man.manifest_url,
            str(len(man.referenced_chunks)),
            "; ".join(man.evidence[:2]),
        )
    console.print(table)


@app.command("dependencies")
def show_dependencies(session_id: str = typer.Argument(..., help="Session ID")):
    """List mapped JavaScript dependency relationships."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"JavaScript Dependencies — {session.target}")
    table.add_column("Source", style="cyan", max_width=35, overflow="fold")
    table.add_column("Relationship", style="yellow")
    table.add_column("Target", style="green", max_width=35, overflow="fold")
    table.add_column("Context", style="blue")

    for dep in session.dependencies:
        table.add_row(
            dep.source_id.split("/")[-1] or dep.source_id,
            dep.relationship_type.value,
            dep.target_id.split("/")[-1] or dep.target_id,
            dep.context or "-",
        )
    console.print(table)


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Session ID"),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json, jsonl, csv, markdown, html"),
):
    """Export JavaScript discovery session data."""
    try:
        content = js_discovery_service.export_session(session_id, format)
        console.print(content)
    except Exception as e:
        console.print(f"[bold red]Export Error:[/] {e}")
        raise typer.Exit(code=1)
