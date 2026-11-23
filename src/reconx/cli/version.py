"""
ReconX Stage 20 — Service Version, Product Fingerprinting & Banner Intelligence CLI.
Provides full command-line parity for deep service fingerprinting, version normalization,
multi-source consensus, temporal drift tracking, and fingerprint catalogue inspection.
"""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.versions.models import VersionConfidence, VersionDisclosureState
from reconx.core.versions.service import version_intelligence_service

app = typer.Typer(
    name="version",
    help="Advanced service version, product fingerprinting & banner intelligence commands",
    no_args_is_help=True,
)
console = Console()


@app.command("detect")
def detect_cmd(
    target: str = typer.Argument(..., help="Target host, domain, or IP address"),
    port: int = typer.Option(..., "-p", "--port", help="Network port number (1-65535)"),
    transport: str = typer.Option("tcp", "-t", "--transport", help="Transport layer: tcp or udp"),
    protocol: Optional[str] = typer.Option(None, "-P", "--protocol", help="Protocol hint (http, ssh, mysql, etc.)"),
    tool: str = typer.Option("native", "--tool", help="Detector tool: native or nmap"),
    timeout: float = typer.Option(3.0, "--timeout", help="Socket timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private IP ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback ranges"),
):
    """Detect product software, vendor, and normalized version on a single endpoint."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    console.print(f"[bold cyan]Collecting version intelligence on:[/bold cyan] {target}:{port}/{transport} ([dim]tool: {tool}[/dim])")

    try:
        obs = asyncio.run(
            version_intelligence_service.detect_service_version(
                target=target,
                port=port,
                transport=transport,
                protocol=protocol,
                tool=tool,
                scope=scope,
                timeout=timeout,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Version detection error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(title=f"Service Version Intelligence: {obs.target}:{obs.port}/{obs.transport}", header_style="bold magenta")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="bold")

    conf_color = "green" if obs.confidence == VersionConfidence.CONFIRMED else ("cyan" if obs.confidence == VersionConfidence.HIGH else "yellow")
    disc_color = "green" if obs.disclosure_state == VersionDisclosureState.EXPLICIT else ("yellow" if obs.disclosure_state == VersionDisclosureState.MASKED else "dim")

    table.add_row("Product", obs.product or "-")
    table.add_row("Vendor", obs.vendor or "-")
    table.add_row("Raw Version", obs.original_version or "[dim](version masked / withheld)[/dim]")
    if obs.normalized_version:
        table.add_row("Normalized Version", obs.normalized_version.formatted)
        table.add_row("SemVer Compliant", "Yes" if obs.normalized_version.is_semantic else "No")
        if obs.normalized_version.distribution_suffix:
            table.add_row("Distro Suffix", obs.normalized_version.distribution_suffix)
    if obs.version_family:
        table.add_row("Version Family", obs.version_family)
    if obs.os_hint:
        table.add_row("OS Hint", f"{obs.os_hint} ({obs.os_family or 'Unknown'})")
    table.add_row("Disclosure State", f"[{disc_color}]{obs.disclosure_state.value.upper()}[/{disc_color}]")
    table.add_row("Confidence", f"[{conf_color}]{obs.confidence.value.upper()} ({obs.confidence_score})[/{conf_color}]")
    table.add_row("Detection Method", obs.detection_method)
    if obs.fingerprint_id:
        table.add_row("Fingerprint ID", obs.fingerprint_id)
    if obs.banner_raw:
        table.add_row("Banner Raw", obs.banner_raw[:80] + ("..." if len(obs.banner_raw) > 80 else ""))
    table.add_row("Rationale", obs.confidence_rationale)
    if obs.rtt_ms:
        table.add_row("Latency", f"{obs.rtt_ms} ms")
    table.add_row("Tool Engine", f"{obs.tool_id} (v{obs.tool_version or '1.0'})")

    console.print(table)


@app.command("from-services")
def from_services_cmd(
    target: str = typer.Argument(..., help="Target host, domain, or IP address"),
    ports: Optional[str] = typer.Option(None, "-p", "--ports", help="Optional comma-separated port list; defaults to Stage 19 service observations"),
    tool: str = typer.Option("native", "--tool", help="Detector tool: native or nmap"),
    concurrency: int = typer.Option(5, "--concurrency", "-c", help="Concurrent probe tasks"),
    timeout: float = typer.Option(3.0, "--timeout", help="Timeout per probe"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback addresses"),
):
    """Detect product versions across all active services identified in Stage 19."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    port_list: Optional[list[int]] = None
    if ports:
        port_list = [int(p.strip()) for p in ports.split(",") if p.strip().isdigit()]

    console.print(f"[bold cyan]Running version intelligence across services on:[/bold cyan] {target}")

    try:
        dossier = asyncio.run(
            version_intelligence_service.detect_host_versions(
                target=target,
                ports=port_list,
                tool=tool,
                scope=scope,
                concurrency=concurrency,
                timeout=timeout,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Host version detection error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(
        title=f"Host Version Dossier: {dossier.target} ({dossier.canonical_ip}) — {dossier.confirmed_versions_count} confirmed, {dossier.masked_versions_count} masked",
        header_style="bold magenta",
    )
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Proto", style="dim")
    table.add_column("Product", style="bold green")
    table.add_column("Vendor", style="yellow")
    table.add_column("Version", style="white")
    table.add_column("OS Hint", style="dim")
    table.add_column("Disclosure", style="dim")
    table.add_column("Confidence", justify="right")

    for o in dossier.observations:
        conf_color = "green" if o.confidence == VersionConfidence.CONFIRMED else ("cyan" if o.confidence == VersionConfidence.HIGH else "yellow")
        table.add_row(
            str(o.port),
            o.transport.upper(),
            o.product or "-",
            o.vendor or "-",
            o.original_version or "[dim]masked[/dim]",
            o.os_hint or "-",
            o.disclosure_state.value,
            f"[{conf_color}]{o.confidence_score:.2f}[/{conf_color}]",
        )

    console.print(table)
    console.print(f"[dim]Completed {dossier.total_endpoints_probed} endpoints in {dossier.duration_seconds}s via {dossier.tool_id}[/dim]")


@app.command("catalogue")
def catalogue_cmd():
    """List all registered product and vendor fingerprint definitions."""
    fps = version_intelligence_service.list_fingerprints()

    table = Table(title=f"ReconX Product & Vendor Fingerprint Registry ({len(fps)} definitions)", header_style="bold magenta")
    table.add_column("Fingerprint ID", style="cyan")
    table.add_column("Product", style="bold green")
    table.add_column("Vendor", style="yellow")
    table.add_column("Protocol", style="dim")
    table.add_column("Family", style="white")
    table.add_column("Match Type", style="dim")
    table.add_column("Default Conf", style="cyan")

    for f in fps:
        table.add_row(
            f.fingerprint_id,
            f.product,
            f.vendor,
            f.protocol.upper(),
            f.service_family,
            f.match_type,
            f.default_confidence.value,
        )

    console.print(table)


@app.command("compare")
def compare_cmd(
    target: str = typer.Argument(..., help="Target host, domain, or IP address"),
    port: int = typer.Option(..., "-p", "--port", help="Network port number"),
    transport: str = typer.Option("tcp", "-t", "--transport", help="Transport layer: tcp or udp"),
    tools: str = typer.Option("native,nmap", "--tools", help="Comma-separated tools to run and compare"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback addresses"),
):
    """Probe endpoint with multiple tools and correlate consensus."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    tool_list = [t.strip() for t in tools.split(",") if t.strip()]

    console.print(f"[bold cyan]Comparing version detection tools on:[/bold cyan] {target}:{port}/{transport}")

    try:
        comparison = asyncio.run(
            version_intelligence_service.compare_sources(
                target=target,
                port=port,
                transport=transport,
                tools=tool_list,
                scope=scope,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Comparison error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(
        title=f"Multi-Source Consensus: {comparison.target}:{comparison.port} => {comparison.consensus_product} {comparison.consensus_version or '(masked)'}",
        header_style="bold magenta",
    )
    table.add_column("Tool", style="cyan")
    table.add_column("Product", style="green")
    table.add_column("Vendor", style="yellow")
    table.add_column("Version", style="white")
    table.add_column("Confidence", justify="right")

    for o in comparison.observations:
        table.add_row(
            o.tool_id,
            o.product or "-",
            o.vendor or "-",
            o.original_version or "[dim]masked[/dim]",
            f"{o.confidence_score:.2f}",
        )

    console.print(table)
    if comparison.has_conflict:
        console.print(f"[bold red]Conflict Notice:[/bold red] {comparison.conflict_details}")
    else:
        console.print("[bold green]Consensus reached across all tools.[/bold green]")


@app.command("history")
def history_cmd(
    target: str = typer.Argument(..., help="Target host or IP address to inspect drift for"),
):
    """View temporal version drift, upgrades/downgrades, and banner mutations across scans."""
    transitions = version_intelligence_service.get_history(target)

    if not transitions:
        console.print(f"[yellow]No historical version drift recorded for target:[/yellow] {target}")
        return

    table = Table(title=f"Historical Version Drift: {target}", header_style="bold magenta")
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Transition", style="bold")
    table.add_column("Previous Version", style="dim")
    table.add_column("Current Version", style="green")
    table.add_column("Details", style="white")
    table.add_column("Observed At", style="dim")

    for t in transitions:
        trans_color = "green" if t.transition_type in ("NEW_PRODUCT", "NEW_VERSION") else ("red" if t.transition_type in ("PRODUCT_CHANGED", "VERSION_CHANGED", "UNRESPONSIVE") else "white")
        table.add_row(
            str(t.port),
            f"[{trans_color}]{t.transition_type}[/{trans_color}]",
            f"{t.previous_product or ''} {t.previous_version or ''}".strip() or "-",
            f"{t.current_product or ''} {t.current_version or ''}".strip() or "-",
            t.details or "-",
            t.last_seen.strftime("%Y-%m-%d %H:%M:%S"),
        )

    console.print(table)


@app.command("tools")
def tools_cmd():
    """List service version detection tool capabilities and installation status."""
    tools = version_intelligence_service.list_tools()

    table = Table(title="Service Version & Banner Intelligence Tools", header_style="bold magenta")
    table.add_column("Tool ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Installed", justify="center")
    table.add_column("Version", style="dim")
    table.add_column("Description", style="white")

    for t in tools:
        inst_str = "[green]✓ Yes[/green]" if t["is_installed"] else "[red]✗ No[/red]"
        table.add_row(
            t["tool_id"],
            t["name"],
            inst_str,
            t.get("version") or "-",
            t["description"],
        )

    console.print(table)
