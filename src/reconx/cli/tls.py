"""
ReconX Stage 21 — TLS Intelligence CLI Commands.
Provides command-line interfaces for TLS configuration discovery, cipher inspection,
certificate chain analysis, STARTTLS verification, cryptographic profiling,
and historical drift comparisons.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.service import tls_service

app = typer.Typer(
    name="tls",
    help="Advanced TLS intelligence, configuration analysis & cryptographic profiling",
    no_args_is_help=True,
)
console = Console()


@app.command("scan")
def scan_cmd(
    target: str = typer.Argument(..., help="Target hostname, domain, or IP address"),
    ports: str = typer.Option("443,8443", "-p", "--ports", help="Comma-separated port numbers"),
    sni: Optional[str] = typer.Option(None, "-s", "--sni", help="SNI hostname override"),
    tool: str = typer.Option("auto", "-t", "--tool", help="Collector tool: auto, native, openssl, nmap"),
    timeout: float = typer.Option(5.0, "--timeout", help="Handshake timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC 1918 / loopback targets"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Scan target endpoints for TLS configuration, protocol negotiation, and certificates."""
    port_list = [int(p.strip()) for p in ports.split(",") if p.strip().isdigit()]

    if not json_out:
        console.print(f"[bold cyan]Scanning TLS Intelligence on:[/bold cyan] {target} (ports: {port_list}) [dim]tool: {tool}[/dim]")

    try:
        dossier = asyncio.run(
            tls_service.inspect_target(
                target=target,
                ports=port_list,
                sni_hostname=sni,
                tool=tool,
                allow_private=allow_private,
            )
        )
    except Exception as e:
        console.print(f"[bold red]TLS Scan error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        console.print(dossier.model_dump_json(indent=2))
        return

    table = Table(title=f"TLS Intelligence Dossier: {target}", header_style="bold magenta")
    table.add_column("Endpoint", style="cyan")
    table.add_column("Protocol", style="green")
    table.add_column("Cipher Suite", style="blue")
    table.add_column("AEAD / PFS", style="yellow")
    table.add_column("ALPN", style="white")
    table.add_column("Cert Valid", style="magenta")
    table.add_column("Profile", style="bright_cyan")

    for obs in dossier.observations:
        ep = f"{obs.target_host}:{obs.port}"
        proto = obs.negotiated_protocol or "[red]Failed[/red]"
        ciph = obs.negotiated_cipher or "None"
        aead_pfs = ""
        if obs.cipher_suite_details:
            aead = "AEAD" if obs.cipher_suite_details.is_aead else "CBC/None"
            pfs = "PFS" if obs.cipher_suite_details.has_forward_secrecy else "No-FS"
            aead_pfs = f"{aead} / {pfs}"
        alpn = obs.alpn_result.negotiated if obs.alpn_result and obs.alpn_result.negotiated else "-"
        cert_v = "[green]VALID[/green]" if obs.chain_valid else "[red]INVALID[/red]"
        is_mod = "[green]Modern[/green]" if (obs.cryptographic_profile and obs.cryptographic_profile.is_modern) else "[yellow]Legacy/Standard[/yellow]"

        table.add_row(ep, proto, ciph, aead_pfs, alpn, cert_v, is_mod)

    console.print(table)
    console.print(
        f"[dim]Total endpoints: {dossier.endpoints_count} | Modern: {dossier.modern_tls_count} | "
        f"Legacy: {dossier.legacy_protocol_count} | Weak ciphers: {dossier.weak_cipher_count}[/dim]"
    )


@app.command("ciphers")
def ciphers_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    port: int = typer.Option(443, "-p", "--port", help="Destination port"),
    sni: Optional[str] = typer.Option(None, "-s", "--sni", help="SNI hostname override"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC 1918 / loopback targets"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Inspect negotiated and supported cipher suites for a target endpoint."""
    try:
        obs = asyncio.run(
            tls_service.inspect_endpoint(
                host=target,
                port=port,
                sni_hostname=sni,
                allow_private=allow_private,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Cipher inspection error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        console.print(obs.model_dump_json(indent=2))
        return

    table = Table(title=f"Cipher Suite Details: {target}:{port}", header_style="bold blue")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    c = obs.cipher_suite_details
    table.add_row("Negotiated Protocol", str(obs.negotiated_protocol))
    table.add_row("OpenSSL Name", c.openssl_name if c else str(obs.negotiated_cipher))
    table.add_row("IANA Name", c.iana_name if c else "-")
    table.add_row("Key Exchange", str(c.key_exchange) if c else "-")
    table.add_row("Authentication", str(c.authentication) if c else "-")
    table.add_row("Bulk Cipher", str(c.bulk_cipher) if c else "-")
    table.add_row("Key Bits", str(c.key_bits) if c else "-")
    table.add_row("AEAD Status", "[green]True[/green]" if (c and c.is_aead) else "[red]False[/red]")
    table.add_row("Forward Secrecy", "[green]True (PFS)[/green]" if (c and c.has_forward_secrecy) else "[yellow]False[/yellow]")
    table.add_row("Insecure Indicator", "[red]True (Weak)[/red]" if (c and c.is_insecure) else "[green]False (Safe)[/green]")

    console.print(table)


@app.command("cert")
def cert_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    port: int = typer.Option(443, "-p", "--port", help="Destination port"),
    sni: Optional[str] = typer.Option(None, "-s", "--sni", help="SNI hostname override"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Allow RFC 1918 / loopback targets"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Inspect leaf certificate and certificate chain delivered by endpoint."""
    try:
        obs = asyncio.run(
            tls_service.inspect_endpoint(
                host=target,
                port=port,
                sni_hostname=sni,
                allow_private=allow_private,
            )
        )
    except Exception as e:
        console.print(f"[bold red]Certificate inspection error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        console.print(obs.model_dump_json(indent=2))
        return

    if not obs.leaf_certificate:
        console.print(f"[yellow]No certificate returned by {target}:{port}[/yellow]")
        return

    cert = obs.leaf_certificate
    table = Table(title=f"Peer Certificate: {target}:{port}", header_style="bold green")
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Subject CN", str(cert.subject_cn))
    table.add_row("Issuer Org", str(cert.issuer_org or cert.issuer_cn))
    table.add_row("SHA-256 Fingerprint", cert.fingerprint_sha256[:32] + "...")
    table.add_row("Valid From", cert.not_before.isoformat())
    table.add_row("Valid Until", cert.not_after.isoformat())
    table.add_row("Days Until Expiry", str(cert.days_until_expiry))
    table.add_row("Expired", "[red]True[/red]" if cert.is_expired else "[green]False[/green]")
    table.add_row("Public Key", f"{cert.public_key_algorithm} {cert.public_key_bits}-bit")
    table.add_row("Signature Algorithm", cert.signature_algorithm)
    table.add_row("Self-Signed", str(cert.is_self_signed))
    table.add_row("Chain Depth", str(len(obs.certificate_chain)))
    table.add_row("SAN Count", str(len(cert.san_entries)))

    console.print(table)


@app.command("starttls")
def starttls_cmd(
    target: str = typer.Argument(..., help="Target host or IP address"),
    protocol: str = typer.Option("smtp", "-P", "--protocol", help="Protocol: smtp, imap, pop3, ftp"),
    port: int = typer.Option(25, "-p", "--port", help="Port number"),
    sni: Optional[str] = typer.Option(None, "-s", "--sni", help="SNI hostname override"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Execute protocol-specific STARTTLS upgrade handshake."""
    console.print(f"[bold cyan]Testing STARTTLS upgrade on:[/bold cyan] {target}:{port} ([dim]proto: {protocol}[/dim])")
    try:
        obs = asyncio.run(
            tls_service.probe_starttls(
                host=target,
                port=port,
                protocol=protocol,
                sni_hostname=sni,
            )
        )
    except Exception as e:
        console.print(f"[bold red]STARTTLS error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        console.print(obs.model_dump_json(indent=2))
        return

    table = Table(title=f"STARTTLS Result: {target}:{port} ({protocol.upper()})", header_style="bold magenta")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    st = obs.starttls
    table.add_row("Service Banner", str(st.banner) if st and st.banner else "-")
    table.add_row("STARTTLS Advertised", "[green]True[/green]" if (st and st.starttls_advertised) else "[red]False[/red]")
    table.add_row("STARTTLS Accepted", "[green]True[/green]" if (st and st.starttls_accepted) else "[red]False[/red]")
    table.add_row("TLS Negotiated", "[green]True[/green]" if (st and st.tls_negotiated) else "[red]False[/red]")
    table.add_row("Negotiated Protocol", str(obs.negotiated_protocol))
    table.add_row("Negotiated Cipher", str(obs.negotiated_cipher))

    if obs.error_message:
        table.add_row("Error Details", f"[red]{obs.error_message}[/red]")

    console.print(table)


@app.command("catalogue")
def catalogue_cmd(
    insecure_only: bool = typer.Option(False, "--insecure-only", help="Show only weak/insecure cipher suites"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON"),
):
    """List registered cipher suites in the cryptographic database."""
    ciphers = cipher_registry.list_all()
    if insecure_only:
        ciphers = [c for c in ciphers if c.is_insecure]

    if json_out:
        console.print(json.dumps([c.model_dump() for c in ciphers], indent=2))
        return

    table = Table(title="ReconX Cryptographic Cipher Catalogue", header_style="bold cyan")
    table.add_column("Suite ID", style="dim")
    table.add_column("OpenSSL Name", style="blue")
    table.add_column("Key Exch", style="yellow")
    table.add_column("Bulk Cipher", style="white")
    table.add_column("AEAD", style="green")
    table.add_column("PFS", style="green")
    table.add_column("Insecure", style="red")

    for c in ciphers:
        table.add_row(
            c.suite_id,
            c.openssl_name,
            c.key_exchange,
            c.bulk_cipher,
            "Yes" if c.is_aead else "No",
            "Yes" if c.has_forward_secrecy else "No",
            "[red]WEAK[/red]" if c.is_insecure else "[green]Safe[/green]",
        )

    console.print(table)


@app.command("tools")
def tools_cmd():
    """List available TLS discovery adapters and execution readiness."""
    tools = tls_service.list_tools()
    table = Table(title="ReconX TLS Discovery Tools & Adapters", header_style="bold green")
    table.add_column("Tool ID", style="cyan")
    table.add_column("Name", style="white")
    table.add_column("Type", style="yellow")
    table.add_column("Installed", style="green")
    table.add_column("Status", style="magenta")

    for t in tools:
        inst = "[green]Yes[/green]" if t["installed"] else "[red]No[/red]"
        table.add_row(t["tool_id"], t["name"], t["type"], inst, t["status"])

    console.print(table)


@app.command("history")
def history_cmd(
    target: str = typer.Argument(..., help="Target host or domain"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON"),
):
    """Display historical TLS configuration dossiers for a target."""
    hist = tls_service.get_history(target)
    if json_out:
        console.print(json.dumps([d.model_dump() for d in hist], indent=2, default=str))
        return

    if not hist:
        console.print(f"[yellow]No historical TLS dossiers recorded for target: {target}[/yellow]")
        return

    table = Table(title=f"Historical TLS Scans: {target}", header_style="bold cyan")
    table.add_column("Observed At", style="cyan")
    table.add_column("Endpoints", style="white")
    table.add_column("Modern TLS", style="green")
    table.add_column("Legacy", style="yellow")
    table.add_column("Weak Ciphers", style="red")

    for d in hist:
        table.add_row(
            d.observed_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
            str(d.endpoints_count),
            str(d.modern_tls_count),
            str(d.legacy_protocol_count),
            str(d.weak_cipher_count),
        )

    console.print(table)
