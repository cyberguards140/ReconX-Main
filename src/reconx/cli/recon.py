"""ReconX CLI: Domain and Infrastructure Reconnaissance Commands."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from reconx.core.recon.dns_intel import DNSIntelligenceEngine
from reconx.core.recon.email_intel import EmailIntelligenceEngine
from reconx.core.tools.registry import tool_registry

app = typer.Typer(help="Domain, DNS, WHOIS, ASN and infrastructure intelligence")
console = Console()


@app.command("domain")
def recon_domain(
    domain: str = typer.Argument(..., help="Domain name to analyze"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Enumerate domain details and perform full DNS resolution."""

    async def _run():
        res = await DNSIntelligenceEngine.resolve_all_records(domain)
        if as_json:
            console.print(json.dumps(res, indent=2))
            return

        console.print(f"[bold cyan]Domain Intelligence:[/bold cyan] {domain}")
        table = Table(title="DNS Records")
        table.add_column("Type", style="cyan")
        table.add_column("Values", style="green")

        for rtype, vals in res.get("records", {}).items():
            table.add_row(rtype, "\n".join(vals))
        console.print(table)

    asyncio.run(_run())


@app.command("subdomains")
def recon_subdomains(
    domain: str = typer.Argument(..., help="Domain to enumerate subdomains for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Enumerate subdomains using integrated Subfinder or passive intelligence."""

    async def _run():
        subfinder = tool_registry.get_adapter("subfinder")
        subs = []
        if subfinder and subfinder.is_available():
            console.print(f"[dim]Running Subfinder on {domain}...[/dim]")
            proc = await subfinder.execute(domain)
            raw = proc.stdout
            subs = [line.strip() for line in raw.splitlines() if line.strip() and domain in line.strip()]
        else:
            # Fallback: DNS standard check
            dns_res = await DNSIntelligenceEngine.resolve_all_records(domain)
            subs = [domain] + [c for c in dns_res.get("cnames", []) if domain in c]

        subs = sorted(list(set(subs)))
        if as_json:
            console.print(json.dumps({"domain": domain, "subdomains_count": len(subs), "subdomains": subs}, indent=2))
            return

        table = Table(title=f"Discovered Subdomains for {domain} ({len(subs)})")
        table.add_column("Subdomain", style="green")
        for s in subs:
            table.add_row(s)
        console.print(table)

    asyncio.run(_run())


@app.command("dns")
def recon_dns(
    domain: str = typer.Argument(..., help="Target domain"),
    record_type: Optional[str] = typer.Option(None, "--type", "-t", help="Specific record type (e.g. A, MX, TXT)"),
    nameserver: Optional[str] = typer.Option(None, "--nameserver", "-n", help="Custom DNS nameserver"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Query DNS records for a domain."""

    async def _run():
        ns_list = [nameserver] if nameserver else None
        res = await DNSIntelligenceEngine.resolve_all_records(domain, nameservers=ns_list)
        records = res.get("records", {})
        if record_type:
            target_rtype = record_type.upper().strip()
            records = {target_rtype: records.get(target_rtype, [])}

        if as_json:
            console.print(json.dumps({"domain": domain, "records": records}, indent=2))
            return

        table = Table(title=f"DNS Records: {domain}")
        table.add_column("Type", style="cyan")
        table.add_column("Entries", style="green")
        for rtype, entries in records.items():
            table.add_row(rtype, "\n".join(entries) if entries else "[dim]None[/dim]")
        console.print(table)

    asyncio.run(_run())


@app.command("reverse-dns")
def recon_reverse_dns(
    ip: str = typer.Argument(..., help="IP address to look up"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Perform reverse DNS (PTR) resolution on an IP address."""

    async def _run():
        hostnames = await DNSIntelligenceEngine.reverse_dns_lookup(ip)
        if as_json:
            console.print(json.dumps({"ip": ip, "hostnames": hostnames}, indent=2))
            return

        console.print(f"[bold cyan]Reverse DNS (PTR) for {ip}:[/bold cyan]")
        if hostnames:
            for h in hostnames:
                console.print(f"  [green]• {h}[/green]")
        else:
            console.print("  [dim]No PTR records returned.[/dim]")

    asyncio.run(_run())


@app.command("asn")
def recon_asn(
    ip: str = typer.Argument(..., help="IP address to look up"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Retrieve ASN and BGP network ownership details for an IP."""

    async def _run():
        info = await DNSIntelligenceEngine.extract_asn_info(ip)
        if as_json:
            console.print(json.dumps(info, indent=2))
            return

        console.print(f"[bold cyan]ASN Network Intelligence for {ip}:[/bold cyan]")
        table = Table(show_header=False)
        table.add_column("Key", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("IP", info.get("ip", ip))
        table.add_row("ASN", str(info.get("asn")))
        table.add_row("Organization", str(info.get("asn_org")))
        table.add_row("BGP Prefix", str(info.get("prefix")))
        table.add_row("Country", str(info.get("country")))
        table.add_row("Is Private", str(info.get("is_private")))
        console.print(table)

    asyncio.run(_run())


@app.command("whois")
def recon_whois(
    domain: str = typer.Argument(..., help="Domain name to look up"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Query registration and registrar WHOIS details for a domain."""

    async def _run():
        info = await DNSIntelligenceEngine.whois_lookup(domain)
        if as_json:
            console.print(json.dumps(info, indent=2))
            return

        console.print(f"[bold cyan]WHOIS Registration for {domain}:[/bold cyan]")
        table = Table(show_header=False)
        table.add_column("Field", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("Domain", info.get("domain", domain))
        table.add_row("Registrar", str(info.get("registrar") or "Unknown"))
        table.add_row("Created", str(info.get("creation_date") or "Unknown"))
        table.add_row("Expires", str(info.get("expiry_date") or "Unknown"))
        table.add_row("Nameservers", "\n".join(info.get("nameservers", [])) or "None")
        console.print(table)

    asyncio.run(_run())


@app.command("certificates")
def recon_certificates(
    host: str = typer.Argument(..., help="Host or domain to inspect"),
    port: int = typer.Option(443, "--port", "-p", help="TLS port"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Fetch and inspect TLS certificate SANs, validity, and ciphers."""

    async def _run():
        details = await DNSIntelligenceEngine.fetch_tls_cert_details(host, port=port)
        if as_json:
            console.print(json.dumps(details, indent=2))
            return

        console.print(f"[bold cyan]TLS Certificate Details for {host}:{port}[/bold cyan]")
        table = Table(show_header=False)
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")
        table.add_row("TLS Version", str(details.get("tls_version")))
        table.add_row("Cipher", str(details.get("cipher")))
        table.add_row("Valid From", str(details.get("notBefore")))
        table.add_row("Valid Until", str(details.get("notAfter")))
        table.add_row("Subject Alt Names (SANs)", "\n".join(details.get("subjectAltName", [])) or "None")
        console.print(table)

    asyncio.run(_run())


@app.command("infrastructure")
def recon_infrastructure(
    target: str = typer.Argument(..., help="Root target to map infrastructure for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Compile comprehensive infrastructure dossier: DNS, IP ownership, ASN, and TLS."""

    async def _run():
        dns_res = await DNSIntelligenceEngine.resolve_all_records(target)
        ips = dns_res.get("ips", [])
        asn_results = []
        for ip in ips[:5]:
            asn_results.append(await DNSIntelligenceEngine.extract_asn_info(ip))

        tls_res = await DNSIntelligenceEngine.fetch_tls_cert_details(target)

        dossier = {
            "target": target,
            "dns": dns_res,
            "asn": asn_results,
            "tls": tls_res,
        }

        if as_json:
            console.print(json.dumps(dossier, indent=2))
            return

        console.print(f"[bold cyan]Infrastructure Dossier for {target}:[/bold cyan]")
        console.print(f"[bold]IPs:[/bold] {', '.join(ips) if ips else 'None'}")
        if asn_results:
            console.print(f"[bold]ASN:[/bold] {asn_results[0].get('asn')} - {asn_results[0].get('asn_org')}")
        console.print(f"[bold]TLS SANs:[/bold] {', '.join(tls_res.get('subjectAltName', []))[:120]}...")

    asyncio.run(_run())


@app.command("email")
def recon_email(
    domain: str = typer.Argument(..., help="Domain to inspect email security posture for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Inspect email security posture: MX routing, SPF, DMARC, and DKIM controls."""

    async def _run():
        engine = EmailIntelligenceEngine()
        report = await engine.analyze_domain(domain)
        if as_json:
            console.print(json.dumps(report, indent=2))
            return

        console.print(f"[bold cyan]Email Security Intelligence for {domain}:[/bold cyan]")
        posture = report.get("posture_summary", {})
        console.print(f"[bold]Overall Status:[/bold] [yellow]{posture.get('overall_status')}[/yellow]")

        table = Table(title="Email Controls")
        table.add_column("Control", style="cyan")
        table.add_column("Configured", style="bold")
        table.add_column("Details", style="green")

        spf = report.get("spf", {})
        spf_data = spf.get("data") or {}
        table.add_row(
            "SPF",
            "[green]YES[/green]" if spf.get("found") else "[red]NO[/red]",
            f"{spf_data.get('policy_strength', 'None')} ({spf_data.get('all_qualifier', '')})",
        )

        dmarc = report.get("dmarc", {})
        dmarc_data = dmarc.get("data") or {}
        table.add_row(
            "DMARC",
            "[green]YES[/green]" if dmarc.get("found") else "[red]NO[/red]",
            f"Policy: {dmarc_data.get('policy', 'None')} ({dmarc_data.get('policy_strength', '')})",
        )

        dkim = report.get("dkim", {})
        found_dkim = dkim.get("found_records", [])
        table.add_row(
            "DKIM",
            f"[green]YES ({len(found_dkim)})[/green]" if found_dkim else "[dim]NO[/dim]",
            f"Selectors found: {', '.join(r.get('selector') for r in found_dkim) or 'None'}",
        )

        console.print(table)

        mx = report.get("mx_records", [])
        if mx:
            mx_strs = [f"{m.get('exchange')} ({m.get('preference')})" for m in mx]
            console.print(f"[bold]MX Exchangers:[/bold] {', '.join(mx_strs)}")

    asyncio.run(_run())


@app.command("permutations")
def recon_permutations(
    domain: str = typer.Argument(..., help="Domain to generate subdomain permutations for"),
    subdomains: list[str] = typer.Option(None, "--sub", "-s", help="Known subdomains to mutate"),
    limit: int = typer.Option(50, "--limit", "-l", help="Maximum permutations to output"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Generate targeted subdomain alterations and permutations (dev-, -staging, -api)."""
    results = DNSIntelligenceEngine.generate_subdomain_permutations(
        domain, known_subdomains=subdomains, limit=limit
    )
    if as_json:
        console.print(json.dumps(results, indent=2))
        return

    console.print(f"[bold cyan]Subdomain Permutations for {domain} ({len(results)} generated):[/bold cyan]")
    for item in results:
        console.print(f"  • {item}")
