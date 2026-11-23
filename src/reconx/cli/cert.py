"""
ReconX Stage 17 — Certificate Intelligence & TLS Discovery CLI.
Commands for Certificate Transparency log discovery, active TLS certificate inspection,
SAN relationship classification, issuer catalog auditing, expiry monitoring, and drift detection.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.certificates.models import (
    CertificateQueryConfig,
    FindingSeverity,
    SANRelationship,
)
from reconx.core.certificates.service import certificate_service

app = typer.Typer(
    name="cert",
    help="Certificate Transparency, TLS certificate discovery & certificate intelligence",
    no_args_is_help=True,
)

console = Console()


@app.command("overview")
def overview_cmd(
    target: str = typer.Argument(..., help="Domain or host to assess (e.g. example.com)"),
    port: int = typer.Option(443, "--port", "-p", help="Target TLS port"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Run comprehensive certificate intelligence and TLS handshake assessment."""
    config = CertificateQueryConfig(tls_ports=[port], timeout=timeout)
    dossier = asyncio.run(certificate_service.assess_target(target, config=config))

    if as_json:
        console.print_json(dossier.model_dump_json(indent=2))
        return

    console.print(Panel(
        f"[bold cyan]Certificate & TLS Intelligence Dossier: {dossier.target}[/bold cyan]\n"
        f"CT Logs: [bold magenta]{len(dossier.ct_log_entries)}[/] | "
        f"Discovered SANs: [bold yellow]{len(dossier.discovered_sans)}[/] | "
        f"Observations: [bold {'red' if dossier.observations else 'green'}]{len(dossier.observations)}[/] | "
        f"Assessment Time: [dim]{dossier.duration_ms} ms[/dim]"
    ))

    # Active Peer Certificate
    cert = dossier.active_certificate
    if cert:
        ct = Table(title="Active TLS Endpoint Certificate", show_header=True)
        ct.add_column("Property", style="cyan")
        ct.add_column("Value", style="bold white")

        ct.add_row("SHA-256 Fingerprint", cert.fingerprint_sha256)
        ct.add_row("Subject CN", cert.subject_cn or "[dim]None[/dim]")
        ct.add_row("Issuer", f"{cert.issuer_org or cert.issuer_cn} ({cert.issuer_id or 'Unknown CA'})")
        ct.add_row("Serial Number", cert.serial_number)
        valid_status = "[red]EXPIRED[/red]" if cert.is_expired else f"[green]VALID ({cert.days_until_expiry} days remaining)[/green]"
        ct.add_row("Validity Status", valid_status)
        ct.add_row("Not Before", cert.not_before.strftime("%Y-%m-%d %H:%M:%S UTC"))
        ct.add_row("Not After", cert.not_after.strftime("%Y-%m-%d %H:%M:%S UTC"))
        ct.add_row("Public Key", f"{cert.public_key_algorithm} {cert.public_key_bits}-bit")
        ct.add_row("Signature Algorithm", cert.signature_algorithm)
        ct.add_row("SAN Count", str(len(cert.san_entries)))
        console.print(ct)
    elif dossier.tls_telemetry and dossier.tls_telemetry.error_message:
        console.print(f"[yellow]TLS Handshake Notice: {dossier.tls_telemetry.error_message}[/yellow]")

    # Discovered SANs Sample
    if dossier.discovered_sans:
        st = Table(title=f"Discovered Subject Alternative Names (Top 10 of {len(dossier.discovered_sans)})", show_header=True)
        st.add_column("Type", style="dim")
        st.add_column("SAN Value", style="cyan")
        st.add_column("Relationship to Target", style="bold")
        st.add_column("Wildcard?", style="magenta")

        for s in dossier.discovered_sans[:10]:
            rel_style = "green" if s.relationship == SANRelationship.EXACT_MATCH else (
                "cyan" if s.relationship == SANRelationship.SUBDOMAIN else "yellow"
            )
            st.add_row(
                s.san_type.value,
                s.value,
                f"[{rel_style}]{s.relationship.value}[/{rel_style}]",
                "[bold]Yes[/bold]" if s.is_wildcard else "No",
            )
        console.print(st)

    # Observations
    if dossier.observations:
        ot = Table(title=f"Security Observations & Findings ({len(dossier.observations)})", show_header=True)
        ot.add_column("ID", style="cyan")
        ot.add_column("Severity", style="bold")
        ot.add_column("Title", style="white")
        ot.add_column("Technical Evidence", style="dim")

        for o in dossier.observations:
            sev_color = "red" if o.severity == FindingSeverity.CONFIRMED_DEFECT else (
                "yellow" if o.severity == FindingSeverity.POTENTIAL_WEAKNESS else "cyan"
            )
            ot.add_row(o.observation_id, f"[{sev_color}]{o.severity.value}[/{sev_color}]", o.title, o.technical_evidence)
        console.print(ot)


@app.command("ct")
def ct_cmd(
    domain: str = typer.Argument(..., help="Domain to search in public CT logs"),
    max_records: int = typer.Option(50, "--max", "-m", help="Max CT entries to retrieve"),
    expired: bool = typer.Option(True, "--expired/--no-expired", help="Include expired certificates"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Harvest Certificate Transparency (CT) logs and issuance history from crt.sh."""
    entries = asyncio.run(
        certificate_service.ct.search_domain(
            domain,
            include_expired=expired,
            max_records=max_records,
        )
    )

    if as_json:
        import json
        console.print_json(json.dumps([e.model_dump() for e in entries], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Certificate Transparency (CT) Logs: {domain} ({len(entries)} records)[/bold cyan]"))
    if not entries:
        console.print("[yellow]No CT records returned for this domain.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Cert ID", style="cyan")
    t.add_column("Logged Date", style="dim")
    t.add_column("Common Name", style="bold white")
    t.add_column("Issuer", style="yellow")
    t.add_column("Not After", style="magenta")

    for e in entries:
        t.add_row(
            str(e.cert_id or e.log_id or "-"),
            e.logged_at.strftime("%Y-%m-%d") if e.logged_at else "-",
            e.common_name or "[dim]None[/dim]",
            e.issuer_name or "[dim]Unknown[/dim]",
            e.not_after.strftime("%Y-%m-%d") if e.not_after else "-",
        )

    console.print(t)


@app.command("inspect")
def inspect_cmd(
    source: str = typer.Argument(..., help="Path to PEM certificate file or PEM string"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Parse and normalize local X.509 PEM certificate and compute fingerprints."""
    pem_text = source
    if Path(source).is_file():
        pem_text = Path(source).read_text(encoding="utf-8")

    try:
        cert = certificate_service.parse_pem(pem_text)
    except Exception as exc:
        console.print(f"[red]Failed to parse certificate: {exc}[/red]")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(cert.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]X.509 Certificate Inspection: {cert.subject_cn}[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("Field", style="cyan")
    t.add_column("Value", style="bold white")

    t.add_row("SHA-256 Fingerprint", cert.fingerprint_sha256)
    t.add_row("SHA-1 Fingerprint (Legacy)", cert.fingerprint_sha1 or "-")
    t.add_row("Subject CN", cert.subject_cn or "-")
    t.add_row("Subject DN", cert.subject_dn)
    t.add_row("Issuer CN", cert.issuer_cn or "-")
    t.add_row("Issuer DN", cert.issuer_dn)
    t.add_row("Attributed CA", cert.issuer_id or "Unknown CA")
    t.add_row("Serial Number", cert.serial_number)
    t.add_row("Not Before", cert.not_before.strftime("%Y-%m-%d %H:%M:%S UTC"))
    t.add_row("Not After", cert.not_after.strftime("%Y-%m-%d %H:%M:%S UTC"))
    t.add_row("Days Until Expiry", str(cert.days_until_expiry))
    t.add_row("Is Expired", "[red]Yes[/red]" if cert.is_expired else "[green]No[/green]")
    t.add_row("Public Key", f"{cert.public_key_algorithm} {cert.public_key_bits}-bit")
    t.add_row("Signature Algorithm", cert.signature_algorithm)
    t.add_row("Self-Signed", "[yellow]Yes[/yellow]" if cert.is_self_signed else "No")
    t.add_row("Is CA", "Yes" if cert.is_ca else "No")
    t.add_row("SAN Count", str(len(cert.san_entries)))

    console.print(t)


@app.command("san")
def san_cmd(
    domain: str = typer.Argument(..., help="Domain to analyze SAN entries for"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Extract and classify Subject Alternative Names (SANs) from active TLS cert and CT logs."""
    dossier = asyncio.run(certificate_service.assess_target(domain, config=CertificateQueryConfig(timeout=timeout)))

    if as_json:
        import json
        console.print_json(json.dumps([s.model_dump() for s in dossier.discovered_sans], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Subject Alternative Names (SANs) for {domain} ({len(dossier.discovered_sans)} entries)[/bold cyan]"))
    if not dossier.discovered_sans:
        console.print("[yellow]No SANs discovered for this domain.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Type", style="dim")
    t.add_column("SAN Value", style="cyan")
    t.add_column("Normalized Domain", style="bold white")
    t.add_column("Relationship", style="bold")
    t.add_column("Authorized Scope Status", style="magenta")

    for s in dossier.discovered_sans:
        rel_color = "green" if s.relationship == SANRelationship.EXACT_MATCH else (
            "cyan" if s.relationship == SANRelationship.SUBDOMAIN else "yellow"
        )
        t.add_row(
            s.san_type.value,
            s.value,
            s.normalized_value,
            f"[{rel_color}]{s.relationship.value}[/{rel_color}]",
            "[dim]Graph Enrichment (Not Scanned)[/dim]",
        )

    console.print(t)


@app.command("issuers")
def issuers_cmd(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List recognized public Certificate Authority (CA) signatures."""
    cas = certificate_service.list_cas()

    if as_json:
        import json
        console.print_json(json.dumps([c.model_dump() for c in cas], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Recognized Certificate Authority (CA) Registry ({len(cas)})[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("CA ID", style="cyan")
    t.add_column("Organization", style="bold green")
    t.add_column("Common Name Pattern", style="yellow")
    t.add_column("Website", style="blue")

    for c in cas:
        t.add_row(c.ca_id, c.organization, c.common_name, c.website)

    console.print(t)


@app.command("tls")
def tls_cmd(
    host: str = typer.Argument(..., help="Host or domain to probe (e.g. example.com)"),
    port: int = typer.Option(443, "--port", "-p", help="TLS port"),
    sni: Optional[str] = typer.Option(None, "--sni", help="SNI server hostname"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Handshake timeout"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Perform non-intrusive TLS handshake to inspect peer certificate and cipher telemetry."""
    telemetry = asyncio.run(
        certificate_service.tls_collector.probe_endpoint(
            host=host,
            port=port,
            sni_hostname=sni or host,
            timeout=timeout,
        )
    )

    if as_json:
        console.print_json(telemetry.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]TLS Handshake Telemetry: {host}:{port}[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("Parameter", style="cyan")
    t.add_column("Observed Telemetry", style="bold white")

    t.add_row("Connected", "[green]Yes[/green]" if telemetry.is_connected else "[red]No[/red]")
    t.add_row("Target IP", telemetry.target_ip)
    t.add_row("SNI Hostname", telemetry.sni_hostname or "-")
    t.add_row("TLS Version", telemetry.negotiated_tls_version or "-")
    t.add_row("Cipher Suite", telemetry.negotiated_cipher or "-")
    t.add_row("ALPN Protocol", telemetry.alpn_protocol or "-")
    t.add_row("Certificate Verification", "[green]VERIFIED[/green]" if telemetry.verification_success else "[red]FAILED[/red]")
    if telemetry.verification_error:
        t.add_row("Verification Error", f"[red]{telemetry.verification_error}[/red]")
    t.add_row("Latency", f"{telemetry.response_time_ms} ms")

    if telemetry.peer_certificate:
        t.add_row("Peer Cert Subject", telemetry.peer_certificate.subject_cn or "-")
        t.add_row("Peer Cert Issuer", telemetry.peer_certificate.issuer_cn or "-")
        t.add_row("Peer Cert SHA-256", telemetry.peer_certificate.fingerprint_sha256)

    console.print(t)


@app.command("history")
def history_cmd(
    target: str = typer.Argument(..., help="Target domain to inspect historical snapshots"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect stored historical certificate snapshots and detected drift."""
    history = certificate_service.history.get_history(target)

    if as_json:
        import json
        console.print_json(json.dumps([h.model_dump() for h in history], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Historical Certificate Snapshots: {target}[/bold cyan]"))
    if not history:
        console.print("[yellow]No historical snapshots recorded for this target in current session.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Snapshot #", style="dim")
    t.add_column("Timestamp", style="cyan")
    t.add_column("Active Cert Subject", style="bold white")
    t.add_column("SHA-256 Fingerprint", style="magenta")
    t.add_column("Days Left", style="green")

    for idx, snap in enumerate(history, 1):
        cert = snap.active_certificate
        sub = cert.subject_cn if cert else "None"
        fp = cert.fingerprint_sha256[:16] + "..." if cert else "-"
        days = str(cert.days_until_expiry) if cert else "-"
        t.add_row(str(idx), snap.assessed_at.strftime("%Y-%m-%d %H:%M:%S"), sub, fp, days)

    console.print(t)
