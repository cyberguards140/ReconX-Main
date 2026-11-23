"""ReconX Stage 29 — Virtual Host Discovery CLI Interface.

Provides terminal commands for operational profile inspection, virtual host discovery,
DNS-to-IP correlation, TLS SNI probing, differential comparison, and multi-format exports.
"""

from __future__ import annotations

import asyncio
from typing import List, Optional
import typer
from rich.console import Console
from rich.table import Table

from reconx.core.vhost.dns_correlator import VirtualHostDnsCorrelator
from reconx.core.vhost.models import (
    VirtualHostDiscoveryConfig,
    VirtualHostDiscoveryMode,
)
from reconx.core.vhost.prober import HostHeaderProber, TlsSniProber
from reconx.core.vhost.service import virtual_host_service

app = typer.Typer(help="Virtual Host Discovery & Host Header Intelligence Subsystem (Stage 29)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List operational Virtual Host Discovery profiles."""
    profiles = virtual_host_service.get_profiles()
    table = Table(title="Virtual Host Discovery Profiles (Stage 29)")
    table.add_column("Profile Key", style="cyan", no_wrap=True)
    table.add_column("Name", style="green")
    table.add_column("Mode", style="yellow")
    table.add_column("Concurrency", style="magenta")
    table.add_column("Rate Limit", style="blue")
    table.add_column("Description")

    for key, p in profiles.items():
        table.add_row(
            key,
            p["name"],
            str(p.get("discovery_mode", "hybrid")),
            str(p.get("concurrency", 5)),
            str(p.get("rate_limit", 10)),
            p["description"],
        )
    console.print(table)


@app.command("discover")
def discover_vhosts(
    target: str = typer.Argument(..., help="Target IP address or domain"),
    profile: Optional[str] = typer.Option(None, "--profile", "-p", help="Named operational profile"),
    candidates: Optional[List[str]] = typer.Option(None, "--candidate", "-c", help="Candidate hostname (repeatable)"),
    mode: str = typer.Option("hybrid", "--mode", "-m", help="Discovery mode (dns_correlation, http_host_header, https_sni, hybrid, comprehensive)"),
    ports: str = typer.Option("80,443", "--ports", help="Comma-separated target ports"),
    concurrency: int = typer.Option(5, "--concurrency", "-t", help="Max concurrent workers"),
    rate_limit: int = typer.Option(10, "--rate-limit", help="Max requests per second"),
    timeout: float = typer.Option(10.0, "--timeout", help="Timeout in seconds"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Permit private/loopback IP probing"),
):
    """Execute virtual host discovery against target network endpoint."""
    config = VirtualHostDiscoveryConfig(
        target_ip=target,
        target_host=target,
        concurrency=concurrency,
        rate_limit=rate_limit,
        timeout_seconds=timeout,
        allow_private_ips=allow_private,
    )

    if profile and profile in virtual_host_service.PROFILES:
        prof = virtual_host_service.PROFILES[profile]
        config.discovery_mode = prof.get("discovery_mode", VirtualHostDiscoveryMode.HYBRID)
        config.concurrency = prof.get("concurrency", concurrency)
        config.rate_limit = prof.get("rate_limit", rate_limit)
        config.timeout_seconds = prof.get("timeout_seconds", timeout)
        config.ports = prof.get("ports", [80, 443])
    else:
        try:
            config.discovery_mode = VirtualHostDiscoveryMode(mode.lower())
        except ValueError:
            config.discovery_mode = VirtualHostDiscoveryMode.HYBRID

        try:
            config.ports = [int(p.strip()) for p in ports.split(",") if p.strip()]
        except ValueError:
            config.ports = [80, 443]

    if candidates:
        config.candidates = candidates

    console.print(f"[bold cyan]Starting Stage 29 Virtual Host Discovery on [green]{target}[/] (mode={config.discovery_mode.value})...[/]")

    session, observations, relationships = asyncio.run(
        virtual_host_service.run_discovery(config=config, explicit_candidates=candidates)
    )

    table = Table(title=f"Discovered Virtual Hosts — {target} (Session: {session.session_id})")
    table.add_column("Candidate Hostname", style="cyan")
    table.add_column("Endpoint", style="dim")
    table.add_column("Classification", style="yellow")
    table.add_column("Conf", style="green", justify="right")
    table.add_column("Distinct", style="magenta", justify="center")
    table.add_column("HTTP Code", style="blue")
    table.add_column("SNI Status")

    for obs in observations:
        status_code = str(obs.host_header_obs.status_code) if obs.host_header_obs else "—"
        sni_status = obs.sni_obs.sni_status.value if obs.sni_obs else "—"
        table.add_row(
            obs.candidate_hostname,
            f"{obs.target_ip}:{obs.target_port}",
            obs.classification.value,
            f"{obs.confidence:.2f}",
            "✓" if obs.is_distinct_vhost else "✗",
            status_code,
            sni_status,
        )

    console.print(table)
    console.print(
        f"[bold green]✓ Session Complete:[/] Evaluated {session.candidates_count} candidates. "
        f"Found [bold cyan]{session.distinct_vhosts_count}[/] distinct virtual hosts, "
        f"[bold yellow]{session.cdn_fronted_count}[/] CDN-fronted, "
        f"[bold magenta]{session.shared_ip_count}[/] shared-IP mappings."
    )


@app.command("dns")
def correlate_dns(
    target_ip: Optional[str] = typer.Option(None, "--target-ip", "-i", help="Target IP address to match against"),
    candidates: List[str] = typer.Argument(..., help="Hostnames to resolve and correlate"),
    timeout: float = typer.Option(5.0, "--timeout", help="DNS query timeout in seconds"),
):
    """Resolve candidate hostnames and correlate shared IP addresses."""
    correlator = VirtualHostDnsCorrelator(target_ip=target_ip, timeout=timeout)
    results = asyncio.run(correlator.correlate_candidates(candidates))

    table = Table(title="DNS & IP Virtual Host Correlation")
    table.add_column("Hostname", style="cyan")
    table.add_column("Resolved IPv4", style="green")
    table.add_column("CNAME", style="yellow")
    table.add_column("Matches Target IP", style="magenta")
    table.add_column("Shared With")

    for host, rec in results.items():
        v4_str = ", ".join(rec.ipv4_addresses) if rec.ipv4_addresses else "—"
        cname_str = ", ".join(rec.cnames) if rec.cnames else "—"
        match_str = "YES" if rec.matches_target_ip else "NO"
        shared_str = ", ".join(rec.shared_with_hostnames) if rec.shared_with_hostnames else "None"
        table.add_row(host, v4_str, cname_str, match_str, shared_str)

    console.print(table)


@app.command("sni")
def probe_sni(
    target_ip: str = typer.Argument(..., help="Target IP address"),
    sni: str = typer.Argument(..., help="SNI hostname to test"),
    port: int = typer.Option(443, "--port", "-p", help="Target HTTPS port"),
    timeout: float = typer.Option(10.0, "--timeout", help="TLS handshake timeout"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Permit private IP testing"),
):
    """Probe TLS SNI negotiation on a target IP:port."""
    prober = TlsSniProber(target_ip=target_ip, target_port=port, timeout=timeout, allow_private_ips=allow_private)
    obs = asyncio.run(prober.probe(sni))

    table = Table(title=f"TLS SNI Probe: {target_ip}:{port} (SNI={sni})")
    table.add_column("Attribute", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("SNI Status", obs.sni_status.value)
    table.add_row("TLS Version", obs.tls_version or "—")
    table.add_row("Cipher Suite", obs.cipher_suite or "—")
    table.add_row("Certificate Subject", obs.certificate_subject or "—")
    table.add_row("Issuer", obs.issuer or "—")
    table.add_row("SAN Entries", ", ".join(obs.san_entries[:10]) if obs.san_entries else "—")
    table.add_row("Cert SHA256", obs.cert_sha256 or "—")
    if obs.error:
        table.add_row("Error", f"[red]{obs.error}[/]")

    console.print(table)


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Virtual host discovery session ID"),
    format: str = typer.Option("markdown", "--format", "-f", help="Export format: json, jsonl, csv, markdown, html"),
):
    """Export virtual host discovery session data."""
    fmt = format.lower()
    if fmt == "json":
        out = virtual_host_service.export_json(session_id)
    elif fmt == "jsonl":
        out = virtual_host_service.export_jsonl(session_id)
    elif fmt == "csv":
        out = virtual_host_service.export_csv(session_id)
    elif fmt == "html":
        out = virtual_host_service.export_html(session_id)
    else:
        out = virtual_host_service.export_markdown(session_id)

    console.print(out)
