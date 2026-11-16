"""ReconX CLI: Network and Service Enumeration Commands."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from reconx.core.recon.network_enum import NetworkEnumerationEngine

app = typer.Typer(help="Network port enumeration, host liveliness, services and banners")
console = Console()


@app.command("hosts")
def enum_hosts(
    target: str = typer.Argument(..., help="Host or domain to probe for liveliness"),
    timeout: float = typer.Option(2.0, "--timeout", "-t", help="Timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Check if target host is live and responding."""

    async def _run():
        res = await NetworkEnumerationEngine.check_host_live(target, timeout=timeout)
        if as_json:
            console.print(json.dumps(res, indent=2))
            return

        status_str = "[bold green]LIVE[/bold green]" if res["is_live"] else "[bold red]UNRESPONSIVE[/bold red]"
        console.print(f"Host: {target} -> {status_str} [dim]({res['rtt_ms']} ms)[/dim]")
        if res.get("first_responsive_port"):
            console.print(f"Responsive Port: {res['first_responsive_port']}")

    asyncio.run(_run())


@app.command("ports")
def enum_ports(
    host: str = typer.Argument(..., help="Target host to scan ports for"),
    ports: Optional[str] = typer.Option(None, "--ports", "-p", help="Comma-separated ports or range (e.g. 80,443,8000-8080)"),
    concurrency: int = typer.Option(20, "--concurrency", "-c", help="Concurrent port probes"),
    timeout: float = typer.Option(1.5, "--timeout", "-t", help="Probe timeout (max 3.0s)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Scan open TCP ports on a target host."""

    async def _run():
        target_ports = None
        if ports:
            target_ports = []
            for item in ports.split(","):
                item = item.strip()
                if "-" in item:
                    start, end = map(int, item.split("-", 1))
                    target_ports.extend(range(start, min(end + 1, start + 1000)))
                elif item.isdigit():
                    target_ports.append(int(item))

        res = await NetworkEnumerationEngine.scan_host_ports(
            host, ports=target_ports, concurrency=concurrency, timeout=timeout
        )
        if as_json:
            console.print(json.dumps(res, indent=2))
            return

        table = Table(title=f"Port Scan: {host} (Scanned {res['scanned_ports_count']} ports)")
        table.add_column("Port", style="cyan")
        table.add_column("State", style="green")
        table.add_column("Service", style="magenta")
        table.add_column("Latency (ms)", style="white")

        for s in res.get("services", []):
            table.add_row(str(s["port"]), s["state"], s["service"], str(s.get("rtt_ms", "")))
        console.print(table)

    asyncio.run(_run())


@app.command("services")
def enum_services(
    host: str = typer.Argument(..., help="Target host"),
    ports: Optional[str] = typer.Option(None, "--ports", "-p", help="Comma-separated ports"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Enumerate services running on open ports."""

    async def _run():
        target_ports = [int(p.strip()) for p in ports.split(",") if p.strip().isdigit()] if ports else None
        res = await NetworkEnumerationEngine.scan_host_ports(host, ports=target_ports)
        services = res.get("services", [])
        if as_json:
            console.print(json.dumps({"host": host, "services": services}, indent=2))
            return

        table = Table(title=f"Detected Services for {host}")
        table.add_column("Port", style="cyan")
        table.add_column("Service", style="green")
        table.add_column("Banner Preview", style="white")

        for s in services:
            banner = (s.get("banner") or "").replace("\n", " ")[:60]
            table.add_row(str(s["port"]), s["service"], banner or "[dim]None[/dim]")
        console.print(table)

    asyncio.run(_run())


@app.command("banners")
def enum_banners(
    host: str = typer.Argument(..., help="Target host"),
    port: int = typer.Option(80, "--port", "-p", help="Port to probe"),
    timeout: float = typer.Option(2.0, "--timeout", "-t", help="Timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Grab banner from an individual TCP port."""

    async def _run():
        probe = await NetworkEnumerationEngine.probe_port(host, port, timeout=timeout)
        if not probe:
            console.print(f"[bold red]❌ Port {port} on {host} is closed or unreachable[/bold red]")
            raise typer.Exit(code=1)

        if as_json:
            console.print(json.dumps(probe, indent=2))
            return

        console.print(f"[bold cyan]Banner for {host}:{port}[/bold cyan]")
        console.print(f"[bold]Inferred Service:[/bold] {probe['service']}")
        console.print(f"[bold]RTT Latency:[/bold] {probe['rtt_ms']} ms")
        console.print("[bold]Raw Banner:[/bold]")
        console.print(probe.get("banner") or "[dim]No banner returned[/dim]")

    asyncio.run(_run())


@app.command("network")
def enum_network(
    target: str = typer.Argument(..., help="Target host or IP"),
    ports: Optional[str] = typer.Option(None, "--ports", "-p", help="Custom port list"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Full network enumeration: host liveliness, port scans, and service inference."""

    async def _run():
        live = await NetworkEnumerationEngine.check_host_live(target)
        target_ports = [int(p.strip()) for p in ports.split(",") if p.strip().isdigit()] if ports else None
        scan = await NetworkEnumerationEngine.scan_host_ports(target, ports=target_ports)

        dossier = {
            "target": target,
            "liveliness": live,
            "scan": scan,
        }

        if as_json:
            console.print(json.dumps(dossier, indent=2))
            return

        console.print(f"[bold cyan]Network Enumeration Dossier for {target}:[/bold cyan]")
        console.print(f"Liveliness: {'LIVE' if live['is_live'] else 'DOWN'} [dim]({live['rtt_ms']} ms)[/dim]")
        console.print(f"Open Ports Count: {scan['open_ports_count']} / {scan['scanned_ports_count']}")
        for s in scan.get("services", []):
            console.print(f"  [green]• Port {s['port']}/tcp: {s['service']}[/green]")

    asyncio.run(_run())
