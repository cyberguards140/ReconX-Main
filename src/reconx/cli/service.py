"""
ReconX Stage 19 — Service Identification, Protocol Recognition & Network Service Classification CLI.
Provides full command-line parity for protocol identification, service verification,
multi-source consensus, temporal drift tracking, and catalogue inspection.
"""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.services.models import ServiceConfidence, ServiceState
from reconx.core.services.service import service_identification_service

app = typer.Typer(
    name="service",
    help="Network service identification and protocol recognition commands",
    no_args_is_help=True,
)
console = Console()


@app.command("identify")
def identify_cmd(
    target: str = typer.Argument(..., help="Target host, domain, or IP address"),
    port: int = typer.Option(..., "-p", "--port", help="Network port number (1-65535)"),
    transport: str = typer.Option("tcp", "--transport", "-t", help="Transport protocol: tcp or udp"),
    protocol: Optional[str] = typer.Option(None, "--protocol", "-P", help="Candidate protocol hint (e.g. http, ssh, mysql)"),
    tool: str = typer.Option("native_prober", "--tool", help="Detector tool: native_prober, nmap, or zgrab2"),
    timeout: float = typer.Option(3.0, "--timeout", help="Socket probe timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private network ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback targets (127.0.0.0/8)"),
):
    """Identify service and protocol operating on a single target port."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    console.print(f"[bold cyan]Probing service on:[/bold cyan] {target}:{port}/{transport} ([dim]tool: {tool}[/dim])")

    try:
        obs = asyncio.run(
            service_identification_service.identify_service(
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
        console.print(f"[bold red]Service identification error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(title=f"Service Identity: {obs.target}:{obs.port}/{obs.transport}", header_style="bold magenta")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="bold")

    state_color = "green" if obs.state == ServiceState.IDENTIFIED else ("yellow" if obs.state == ServiceState.PROBABLE else "red")
    conf_color = "green" if obs.confidence == ServiceConfidence.CONFIRMED else ("cyan" if obs.confidence == ServiceConfidence.HIGH else "yellow")

    table.add_row("Protocol", obs.protocol.upper())
    table.add_row("Service Name", obs.service_name)
    table.add_row("State", f"[{state_color}]{obs.state.value.upper()}[/{state_color}]")
    table.add_row("Confidence", f"[{conf_color}]{obs.confidence.value.upper()} ({obs.confidence_score})[/{conf_color}]")
    table.add_row("Detection Method", obs.detection_method.value)
    table.add_row("Product", obs.product or "-")
    table.add_row("Vendor", obs.vendor or "-")
    table.add_row("Version Hint", obs.version_hint or "-")
    table.add_row("TLS Observed", "Yes" if obs.tls_observed else "No")
    if obs.tls_version:
        table.add_row("TLS Version", obs.tls_version)
    if obs.alpn_selected:
        table.add_row("ALPN", obs.alpn_selected)
    if obs.cert_fingerprint:
        table.add_row("Cert Fingerprint", obs.cert_fingerprint[:16] + "...")
    if obs.starttls_observed:
        table.add_row("STARTTLS", "Negotiated")
    if obs.banner:
        table.add_row("Banner", obs.banner[:80] + ("..." if len(obs.banner) > 80 else ""))
    if obs.rtt_ms:
        table.add_row("Latency", f"{obs.rtt_ms} ms")
    table.add_row("Tool", obs.tool_id)

    console.print(table)


@app.command("from-ports")
def from_ports_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    ports: Optional[str] = typer.Option(None, "-p", "--ports", help="Optional comma-separated port list; defaults to open ports from Stage 18 inventory"),
    tool: str = typer.Option("native_prober", "--tool", help="Detector tool: native_prober or nmap"),
    concurrency: int = typer.Option(5, "--concurrency", "-c", help="Concurrent probe tasks"),
    timeout: float = typer.Option(3.0, "--timeout", help="Timeout per probe"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback addresses"),
):
    """Identify services on open ports from Stage 18 inventory or explicit list."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    port_list: Optional[list[int]] = None
    if ports:
        port_list = [int(p.strip()) for p in ports.split(",") if p.strip().isdigit()]

    console.print(f"[bold cyan]Identifying host services on:[/bold cyan] {target}")

    try:
        dossier = asyncio.run(
            service_identification_service.identify_host_services(
                target=target,
                ports=port_list,
                tool=tool,
                scope=scope,
                concurrency=concurrency,
                timeout=timeout,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Host service identification error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(
        title=f"Host Service Dossier: {dossier.target} ({dossier.canonical_ip}) — {dossier.identified_count} identified, {dossier.probable_count} probable",
        header_style="bold magenta",
    )
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Proto", style="dim")
    table.add_column("Protocol", style="bold green")
    table.add_column("Service", style="yellow")
    table.add_column("Product", style="white")
    table.add_column("Version", style="dim")
    table.add_column("State", style="bold")
    table.add_column("Confidence", justify="right")
    table.add_column("TLS", justify="center")

    for s in dossier.services:
        st_color = "green" if s.state == ServiceState.IDENTIFIED else ("yellow" if s.state == ServiceState.PROBABLE else "dim")
        table.add_row(
            str(s.port),
            s.transport.upper(),
            s.protocol.upper(),
            s.service_name,
            s.product or "-",
            s.version_hint or "-",
            f"[{st_color}]{s.state.value}[/{st_color}]",
            f"{s.confidence_score:.2f}",
            "[green]✓[/green]" if s.tls_observed else "-",
        )

    console.print(table)
    console.print(f"[dim]Completed {dossier.total_services_checked} services in {dossier.duration_seconds}s via {dossier.tool_id}[/dim]")


@app.command("proto")
def proto_cmd(
    protocol: str = typer.Argument(..., help="Protocol key to probe (e.g. ssh, http, mysql, redis)"),
    target: str = typer.Argument(..., help="Target host or IP address"),
    port: int = typer.Option(..., "-p", "--port", help="Target port number"),
    timeout: float = typer.Option(3.0, "--timeout", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback addresses"),
):
    """Execute a dedicated single-protocol probe handshake against a specific port."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    console.print(f"[bold cyan]Running {protocol.upper()} probe on:[/bold cyan] {target}:{port}")

    try:
        obs = asyncio.run(
            service_identification_service.identify_service(
                target=target,
                port=port,
                protocol=protocol,
                tool="native_prober",
                scope=scope,
                timeout=timeout,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Probe error:[/bold red] {e}")
        raise typer.Exit(code=1)

    matched = obs.protocol.lower() == protocol.lower() and obs.state == ServiceState.IDENTIFIED
    if matched:
        console.print(f"[bold green]✓ Confirmed {protocol.upper()}:[/bold green] {obs.service_name} ({obs.confidence.value}, score {obs.confidence_score})")
        if obs.banner:
            console.print(f"  [dim]Banner:[/dim] {obs.banner}")
    else:
        console.print(f"[bold yellow]✗ Port does not match {protocol.upper()}:[/bold yellow] state is {obs.state.value} ({obs.service_name})")


@app.command("catalogue")
def catalogue_cmd(
    category: Optional[str] = typer.Option(None, "-c", "--category", help="Filter by protocol category (e.g. web, db, mail, remote_access)"),
):
    """List all 32 catalogued network services and protocols."""
    protos = service_identification_service.list_protocols(category=category)

    table = Table(title=f"ReconX Protocol Recognition Catalogue ({len(protos)} protocols)", header_style="bold magenta")
    table.add_column("Protocol ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Category", style="green")
    table.add_column("Default Ports", style="yellow")
    table.add_column("Transport", style="dim")
    table.add_column("TLS", justify="center")
    table.add_column("STARTTLS", justify="center")

    for p in protos:
        table.add_row(
            p.id,
            p.name,
            p.category,
            ", ".join(str(port) for port in p.default_ports),
            p.transport.upper(),
            "[green]Yes[/green]" if p.tls_required else "-",
            "[cyan]Yes[/cyan]" if p.starttls_supported else "-",
        )

    console.print(table)


@app.command("compare")
def compare_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    port: int = typer.Option(..., "-p", "--port", help="Network port number"),
    transport: str = typer.Option("tcp", "-t", "--transport", help="Transport protocol: tcp or udp"),
    tools: str = typer.Option("native_prober,nmap", "--tools", help="Comma-separated tools to run and compare"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback addresses"),
):
    """Probe service with multiple detection tools and correlate consensus."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    tool_list = [t.strip() for t in tools.split(",") if t.strip()]

    console.print(f"[bold cyan]Comparing detection tools on:[/bold cyan] {target}:{port}/{transport}")

    try:
        comparison = asyncio.run(
            service_identification_service.compare_sources(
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
        title=f"Multi-Source Consensus: {comparison.target}:{comparison.port} => {comparison.consensus_protocol.upper()} ({comparison.consensus_service})",
        header_style="bold magenta",
    )
    table.add_column("Tool", style="cyan")
    table.add_column("Protocol", style="green")
    table.add_column("Service Name", style="yellow")
    table.add_column("State", style="white")
    table.add_column("Confidence", justify="right")

    for obs in comparison.observations:
        table.add_row(
            obs.tool_id,
            obs.protocol.upper(),
            obs.service_name,
            obs.state.value,
            f"{obs.confidence_score:.2f}",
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
    """View temporal service identity drift and state transitions across scans."""
    transitions = service_identification_service.get_history(target)

    if not transitions:
        console.print(f"[yellow]No historical service drift recorded for target:[/yellow] {target}")
        return

    table = Table(title=f"Historical Service Drift: {target}", header_style="bold magenta")
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Transition", style="bold")
    table.add_column("Previous Protocol", style="dim")
    table.add_column("Current Protocol", style="green")
    table.add_column("Details", style="white")
    table.add_column("Observed At", style="dim")

    for t in transitions:
        trans_color = "green" if t.transition_type == "NEW_SERVICE" else ("red" if t.transition_type in ("PROTOCOL_CHANGED", "UNRESPONSIVE") else "white")
        table.add_row(
            str(t.port),
            f"[{trans_color}]{t.transition_type}[/{trans_color}]",
            t.previous_protocol or "-",
            t.current_protocol,
            t.details or "-",
            t.last_seen.strftime("%Y-%m-%d %H:%M:%S"),
        )

    console.print(table)


@app.command("tools")
def tools_cmd():
    """List service detection tool capabilities and installation status."""
    tools = service_identification_service.list_tools()

    table = Table(title="Service Identification Tool Engines", header_style="bold magenta")
    table.add_column("Tool ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Installed", justify="center")
    table.add_column("Version", style="dim")
    table.add_column("Capabilities", style="yellow")

    for t in tools:
        inst_str = "[green]✓ Yes[/green]" if t["is_installed"] else "[red]✗ No[/red]"
        table.add_row(
            t["tool_id"],
            t["name"],
            inst_str,
            t.get("version") or "-",
            t["description"][:60] + "...",
        )

    console.print(table)
