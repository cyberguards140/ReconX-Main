"""
ReconX Stage 16 — Email Infrastructure Intelligence & Mail Security Posture CLI.
Commands for MX routing, SPF lookup accounting, DMARC alignment, DKIM selector discovery,
MTA-STS/TLS-RPT transport security, mail provider signatures, and historical drift auditing.
"""

from __future__ import annotations

import asyncio
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.email.models import (
    EmailQueryConfig,
    FindingSeverity,
)
from reconx.core.email.service import email_intelligence_service

app = typer.Typer(
    name="email",
    help="Email infrastructure intelligence, mail routing & security posture auditing",
    no_args_is_help=True,
)

console = Console()


@app.command("overview")
def overview_cmd(
    domain: str = typer.Argument(..., help="Domain name to assess (e.g. example.com)"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="DNS query timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Run comprehensive email infrastructure and security posture assessment."""
    config = EmailQueryConfig(timeout=timeout)
    dossier = asyncio.run(email_intelligence_service.assess_domain(domain, config=config))

    if as_json:
        console.print_json(dossier.model_dump_json(indent=2))
        return

    summary = dossier.posture_summary
    score_color = 'green' if summary.overall_posture_score >= 70 else 'yellow' if summary.overall_posture_score >= 40 else 'red'
    console.print(Panel(
        f"[bold cyan]Email Security Posture Overview: {dossier.domain}[/bold cyan]\n"
        f"Score: [{score_color} bold]{summary.overall_posture_score}/100[/] "
        f"| Status: [bold magenta]{summary.overall_status}[/] "
        f"| Assessment Time: [dim]{dossier.duration_ms} ms[/dim]"
    ))

    # Controls Summary Table
    t = Table(title="Email Security Controls Status", show_header=True)
    t.add_column("Security Control", style="cyan")
    t.add_column("Deployment Status", style="bold")
    t.add_column("Key Configuration Parameters", style="white")

    # MX
    if summary.is_null_mx:
        t.add_row("MX Routing", "[blue]NULL MX[/blue]", "RFC 7505 Null MX (host '.' pref 0)")
    elif summary.has_mx:
        t.add_row("MX Routing", "[green]CONFIGURED[/green]", f"{summary.mx_count} MX hosts published")
    else:
        t.add_row("MX Routing", "[dim]NONE[/dim]", "No MX records published")

    # SPF
    if summary.has_spf:
        spf_status = "[red]DEFECTIVE[/red]" if not summary.spf_valid else (
            "[yellow]OVERFLOW[/yellow]" if summary.spf_lookup_count > 10 else "[green]ACTIVE[/green]"
        )
        t.add_row("SPF (RFC 7208)", spf_status, f"Lookups: {summary.spf_lookup_count}/10 | Valid: {summary.spf_valid}")
    else:
        t.add_row("SPF (RFC 7208)", "[red]MISSING[/red]", "No SPF record on apex")

    # DMARC
    if summary.has_dmarc:
        dmarc_status = "[green]ENFORCED[/green]" if summary.dmarc_enforced else "[yellow]MONITORING[/yellow]"
        t.add_row("DMARC (RFC 7489)", dmarc_status, f"Policy: p={summary.dmarc_policy.value} | Enforced: {summary.dmarc_enforced}")
    else:
        t.add_row("DMARC (RFC 7489)", "[red]MISSING[/red]", "No DMARC record at _dmarc")

    # DKIM
    if summary.has_dkim:
        t.add_row("DKIM (RFC 6376)", "[green]DISCOVERED[/green]", f"{summary.dkim_selectors_found} valid keys discovered")
    else:
        t.add_row("DKIM (RFC 6376)", "[dim]UNDISCOVERED[/dim]", "No tested selectors published")

    # MTA-STS
    if summary.has_mta_sts:
        t.add_row("MTA-STS (RFC 8461)", "[green]ACTIVE[/green]", f"Mode: {summary.mta_sts_mode.value}")
    else:
        t.add_row("MTA-STS (RFC 8461)", "[dim]NONE[/dim]", "No MTA-STS record at _mta-sts")

    # TLS-RPT
    if summary.has_tls_rpt:
        t.add_row("TLS-RPT (RFC 8460)", "[green]ACTIVE[/green]", "Published at _smtp._tls")
    else:
        t.add_row("TLS-RPT (RFC 8460)", "[dim]NONE[/dim]", "No TLS-RPT record published")

    console.print(t)

    # Identified Providers
    if dossier.identified_providers:
        console.print(f"[bold]Attributed Mail Providers:[/bold] [cyan]{', '.join(dossier.identified_providers)}[/cyan]")

    # Findings summary
    if dossier.findings:
        ft = Table(title=f"Security Posture Findings ({len(dossier.findings)})", show_header=True)
        ft.add_column("Finding ID", style="cyan")
        ft.add_column("Severity", style="bold")
        ft.add_column("Title", style="white")
        ft.add_column("Evidence", style="dim")

        for f in dossier.findings:
            sev_style = "red" if f.severity == FindingSeverity.CONFIRMED_DEFECT else (
                "yellow" if f.severity == FindingSeverity.POTENTIAL_WEAKNESS else "cyan"
            )
            ft.add_row(f.finding_id, f"[{sev_style}]{f.severity.value}[/{sev_style}]", f.title, f.technical_evidence)
        console.print(ft)


@app.command("mx")
def mx_cmd(
    domain: str = typer.Argument(..., help="Domain name to query MX records"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="DNS query timeout"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect mail exchange routing topology, server IPs, and provider attribution."""
    mx_hosts = asyncio.run(email_intelligence_service.mx_analyzer.analyze(domain))

    if as_json:
        import json
        console.print_json(json.dumps([m.model_dump() for m in mx_hosts], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]MX Mail Routing Topology: {domain}[/bold cyan]"))
    if not mx_hosts:
        console.print("[yellow]No MX records discovered for this domain.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Pref", style="bold magenta", justify="right")
    t.add_column("Exchange Host", style="cyan")
    t.add_column("IPv4 Endpoints", style="green")
    t.add_column("IPv6 Endpoints", style="blue")
    t.add_column("Attributed Provider", style="yellow")
    t.add_column("Status", style="bold")

    for m in mx_hosts:
        if m.is_null_mx:
            t.add_row("0", ".", "-", "-", "RFC 7505 Null MX", "[blue]NO EMAIL ACCEPTED[/blue]")
            continue
        ipv4_str = ", ".join(m.ipv4_addresses) if m.ipv4_addresses else "[dim]None[/dim]"
        ipv6_str = ", ".join(m.ipv6_addresses) if m.ipv6_addresses else "[dim]None[/dim]"
        status_str = "[green]Resolvable[/green]" if m.is_resolvable else "[red]Orphaned[/red]"
        t.add_row(str(m.preference), m.hostname, ipv4_str, ipv6_str, m.provider_name or "Unknown", status_str)

    console.print(t)


@app.command("spf")
def spf_cmd(
    domain: str = typer.Argument(..., help="Domain name to evaluate SPF record"),
    recurse: bool = typer.Option(True, "--recurse/--no-recurse", help="Follow includes to calculate lookups"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="DNS timeout"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Audit SPF policy record, mechanism breakdown, and 10-DNS-lookup limits (RFC 7208)."""
    spf_info = asyncio.run(email_intelligence_service.spf_evaluator.analyze(domain, enable_recursion=recurse))

    if as_json:
        console.print_json(spf_info.model_dump_json(indent=2))
        return

    v_color = 'green' if spf_info.is_valid else 'red'
    l_color = 'green' if spf_info.dns_lookup_count <= 10 else 'red'
    console.print(Panel(
        f"[bold cyan]SPF Policy Intelligence: {domain}[/bold cyan]\n"
        f"Valid: [{v_color} bold]{spf_info.is_valid}[/] | "
        f"DNS Lookups: [{l_color} bold]{spf_info.dns_lookup_count}/10[/] | "
        f"Terminating Qualifier: [bold magenta]{spf_info.all_qualifier.value if spf_info.all_qualifier else 'None'}[/]"
    ))

    if spf_info.raw_record:
        console.print(f"[bold]Raw SPF Record:[/bold] [dim]{spf_info.raw_record}[/dim]\n")

    t = Table(title="Parsed SPF Mechanisms", show_header=True)
    t.add_column("Type", style="cyan")
    t.add_column("Qualifier", style="magenta")
    t.add_column("Target / Payload", style="white")
    t.add_column("Consumes DNS Lookup?", style="yellow")

    for mech in spf_info.mechanisms:
        t.add_row(
            mech.mechanism_type,
            mech.qualifier.value,
            mech.target_value or mech.raw_value,
            "[red]Yes (1)[/red]" if mech.is_dns_lookup else "[green]No (0)[/green]",
        )

    console.print(t)

    if spf_info.syntax_errors:
        console.print("\n[bold red]Syntax & RFC 7208 Violations:[/bold red]")
        for err in spf_info.syntax_errors:
            console.print(f"  • [red]{err}[/red]")


@app.command("dmarc")
def dmarc_cmd(
    domain: str = typer.Argument(..., help="Domain name to evaluate DMARC policy"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="DNS query timeout"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Audit DMARC policy tags, alignment modes, and reporting URIs (RFC 7489)."""
    dmarc_info = asyncio.run(email_intelligence_service.dmarc_evaluator.analyze(domain, check_external_auth=True))

    if as_json:
        console.print_json(dmarc_info.model_dump_json(indent=2))
        return

    p_color = 'green' if dmarc_info.policy.value in ('quarantine', 'reject') else 'yellow'
    console.print(Panel(
        f"[bold cyan]DMARC Policy Audit: {domain}[/bold cyan]\n"
        f"Policy: [{p_color} bold]{dmarc_info.policy.value}[/] | "
        f"Subdomain Policy: [cyan]{dmarc_info.subdomain_policy.value if dmarc_info.subdomain_policy else 'inherit'}[/] | "
        f"Percentage: [bold]{dmarc_info.percentage}%[/]"
    ))

    if dmarc_info.raw_record:
        console.print(f"[bold]Raw DMARC Record:[/bold] [dim]{dmarc_info.raw_record}[/dim]\n")

    t = Table(show_header=True)
    t.add_column("Parameter", style="cyan")
    t.add_column("Configured Value", style="bold white")

    t.add_row("Policy Mode (p)", dmarc_info.policy.value)
    t.add_row("Subdomain Policy (sp)", dmarc_info.subdomain_policy.value if dmarc_info.subdomain_policy else "default (inherits p)")
    t.add_row("Enforcement Percentage (pct)", f"{dmarc_info.percentage}%")
    t.add_row("SPF Alignment (aspf)", "Strict (s)" if dmarc_info.aspf.value == "s" else "Relaxed (r)")
    t.add_row("DKIM Alignment (adkim)", "Strict (s)" if dmarc_info.adkim.value == "s" else "Relaxed (r)")
    t.add_row("Aggregate Reports (rua)", ", ".join(dmarc_info.rua_reporting_uris) if dmarc_info.rua_reporting_uris else "[dim]None[/dim]")
    t.add_row("Forensic Reports (ruf)", ", ".join(dmarc_info.ruf_forensic_uris) if dmarc_info.ruf_forensic_uris else "[dim]None[/dim]")

    console.print(t)

    if dmarc_info.syntax_errors:
        console.print("\n[bold red]DMARC Configuration Observations & Errors:[/bold red]")
        for err in dmarc_info.syntax_errors:
            console.print(f"  • [red]{err}[/red]")


@app.command("dkim")
def dkim_cmd(
    domain: str = typer.Argument(..., help="Domain name to probe DKIM selectors"),
    selectors: Optional[str] = typer.Option(None, "--selectors", "-s", help="Comma-separated selectors to test"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="DNS query timeout"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Probe candidate DKIM selectors, decode public keys, and inspect key bit sizes."""
    sel_list = [s.strip() for s in selectors.split(",") if s.strip()] if selectors else None
    keys = asyncio.run(email_intelligence_service.dkim_engine.discover_selectors(domain, selectors=sel_list))

    if as_json:
        import json
        console.print_json(json.dumps([k.model_dump() for k in keys], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]DKIM Selector Discovery & Key Inspection: {domain}[/bold cyan]"))
    if not keys:
        console.print("[yellow]No DKIM keys discovered across probed candidate selectors.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Selector", style="cyan")
    t.add_column("DNS Host", style="dim")
    t.add_column("Key Type", style="yellow")
    t.add_column("Key Size (Approx)", style="bold")
    t.add_column("Status", style="bold")

    for k in keys:
        bits_str = f"{k.key_bits_approx} bits" if k.key_bits_approx else "Unknown"
        bits_style = "green" if k.key_bits_approx and k.key_bits_approx >= 2048 else "yellow"
        status_str = "[red]REVOKED (p=empty)[/red]" if k.is_revoked else "[green]ACTIVE[/green]"
        t.add_row(k.selector, k.dns_host, k.key_type.upper(), f"[{bits_style}]{bits_str}[/{bits_style}]", status_str)

    console.print(t)


@app.command("mta-sts")
def mta_sts_cmd(
    domain: str = typer.Argument(..., help="Domain name to audit MTA-STS policy"),
    fetch_policy: bool = typer.Option(True, "--fetch/--no-fetch", help="Retrieve HTTPS policy file"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Audit MTA-STS transport security DNS record and well-known HTTPS policy document."""
    mta_info = asyncio.run(email_intelligence_service.mta_sts_engine.analyze_mta_sts(domain, fetch_policy=fetch_policy))

    if as_json:
        console.print_json(mta_info.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]MTA Strict Transport Security (RFC 8461): {domain}[/bold cyan]"))
    if not mta_info.has_dns_record:
        console.print("[yellow]No MTA-STS DNS record published at _mta-sts.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Field", style="cyan")
    t.add_column("Observed Value", style="bold white")

    t.add_row("DNS Record", mta_info.dns_record or "[dim]None[/dim]")
    t.add_row("Policy ID", mta_info.policy_id or "[dim]None[/dim]")
    t.add_row("Policy Mode", mta_info.policy_mode.value)
    t.add_row("Max Age Seconds", str(mta_info.max_age_seconds))
    t.add_row("Allowed MX Patterns", ", ".join(mta_info.mx_patterns) if mta_info.mx_patterns else "[dim]None[/dim]")
    t.add_row("Policy File Retrieved", "[green]Yes[/green]" if mta_info.policy_file_retrieved else "[red]No[/red]")

    console.print(t)


@app.command("tls-rpt")
def tls_rpt_cmd(
    domain: str = typer.Argument(..., help="Domain name to audit TLS-RPT policy"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Audit SMTP TLS Reporting (RFC 8460) DNS records and reporting endpoints."""
    rpt_info = asyncio.run(email_intelligence_service.mta_sts_engine.analyze_tls_rpt(domain))

    if as_json:
        console.print_json(rpt_info.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]SMTP TLS Reporting (RFC 8460): {domain}[/bold cyan]"))
    if not rpt_info.has_dns_record:
        console.print("[yellow]No TLS-RPT record published at _smtp._tls.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Field", style="cyan")
    t.add_column("Observed Value", style="bold white")

    t.add_row("DNS Record", rpt_info.dns_record or "[dim]None[/dim]")
    t.add_row("Version", rpt_info.version or "[dim]None[/dim]")
    t.add_row("Reporting URIs", ", ".join(rpt_info.rua_destinations) if rpt_info.rua_destinations else "[dim]None[/dim]")
    t.add_row("Valid", "[green]Yes[/green]" if rpt_info.is_valid else "[red]No[/red]")

    console.print(t)


@app.command("providers")
def providers_cmd(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List recognized mail service, gateway, and security filter providers."""
    sigs = email_intelligence_service.provider_catalog.list_signatures()

    if as_json:
        import json
        console.print_json(json.dumps([s.model_dump() for s in sigs], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Recognized Email Service Providers ({len(sigs)})[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("Provider ID", style="cyan")
    t.add_column("Official Name", style="bold green")
    t.add_column("Type", style="yellow")
    t.add_column("Description", style="dim")

    for s in sigs:
        t.add_row(s.provider_id, s.name, s.provider_type.value, s.description)

    console.print(t)


@app.command("smtp")
def smtp_cmd(
    host: str = typer.Argument(..., help="Mail server hostname or IP address (e.g. smtp.example.com)"),
    ip: Optional[str] = typer.Option(None, "--ip", help="Resolved IP address (defaults to resolving host)"),
    port: int = typer.Option(25, "--port", "-p", help="SMTP port (25, 587, 465)"),
    banner: bool = typer.Option(True, "--banner/--no-banner", help="Collect server greeting banner"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Handshake timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Controlled, opt-in SMTP service handshake to inspect STARTTLS advertisement and banner."""
    import socket

    target_ip = ip
    if not target_ip:
        try:
            target_ip = socket.gethostbyname(host)
        except Exception as exc:
            console.print(f"[red]Failed to resolve {host}: {exc}[/red]")
            raise typer.Exit(code=1)

    telemetry = asyncio.run(
        email_intelligence_service.smtp_prober.probe_host(
            host=host,
            ip=target_ip,
            port=port,
            collect_banner=banner,
        )
    )

    if as_json:
        console.print_json(telemetry.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]SMTP Service Telemetry: {host} ({target_ip}:{port})[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("Parameter", style="cyan")
    t.add_column("Observed Telemetry", style="bold white")

    t.add_row("Connected", "[green]Yes[/green]" if telemetry.is_connected else "[red]No[/red]")
    t.add_row("Greeting Banner", telemetry.server_greeting or "[dim]None[/dim]")
    t.add_row("STARTTLS Advertised", "[green]Yes[/green]" if telemetry.starttls_advertised else "[yellow]No[/yellow]")
    t.add_row("TLS Negotiated", "[green]Yes[/green]" if telemetry.tls_negotiated else "[dim]No[/dim]")
    t.add_row("TLS Protocol", telemetry.tls_version or "[dim]None[/dim]")
    t.add_row("Cipher Suite", telemetry.cipher_suite or "[dim]None[/dim]")
    t.add_row("Response Latency", f"{telemetry.response_time_ms} ms")
    if telemetry.error_message:
        t.add_row("Error", f"[red]{telemetry.error_message}[/red]")

    console.print(t)


@app.command("history")
def history_cmd(
    domain: str = typer.Argument(..., help="Domain name to inspect historical snapshots"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect stored historical email infrastructure snapshots for drift detection."""
    history = email_intelligence_service.history_mgr.get_history(domain)

    if as_json:
        import json
        console.print_json(json.dumps([h.model_dump() for h in history], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Historical Email Intelligence Snapshots: {domain}[/bold cyan]"))
    if not history:
        console.print("[yellow]No historical snapshots recorded in current session.[/yellow]")
        return

    t = Table(show_header=True)
    t.add_column("Snapshot #", style="dim")
    t.add_column("Timestamp (UTC)", style="cyan")
    t.add_column("Score", style="bold green")
    t.add_column("Status", style="yellow")
    t.add_column("MX Count", style="white")
    t.add_column("DMARC Policy", style="magenta")

    for idx, snap in enumerate(history, 1):
        s = snap.posture_summary
        t.add_row(
            str(idx),
            snap.assessed_at.strftime("%Y-%m-%d %H:%M:%S"),
            f"{s.overall_posture_score}/100",
            s.overall_status,
            str(s.mx_count),
            s.dmarc_policy.value,
        )

    console.print(t)
