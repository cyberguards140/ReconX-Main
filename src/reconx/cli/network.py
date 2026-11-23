"""
ReconX Stage 14 — Network Intelligence CLI Subsystem.
Commands for inspecting IP addresses, resolving ASNs, evaluating CIDR prefix blocks,
querying RDAP registration metadata, and detecting infrastructure drift.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.network.models import NetworkQueryConfig
from reconx.core.network.service import network_service

app = typer.Typer(
    name="network",
    help="IP address, ASN, CIDR prefix & network ownership intelligence",
    no_args_is_help=True,
)
console = Console()


@app.command("inspect")
def inspect_ip_cmd(
    ip: str = typer.Argument(..., help="IPv4 or IPv6 address to inspect (e.g. 1.1.1.1 or 2606:4700::1111)"),
    no_rdap: bool = typer.Option(False, "--no-rdap", help="Skip RDAP registration lookup"),
    no_geo: bool = typer.Option(False, "--no-geo", help="Skip IP geolocation enrichment"),
    project_id: Optional[str] = typer.Option(None, "--project-id", help="Active project ID for Stage 7 pipeline persistence"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect an IP address: determine classification, origin ASN, CIDR prefix, provider, and RDAP registration."""
    cfg = NetworkQueryConfig(
        enable_rdap=not no_rdap,
        enable_geo=not no_geo,
        project_id=project_id,
    )

    dossier = asyncio.run(network_service.inspect_ip(ip, config=cfg))

    if as_json:
        console.print_json(dossier.model_dump_json(indent=2))
        return

    ip_info = dossier.ip_info
    console.print(Panel(f"[bold cyan]Network Intelligence Dossier:[/bold cyan] [bold yellow]{ip_info.canonical_ip}[/bold yellow]"))

    t = Table(title="IP & Routing Telemetry", show_header=True)
    t.add_column("Property", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("Address Family", f"IPv{ip_info.version.value}")
    t.add_row("Classification", ip_info.classification.value)
    t.add_row("Public / Routable", str(ip_info.is_public))
    if ip_info.compressed:
        t.add_row("IPv6 Compressed", ip_info.compressed)
    if ip_info.ptr_record:
        t.add_row("Reverse Pointer (PTR)", ip_info.ptr_record)

    if dossier.asn_info:
        asn = dossier.asn_info
        t.add_row("Autonomous System", f"AS{asn.asn} ({asn.as_name})")
        t.add_row("ASN Organization", asn.org_name)
        t.add_row("Regional Registry", asn.registry)

    if dossier.cidr_info:
        cidr = dossier.cidr_info
        t.add_row("Announced CIDR", cidr.cidr)
        t.add_row("Prefix Length", f"/{cidr.prefix_length}")
        t.add_row("Total Addresses", f"{cidr.total_addresses:,}")

    if dossier.provider_info:
        p = dossier.provider_info
        t.add_row("Provider Type", p.provider_type.value)
        t.add_row("Provider Name", p.provider_name)
        if p.cloud_platform:
            t.add_row("Cloud / CDN Platform", f"[bold yellow]{p.cloud_platform}[/bold yellow]")

    if dossier.geo_info:
        g = dossier.geo_info
        loc_str = f"{g.city or 'Unknown'}, {g.country_name or g.country_code or 'Unknown'}"
        t.add_row("Approx. Location", loc_str)

    t.add_row("Confidence Score", f"{dossier.confidence_score:.2f} / 1.00")
    t.add_row("Confidence Reasons", "; ".join(dossier.confidence_reasons))
    t.add_row("Query Duration", f"{dossier.duration_ms:.2f} ms")
    console.print(t)

    # RDAP details
    if dossier.rdap_info:
        rdap = dossier.rdap_info
        rt = Table(title="RIR Registration Details (RDAP)", show_header=True)
        rt.add_column("Attribute", style="cyan")
        rt.add_column("Detail", style="yellow")
        rt.add_row("Network Handle", rdap.handle)
        rt.add_row("Network Name", rdap.name)
        rt.add_row("Address Range", f"{rdap.start_address} - {rdap.end_address}")
        rt.add_row("Registrant Org", rdap.org_name or "Redacted / Not listed")
        if rdap.abuse_contacts:
            rt.add_row("Abuse Email", ", ".join(rdap.abuse_contacts))
        console.print(rt)


@app.command("asn")
def inspect_asn_cmd(
    asn_num: int = typer.Argument(..., help="Autonomous System Number (e.g. 13335 or 15169)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect Autonomous System Number (ASN) details, organization, and registration."""
    info = asyncio.run(network_service.inspect_asn(asn_num))
    if not info:
        console.print(f"[bold red]Error:[/bold red] Could not resolve ASN {asn_num}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(info.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Autonomous System Dossier:[/bold cyan] [bold yellow]AS{info.asn}[/bold yellow]"))
    t = Table(title="ASN Telemetry", show_header=True)
    t.add_column("Attribute", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("ASN", f"AS{info.asn}")
    t.add_row("AS Name", info.as_name)
    t.add_row("Organization", info.org_name)
    t.add_row("Country", info.country or "Unknown")
    t.add_row("Registry", info.registry)
    t.add_row("Attribution Source", info.source)
    if info.announced_prefixes:
        t.add_row("Sample Prefix", info.announced_prefixes[0])
    console.print(t)


@app.command("cidr")
def inspect_cidr_cmd(
    cidr_str: str = typer.Argument(..., help="CIDR block prefix (e.g. 192.0.2.0/24 or 2001:db8::/32)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Normalize and inspect a CIDR prefix block without expanding large ranges into memory."""
    info = network_service.inspect_cidr(cidr_str)
    if not info:
        console.print(f"[bold red]Error:[/bold red] Invalid CIDR prefix string '{cidr_str}'")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(info.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]CIDR Block Intelligence:[/bold cyan] [bold yellow]{info.cidr}[/bold yellow]"))
    t = Table(title="CIDR Range Specifications", show_header=True)
    t.add_column("Metric", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("Canonical Prefix", info.cidr)
    t.add_row("Address Family", f"IPv{info.version.value}")
    t.add_row("Network Address", info.network_address)
    if info.broadcast_address:
        t.add_row("Broadcast Address", info.broadcast_address)
    t.add_row("Subnet Mask", info.netmask)
    t.add_row("Prefix Length", f"/{info.prefix_length}")
    t.add_row("Total Addresses", f"{info.total_addresses:,}")
    t.add_row("Usable Addresses", f"{info.usable_addresses:,}")
    t.add_row("RFC Private Space", str(info.is_private))
    console.print(t)


@app.command("rdap")
def inspect_rdap_cmd(
    ip: str = typer.Argument(..., help="IP address to query via RDAP"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Query authoritative RIR RDAP registration data for an IP address."""
    info = asyncio.run(network_service.lookup_rdap(ip))
    if not info:
        console.print(f"[bold red]Error:[/bold red] RDAP lookup failed or IP is invalid/private: {ip}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(info.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]RDAP Registration Intelligence:[/bold cyan] [bold yellow]{ip}[/bold yellow]"))
    t = Table(title="RIR Allocation Data", show_header=True)
    t.add_column("Attribute", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("Network Handle", info.handle)
    t.add_row("Network Name", info.name)
    t.add_row("Start Address", info.start_address)
    t.add_row("End Address", info.end_address)
    t.add_row("CIDR Blocks", ", ".join(info.cidr_ranges) or "None")
    t.add_row("Registrant Org", info.org_name or "Not listed")
    t.add_row("Country", info.country or "Unknown")
    t.add_row("RIR Source", info.registry_source)
    if info.abuse_contacts:
        t.add_row("Abuse Contacts", ", ".join(info.abuse_contacts))
    console.print(t)


@app.command("bulk")
def bulk_inspect_cmd(
    ips: Optional[str] = typer.Option(None, "--ips", "-i", help="Comma-separated IP addresses"),
    file_path: Optional[str] = typer.Option(None, "--file", "-f", help="File with one IP per line"),
    concurrency: int = typer.Option(20, "--concurrency", "-c", help="Concurrent resolution workers (1-50)"),
    project_id: Optional[str] = typer.Option(None, "--project-id", help="Active project ID"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Execute bounded concurrent network inspection across an IP address list or file."""
    ip_list: list[str] = []
    if ips:
        ip_list.extend([x.strip() for x in ips.split(",") if x.strip()])
    if file_path:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    c = line.strip()
                    if c and not c.startswith("#"):
                        ip_list.append(c)
        except Exception as e:
            console.print(f"[bold red]Error reading file {file_path}:[/bold red] {e}")
            raise typer.Exit(code=1)

    if not ip_list:
        console.print("[bold red]Error:[/bold red] No IP addresses provided.")
        raise typer.Exit(code=1)

    console.print(f"[bold cyan]Inspecting {len(ip_list)} IP addresses with concurrency {concurrency}...[/bold cyan]")
    cfg = NetworkQueryConfig(project_id=project_id)
    dossiers = asyncio.run(network_service.bulk_inspect_ips(ip_list, config=cfg, concurrency=concurrency))

    if as_json:
        console.print_json(json.dumps([d.model_dump(mode="json") for d in dossiers], indent=2))
        return

    t = Table(title=f"Bulk Network Inspection Results ({len(dossiers)} IPs)", show_header=True)
    t.add_column("IP Address", style="cyan")
    t.add_column("Family", style="white")
    t.add_column("Scope", style="yellow")
    t.add_column("ASN", style="green")
    t.add_column("Provider / Cloud", style="magenta")
    t.add_column("Confidence", style="white")

    for d in dossiers:
        asn_str = f"AS{d.asn_info.asn}" if d.asn_info else "-"
        prov_str = d.provider_info.cloud_platform or d.provider_info.provider_name if d.provider_info else "-"
        t.add_row(
            d.ip_info.canonical_ip,
            f"v{d.ip_info.version.value}",
            d.ip_info.classification.value,
            asn_str,
            prov_str,
            f"{d.confidence_score:.2f}",
        )
    console.print(t)


@app.command("changes")
def network_changes_cmd(
    ip: str = typer.Argument(..., help="IP address to inspect for historical network drift"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Detect ASN, CIDR, and organization changes for an IP compared to prior observations."""
    dossier = asyncio.run(network_service.inspect_ip(ip))

    if as_json:
        console.print_json(json.dumps([c.model_dump(mode="json") for c in dossier.changes], indent=2))
        return

    console.print(Panel(f"[bold cyan]Historical Network Changes:[/bold cyan] [bold yellow]{ip}[/bold yellow]"))
    if not dossier.changes:
        console.print("[green]No network changes or drift detected for this IP.[/green]")
        return

    t = Table(title="Detected Infrastructure Drift", show_header=True)
    t.add_column("Change Type", style="cyan")
    t.add_column("Previous Value", style="red")
    t.add_column("Current Value", style="green")
    t.add_column("Detected At", style="white")

    for c in dossier.changes:
        t.add_row(c.change_type, str(c.previous_value), str(c.current_value), str(c.detected_at))
    console.print(t)
