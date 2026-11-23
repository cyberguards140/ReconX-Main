"""
ReconX Stage 18 — Port Discovery & Network Service Enumeration CLI Subsystem.
Provides full command-line parity for active port discovery, presets,
multi-tool comparison, history tracking, and scanner diagnostic telemetry.
"""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from reconx.core.ports.models import (
    PortProtocol,
    PortState,
    ScanTechnique,
    TargetScopeSpec,
)
from reconx.core.ports.service import port_discovery_service

app = typer.Typer(
    name="port",
    help="Active port discovery and network service enumeration commands",
    no_args_is_help=True,
)
console = Console()


@app.command("scan")
def scan_cmd(
    target: str = typer.Argument(..., help="Target host, domain, or IP address to scan"),
    ports: str = typer.Option("top_100", "-p", "--ports", help="Ports spec (e.g. '80,443', '1-1000', or preset 'web', 'top_10')"),
    protocol: str = typer.Option("tcp", "--protocol", "-P", help="Transport protocol: tcp or udp"),
    tool: str = typer.Option("auto", "--tool", "-t", help="Scanner engine: auto, nmap, naabu, native"),
    timing: str = typer.Option("-T4", "--timing", help="Nmap timing template (-T0 to -T5)"),
    timeout: float = typer.Option(2.0, "--timeout", help="Socket probe timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow scanning RFC1918 private network ranges"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow scanning loopback 127.0.0.0/8 / ::1"),
):
    """Scan open ports on target host with scope enforcement and normalized telemetry."""
    proto = PortProtocol.UDP if protocol.lower() == "udp" else PortProtocol.TCP
    scope = TargetScopeSpec(
        allow_private=allow_private,
        allow_loopback=allow_loopback,
    )

    console.print(f"[bold cyan]Scanning target:[/bold cyan] {target} ([dim]{proto.value.upper()}[/dim])")

    try:
        inv = asyncio.run(
            port_discovery_service.scan_target(
                target=target,
                port_spec=ports,
                protocol=proto,
                tool=tool,
                timing=timing,
                timeout_seconds=timeout,
                scope=scope,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Scan error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(title=f"Port Inventory: {inv.target} ({inv.canonical_ip})", header_style="bold magenta")
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Proto", style="dim")
    table.add_column("State", style="bold")
    table.add_column("Service Hint", style="yellow")
    table.add_column("Reason", style="dim")
    table.add_column("Latency (ms)", justify="right")
    table.add_column("Tool", style="green")

    for p in inv.ports:
        state_color = "green" if p.state == PortState.OPEN else ("red" if p.state == PortState.CLOSED else "yellow")
        table.add_row(
            str(p.port),
            p.protocol.value.upper(),
            f"[{state_color}]{p.state.value}[/{state_color}]",
            p.service_hint or "-",
            p.reason or "-",
            f"{p.rtt_ms:.1f}" if p.rtt_ms is not None else "-",
            p.tool_id,
        )

    console.print(table)
    console.print(
        f"[dim]Total: {inv.total_ports_probed} probed | [green]{inv.open_ports_count} open[/green] | "
        f"[red]{inv.closed_ports_count} closed[/red] | [yellow]{inv.filtered_ports_count} filtered[/yellow] "
        f"in {inv.scan_duration_seconds:.2f}s via {inv.tool_id}[/dim]"
    )


@app.command("tcp")
def tcp_cmd(
    target: str = typer.Argument(..., help="Target host or IP address to scan"),
    ports: str = typer.Option("top_100", "-p", "--ports", help="Ports spec or preset"),
    tool: str = typer.Option("auto", "--tool", "-t", help="Scanner engine: auto, nmap, naabu, native"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private IPs"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback IPs"),
):
    """Convenience shortcut for TCP port scanning."""
    scan_cmd(
        target=target,
        ports=ports,
        protocol="tcp",
        tool=tool,
        timing="-T4",
        timeout=2.0,
        allow_private=allow_private,
        allow_loopback=allow_loopback,
    )


@app.command("udp")
def udp_cmd(
    target: str = typer.Argument(..., help="Target host or IP address to scan"),
    ports: str = typer.Option("udp_common", "-p", "--ports", help="UDP ports spec or preset"),
    tool: str = typer.Option("auto", "--tool", "-t", help="Scanner engine: auto, nmap, native"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC1918 private IPs"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback IPs"),
):
    """Convenience shortcut for UDP port scanning."""
    scan_cmd(
        target=target,
        ports=ports,
        protocol="udp",
        tool=tool,
        timing="-T4",
        timeout=2.0,
        allow_private=allow_private,
        allow_loopback=allow_loopback,
    )


@app.command("common")
def common_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    category: str = typer.Option("top_100", "--category", "-c", help="Preset category: web, mail, dns, database, admin, top_10, top_50, top_100"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private IPs"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback"),
):
    """Scan standard common ports according to selected infrastructure preset."""
    scan_cmd(
        target=target,
        ports=category,
        protocol="tcp",
        tool="auto",
        timing="-T4",
        timeout=2.0,
        allow_private=allow_private,
        allow_loopback=allow_loopback,
    )


@app.command("all")
def all_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    confirm: bool = typer.Option(False, "--confirm", "-y", help="Confirm execution of exhaustive 65,535-port scan"),
    tool: str = typer.Option("auto", "--tool", "-t", help="Scanner engine"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private IPs"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback"),
):
    """Exhaustive full TCP port scan (1-65535). Requires explicit confirmation."""
    if not confirm:
        console.print("[bold yellow]Warning:[/bold yellow] Full TCP port scan sends 65,535 probes and consumes significant network bandwidth.")
        console.print("Re-run with [bold cyan]--confirm[/bold cyan] to authorize execution.")
        raise typer.Exit(code=1)

    scan_cmd(
        target=target,
        ports="full_tcp",
        protocol="tcp",
        tool=tool,
        timing="-T4",
        timeout=2.0,
        allow_private=allow_private,
        allow_loopback=allow_loopback,
    )


@app.command("presets")
def presets_cmd():
    """List all available standardized port presets."""
    presets = port_discovery_service.list_presets()
    table = Table(title="Curated Port Presets", header_style="bold blue")
    table.add_column("Preset ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Category", style="yellow")
    table.add_column("Count", justify="right")
    table.add_column("Ports (sample)", style="dim")

    for p in presets:
        sample = ", ".join(str(x) for x in p.ports[:8])
        if len(p.ports) > 8:
            sample += f" ... (+{len(p.ports) - 8} more)"
        table.add_row(
            p.id,
            p.name,
            p.category,
            str(len(p.ports)),
            sample,
        )

    console.print(table)


@app.command("compare")
def compare_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    ports: str = typer.Option("web", "-p", "--ports", help="Ports spec or preset to compare"),
    tools: str = typer.Option("native,nmap", "--tools", help="Comma-separated scanner list to compare"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow private IPs"),
    allow_loopback: bool = typer.Option(False, "--allow-loopback", help="Allow loopback"),
):
    """Execute multi-tool discovery and display correlation and conflict analysis."""
    scope = TargetScopeSpec(allow_private=allow_private, allow_loopback=allow_loopback)
    tool_list = [t.strip() for t in tools.split(",") if t.strip()]

    console.print(f"[bold cyan]Comparing scanners:[/bold cyan] {', '.join(tool_list)} on {target}")

    try:
        comparisons = asyncio.run(
            port_discovery_service.compare_tools(
                target=target,
                port_spec=ports,
                tools=tool_list,
                scope=scope,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Comparison error:[/bold red] {e}")
        raise typer.Exit(code=1)

    table = Table(title=f"Multi-Tool Comparison: {target}", header_style="bold green")
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Proto", style="dim")
    table.add_column("Consensus", style="bold")
    table.add_column("Conflict?", justify="center")
    table.add_column("Observations by Tool", style="yellow")
    table.add_column("Confidence", justify="right")

    for comp in comparisons:
        conflict_str = "[bold red]YES[/bold red]" if comp.has_conflict else "[dim]No[/dim]"
        obs_summary = ", ".join(f"{o.tool_id}:{o.state.value}" for o in comp.observations)
        table.add_row(
            str(comp.port),
            comp.protocol.value.upper(),
            comp.consensus_state.value,
            conflict_str,
            obs_summary,
            f"{comp.confidence:.2f}",
        )

    console.print(table)


@app.command("history")
def history_cmd(
    target: str = typer.Argument(..., help="Target host or IP address to inspect"),
):
    """Inspect temporal state drift and port transitions for target."""
    transitions = port_discovery_service.get_history(target)
    if not transitions:
        console.print(f"[yellow]No historical port transitions recorded for target '{target}'.[/yellow]")
        return

    table = Table(title=f"Port State History: {target}", header_style="bold cyan")
    table.add_column("Port", style="cyan", justify="right")
    table.add_column("Proto", style="dim")
    table.add_column("Transition", style="bold")
    table.add_column("Current State", style="green")
    table.add_column("Previous State", style="dim")
    table.add_column("Details", style="yellow")

    for t in transitions:
        t_color = "green" if t.transition_type == "NEW_OPEN" else ("red" if t.transition_type == "CLOSED_CONFIRMED" else "yellow")
        table.add_row(
            str(t.port),
            t.protocol.value.upper(),
            f"[{t_color}]{t.transition_type}[/{t_color}]",
            t.current_state.value,
            t.previous_state.value if t.previous_state else "-",
            t.details or "-",
        )

    console.print(table)


@app.command("tools")
def tools_cmd():
    """Display installed scanner status, version, and privilege diagnosis."""
    tools = port_discovery_service.list_tools()
    table = Table(title="Port Scanner Ecosystem Health", header_style="bold blue")
    table.add_column("Tool ID", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Installed", justify="center")
    table.add_column("Version", style="dim")
    table.add_column("Privileged (Raw Sockets)", justify="center")
    table.add_column("Supported Protocols", style="yellow")
    table.add_column("Default Technique", style="green")

    for t in tools:
        inst_str = "[bold green]YES[/bold green]" if t["is_installed"] else "[bold red]NO[/bold red]"
        priv_str = "[bold green]YES[/bold green]" if t["is_privileged"] else "[yellow]NO (unprivileged fallback)[/yellow]"
        table.add_row(
            t["tool_id"],
            t["name"],
            inst_str,
            t["version"] or "-",
            priv_str,
            ", ".join(t["supported_protocols"]).upper(),
            t["default_technique"],
        )

    console.print(table)
