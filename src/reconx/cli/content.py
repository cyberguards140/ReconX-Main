"""ReconX Stage 28 — Content & Directory Discovery CLI Interface.

Provides terminal commands for profile inspection, wordlist management,
content/directory discovery sweeps, hierarchy visualization, and export.
"""

from __future__ import annotations

import asyncio
from typing import List, Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from reconx.core.content.models import (
    ContentDiscoveryConfig,
    ContentDiscoveryMode,
    DirectoryHierarchyNode,
)
from reconx.core.content.service import content_discovery_service

app = typer.Typer(help="Web Content & Directory Discovery Subsystem (Stage 28)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List operational Content & Directory Discovery profiles."""
    profiles = content_discovery_service.get_profiles()
    table = Table(title="Content & Directory Discovery Profiles (Stage 28)")
    table.add_column("Profile Key", style="cyan", no_wrap=True)
    table.add_column("Name", style="green")
    table.add_column("Mode", style="yellow")
    table.add_column("Max Candidates", style="magenta")
    table.add_column("Threads", style="blue")
    table.add_column("Description")

    for key, p in profiles.items():
        table.add_row(
            key,
            p["name"],
            str(p.get("discovery_mode", "directory")),
            str(p.get("max_candidates", 500)),
            str(p.get("concurrency", 10)),
            p["description"],
        )
    console.print(table)


@app.command("wordlists")
def list_wordlists():
    """List available built-in and registered custom wordlists."""
    wordlists = content_discovery_service.wordlist_manager.list_wordlists()
    table = Table(title="Content Discovery Wordlists (Stage 28)")
    table.add_column("ID", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Entries", style="magenta")
    table.add_column("Type", style="yellow")
    table.add_column("Source")

    for w in wordlists:
        w_type = "Builtin" if w.is_builtin else "Custom / Disk"
        table.add_row(w.wordlist_id, w.name, str(w.entry_count), w_type, w.source)
    console.print(table)


@app.command("discover")
def discover_content(
    target: str = typer.Argument(..., help="Target domain or base URL"),
    profile: str = typer.Option("standard_discovery", "--profile", "-p", help="Discovery profile name"),
    mode: str = typer.Option("directory", "--mode", "-m", help="Discovery mode (directory, file, extension, known_resource, custom_candidate, targeted_path)"),
    wordlist: Optional[List[str]] = typer.Option(None, "--wordlist", "-w", help="Wordlist ID or file path"),
    extensions: Optional[str] = typer.Option(None, "--extensions", "-x", help="Comma-separated extensions"),
    concurrency: Optional[int] = typer.Option(None, "--concurrency", "-t", help="Concurrent probe threads"),
    max_candidates: Optional[int] = typer.Option(None, "--max-candidates", "-c", help="Maximum candidate budget"),
    timeout: Optional[float] = typer.Option(None, "--timeout", help="Request timeout seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", is_flag=True, help="Allow private/internal targets"),
):
    """Execute content & directory discovery sweep against target."""
    overrides = {}
    if mode:
        overrides["discovery_mode"] = ContentDiscoveryMode(mode)
    if wordlist:
        overrides["wordlists"] = list(wordlist)
    if extensions:
        overrides["custom_extensions"] = [e.strip().lstrip(".") for e in extensions.split(",") if e.strip()]
    if concurrency:
        overrides["concurrency"] = concurrency
    if max_candidates:
        overrides["max_candidates"] = max_candidates
    if timeout:
        overrides["timeout"] = timeout
    if allow_private:
        overrides["allow_private"] = allow_private

    cfg = content_discovery_service.create_config_from_profile(target, profile, **overrides)
    console.print(f"[bold cyan]Initiating Content Discovery for:[/bold cyan] {target} (Mode: {cfg.discovery_mode.value})")

    session = asyncio.run(content_discovery_service.discover_content(cfg))

    if session.status == "failed":
        console.print(f"[bold red]Discovery Failed:[/bold red] {'; '.join(session.errors)}")
        return

    console.print(
        f"[bold green]Discovery Completed:[/bold green] Session `{session.session_id}` in {session.duration_seconds:.2f}s\n"
        f"Candidates Generated: {session.candidates_generated} | Requests Sent: {session.requests_sent} | "
        f"Resources Discovered: [bold cyan]{session.resources_discovered}[/bold cyan] | "
        f"Soft-404: {session.soft_404_count} | Wildcards: {session.wildcard_count}"
    )

    resources = content_discovery_service.get_resources(session.session_id)
    if resources:
        table = Table(title=f"Discovered Web Resources ({len(resources)})")
        table.add_column("Path", style="cyan")
        table.add_column("Status", style="green")
        table.add_column("Category", style="yellow")
        table.add_column("Size", style="magenta")
        table.add_column("Content Type")

        for r in resources[:30]:
            table.add_row(r.path, str(r.status_code), r.resource_category.value, f"{r.content_length}B", r.content_type or "N/A")
        console.print(table)
        if len(resources) > 30:
            console.print(f"[dim]... and {len(resources) - 30} more resources. Use 'export' to save all.[/dim]")


@app.command("hierarchy")
def show_hierarchy(
    session_id: str = typer.Argument(..., help="Content discovery session ID"),
):
    """Render reconstructed directory hierarchy tree for session."""
    hierarchy = content_discovery_service.get_hierarchy(session_id)
    if not hierarchy:
        console.print(f"[red]No hierarchy found for session {session_id}[/red]")
        return

    tree = Tree(f"[bold cyan]/{session_id}[/bold cyan] (Total Descendants: {hierarchy.total_descendants_count})")

    def add_tree_nodes(parent_tree: Tree, node: DirectoryHierarchyNode):
        for name, child in sorted(node.children.items()):
            icon = "📁" if child.is_directory else "📄"
            label = f"{icon} [bold]{name}[/bold] (Descendants: {child.total_descendants_count})"
            sub = parent_tree.add(label)
            add_tree_nodes(sub, child)

    add_tree_nodes(tree, hierarchy)
    console.print(tree)


@app.command("resources")
def list_resources(
    session_id: str = typer.Argument(..., help="Content discovery session ID"),
    limit: int = typer.Option(50, "--limit", "-l", help="Limit number of resources"),
):
    """List confirmed web resources discovered in session."""
    resources = content_discovery_service.get_resources(session_id)
    if not resources:
        console.print(f"[yellow]No resources found for session {session_id}[/yellow]")
        return

    table = Table(title=f"Resources for Session {session_id}")
    table.add_column("Path", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Category", style="yellow")
    table.add_column("MIME", style="blue")
    table.add_column("URL")

    for r in resources[:limit]:
        table.add_row(r.path, str(r.status_code), r.resource_category.value, r.content_type or "N/A", r.canonical_url)
    console.print(table)


@app.command("compare")
def compare_session(
    session_id: str = typer.Argument(..., help="Content discovery session ID"),
    crawl_session: Optional[str] = typer.Option(None, "--crawl-session", help="Stage 25 crawl session ID"),
    archive_session: Optional[str] = typer.Option(None, "--archive-session", help="Stage 27 archive session ID"),
):
    """Execute cross-stage comparative correlation with crawl and archive intelligence."""
    report = content_discovery_service.compare_content(session_id, crawl_session, archive_session)
    console.print(
        f"[bold green]Content Comparison Report:[/bold green] Target: `{report.target}`\n"
        f"Total Discovered: {report.total_content_discovered} | Crawl URLs: {report.total_live_crawl_urls} | "
        f"Archive URLs: {report.total_historical_urls}"
    )

    table = Table(title="Delta Breakdown")
    table.add_column("Delta Status", style="cyan")
    table.add_column("Count", style="magenta")
    for st, count in report.delta_breakdown.items():
        table.add_row(st, str(count))
    console.print(table)


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Content discovery session ID"),
    format: str = typer.Option("json", "--format", "-f", help="Format: json, jsonl, csv, markdown, html"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file path"),
):
    """Export discovery results to structured formats."""
    data = content_discovery_service.export_results(session_id, format)
    if not data:
        console.print(f"[red]No data found to export for session {session_id}[/red]")
        return

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(data)
        console.print(f"[bold green]Saved {format.upper()} report to:[/bold green] {output}")
    else:
        typer.echo(data)
