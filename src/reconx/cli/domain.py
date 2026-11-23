"""
ReconX Stage 9 — Advanced Domain Discovery & Intelligence CLI Subsystem.
Provides operators with comprehensive commands for PSL normalization,
multi-probe validation, wildcard DNS detection, classification, RDAP/WHOIS lookup,
and full-spectrum intelligence snapshots.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.domain.classifier import domain_classifier
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.domain.passive import passive_discovery
from reconx.core.domain.registration import registration_intelligence
from reconx.core.domain.service import domain_intel_service
from reconx.core.domain.validator import domain_validator
from reconx.core.domain.wildcard import wildcard_detector
from reconx.core.domain.wordlists import wordlist_manager

app = typer.Typer(
    name="domain",
    help="Advanced domain discovery, PSL normalization, and domain intelligence",
    no_args_is_help=True,
)
console = Console()


@app.command("normalize")
def normalize_cmd(
    target: str = typer.Argument(..., help="Domain name, FQDN, or URL to normalize"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Decompose domain using RFC 1035 rules and Public Suffix List boundaries."""
    info = domain_normalizer.normalize(target)

    if as_json:
        console.print_json(info.model_dump_json(indent=2))
        return

    table = Table(title=f"Domain Normalization: {target}", show_header=True)
    table.add_column("Property", style="cyan bold")
    table.add_column("Value", style="green")

    table.add_row("Normalized Domain", info.normalized_domain)
    table.add_row("Root Domain (PSL)", info.root_domain)
    table.add_row("Subdomain", info.subdomain or "[dim](none)[/dim]")
    table.add_row("Domain Label", info.domain)
    table.add_row("Public Suffix", info.suffix)
    table.add_row("Punycode (ASCII)", info.punycode)
    table.add_row("Unicode (IDN)", info.unicode)
    table.add_row("Is Root Domain", str(info.is_root))
    table.add_row("Valid RFC Syntax", str(info.is_valid_syntax))
    table.add_row("Total Length", f"{info.total_length} octets")
    table.add_row("Labels Count", str(info.labels_count))

    console.print(table)


@app.command("validate")
def validate_cmd(
    target: str = typer.Argument(..., help="Domain to validate"),
    check_dns: bool = typer.Option(True, "--dns/--no-dns", help="Perform live DNS resolution"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="DNS resolution timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Validate domain syntax, scope restrictions, and DNS resolvability."""
    res = asyncio.run(domain_validator.validate(target, check_dns=check_dns, timeout=timeout))

    if as_json:
        console.print_json(res.model_dump_json(indent=2))
        return

    status_color = "green" if res.is_valid and res.status.value in ("VALID", "RESOLVABLE") else "red"
    if res.status.value == "TEMPORARY_DNS_ERROR":
        status_color = "yellow"

    table = Table(title=f"Domain Validation: {target}", show_header=True)
    table.add_column("Metric", style="cyan bold")
    table.add_column("Status / Detail", style=status_color)

    table.add_row("Domain", res.domain)
    table.add_row("Syntax Valid", str(res.is_valid))
    table.add_row("Validation Status", res.status.value)
    table.add_row("Resolvable", str(res.resolvable))
    table.add_row("In Scope", str(res.in_scope))
    table.add_row("Resolved IPs", ", ".join(res.ips) if res.ips else "[dim]None[/dim]")
    table.add_row("Response Latency", f"{res.dns_response_time_ms:.2f} ms")
    if res.error_detail:
        table.add_row("Error Detail", res.error_detail)

    console.print(table)


@app.command("wildcard")
def wildcard_cmd(
    target: str = typer.Argument(..., help="Domain zone to probe for wildcard DNS"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Probe target zone with entropy-rich canary hostnames to detect wildcard DNS."""
    res = asyncio.run(wildcard_detector.detect(target))

    if as_json:
        console.print_json(res.model_dump_json(indent=2))
        return

    wc_style = "bold red" if res.has_wildcard else "bold green"
    table = Table(title=f"Wildcard DNS Detection: {target}", show_header=True)
    table.add_column("Field", style="cyan bold")
    table.add_column("Evidence", style=wc_style)

    table.add_row("Domain", res.domain)
    table.add_row("Wildcard Present", str(res.has_wildcard))
    table.add_row("Detection Status", res.status.value)
    table.add_row("Confidence", f"{res.confidence * 100:.1f}%")
    table.add_row("Probes Tested", str(res.probe_count))
    table.add_row("Wildcard IPs", ", ".join(res.resolved_ips) if res.resolved_ips else "[dim]None[/dim]")
    table.add_row("Wildcard CNAMEs", ", ".join(res.resolved_cnames) if res.resolved_cnames else "[dim]None[/dim]")

    console.print(table)


@app.command("classify")
def classify_cmd(
    target: str = typer.Argument(..., help="Domain to classify"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Classify domain by structural tier, operational role, and cloud/CDN indicators."""
    res = domain_classifier.classify(target)

    if as_json:
        console.print_json(res.model_dump_json(indent=2))
        return

    table = Table(title=f"Domain Classification: {target}", show_header=True)
    table.add_column("Category / Metric", style="cyan bold")
    table.add_column("Finding", style="magenta")

    table.add_row("Domain", res.domain)
    table.add_row("Primary Category", res.primary_category.value)
    table.add_row("All Categories", ", ".join(c.value for c in res.all_categories))
    table.add_row("Tags", ", ".join(res.tags))
    table.add_row("Confidence Score", f"{res.confidence_score * 100:.1f}%")
    table.add_row("Is Internal / Dev / Staging", str(res.is_internal_dev_staging))
    table.add_row("Is Infrastructure", str(res.is_infrastructure))
    table.add_row("Evidence", "\n".join(res.evidence) if res.evidence else "[dim]None[/dim]")

    console.print(table)


@app.command("rdap")
def rdap_cmd(
    target: str = typer.Argument(..., help="Domain to query registration for"),
    refresh: bool = typer.Option(False, "--refresh", "-r", help="Bypass cache and force fresh query"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Retrieve authoritative domain registration details via RDAP with WHOIS fallback."""
    info = asyncio.run(registration_intelligence.lookup(target, force_refresh=refresh))

    if as_json:
        console.print_json(info.model_dump_json(indent=2))
        return

    table = Table(title=f"Registration Intelligence: {info.domain}", show_header=True)
    table.add_column("Registration Field", style="cyan bold")
    table.add_column("Value", style="green")

    table.add_row("Domain", info.domain)
    table.add_row("Protocol Used", info.protocol)
    table.add_row("Registrar", info.registrar or "[dim]Unknown[/dim]")
    table.add_row("Created Date", info.creation_date or "[dim]Unknown[/dim]")
    table.add_row("Expiration Date", info.expiration_date or "[dim]Unknown[/dim]")
    table.add_row("Updated Date", info.updated_date or "[dim]Unknown[/dim]")
    table.add_row("Nameservers", ", ".join(info.nameservers) if info.nameservers else "[dim]None[/dim]")
    table.add_row("Registrant Org", info.registrant_organization or "[dim]Redacted / Private[/dim]")
    table.add_row("Registrant Country", info.registrant_country or "[dim]Unknown[/dim]")
    table.add_row("Privacy Redacted", str(info.is_redacted))

    console.print(table)


@app.command("intel")
def intel_cmd(
    target: str = typer.Argument(..., help="Domain to gather full intelligence for"),
    passive: bool = typer.Option(True, "--passive/--no-passive", help="Run passive OSINT sources"),
    active: bool = typer.Option(False, "--active", help="Run active subdomain candidate probing"),
    limit: int = typer.Option(30, "--limit", "-l", help="Candidate active probing limit"),
    persist: bool = typer.Option(False, "--persist", "-p", help="Persist snapshot to Stage 7 intelligence database"),
    project_id: str = typer.Option("default", "--project", help="Project identifier for persistence"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output full JSON snapshot"),
):
    """Execute complete end-to-end domain discovery, validation, and intelligence aggregation."""
    snapshot = asyncio.run(
        domain_intel_service.gather_intelligence(
            target,
            run_passive=passive,
            run_active=active,
            active_limit=limit,
            project_id=project_id,
        )
    )

    if persist:
        asyncio.run(domain_intel_service.persist_snapshot(snapshot, project_id=project_id))
        console.print(f"[bold green]✓ Successfully persisted domain intelligence to project: {project_id}[/bold green]")

    if as_json:
        console.print_json(snapshot.model_dump_json(indent=2))
        return

    # Render comprehensive visual summary
    console.print(Panel(f"[bold cyan]Domain Intelligence Dossier:[/bold cyan] [bold yellow]{snapshot.domain}[/bold yellow]"))

    # Summary table
    t_summary = Table(title="Core Decomposition & Status", show_header=True)
    t_summary.add_column("Dimension", style="cyan")
    t_summary.add_column("Intelligence Value", style="white")

    t_summary.add_row("Root Domain", snapshot.normalized_info.root_domain)
    t_summary.add_row("Primary Category", snapshot.classification.primary_category.value)
    t_summary.add_row("DNS Resolvable", str(snapshot.validation.resolvable))
    t_summary.add_row("Wildcard DNS", f"{snapshot.wildcard.has_wildcard} ({snapshot.wildcard.status.value})")
    t_summary.add_row("Discovered Subdomains", str(len(snapshot.subdomains_discovered)))
    t_summary.add_row("Sources Consulted", ", ".join(snapshot.sources))
    t_summary.add_row("Graph Relationships", str(len(snapshot.relationships)))
    console.print(t_summary)

    # DNS records
    if snapshot.dns_records:
        t_dns = Table(title="Harvested DNS Records", show_header=True)
        t_dns.add_column("Type", style="yellow")
        t_dns.add_column("Values", style="green")
        for rtype, vals in snapshot.dns_records.items():
            t_dns.add_row(rtype, ", ".join(vals))
        console.print(t_dns)

    # Discovered subdomains sample
    if snapshot.subdomains_discovered:
        t_subs = Table(title=f"Discovered Subdomains (Total: {len(snapshot.subdomains_discovered)})", show_header=True)
        t_subs.add_column("Discovered Hostname", style="magenta")
        for sub in snapshot.subdomains_discovered[:15]:
            t_subs.add_row(sub)
        if len(snapshot.subdomains_discovered) > 15:
            t_subs.add_row(f"[dim]... and {len(snapshot.subdomains_discovered) - 15} more[/dim]")
        console.print(t_subs)


@app.command("sources")
def sources_cmd(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List supported passive and active intelligence sources and capability profiles."""
    profiles = passive_discovery.SOURCE_PROFILES

    if as_json:
        console.print_json(json.dumps(profiles, indent=2))
        return

    table = Table(title="Domain Intelligence Source Profiles", show_header=True)
    table.add_column("Source Key", style="cyan bold")
    table.add_column("Name", style="white")
    table.add_column("Type", style="yellow")
    table.add_column("Reliability", style="green")
    table.add_column("Passive", style="magenta")
    table.add_column("Requires Key", style="red")

    for key, p in profiles.items():
        table.add_row(
            key,
            p["name"],
            p["type"],
            f"{p['reliability_weight'] * 100:.0f}%",
            str(p["passive"]),
            str(p["requires_api_key"]),
        )

    console.print(table)


@app.command("wordlist")
def wordlist_cmd(
    path: Optional[str] = typer.Option(None, "--path", "-p", help="Custom wordlist file to inspect"),
    sample: int = typer.Option(10, "--sample", "-s", help="Sample count"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect and sample wordlist candidate dataset."""
    words = wordlist_manager.load_wordlist(path, max_entries=sample)

    if as_json:
        console.print_json(json.dumps({"source": path or "builtin", "count": len(words), "sample": words}, indent=2))
        return

    table = Table(title=f"Wordlist Dataset: {path or 'Built-in Curated Defaults'}", show_header=True)
    table.add_column("#", style="dim")
    table.add_column("Candidate Label", style="cyan")

    for i, w in enumerate(words, start=1):
        table.add_row(str(i), w)

    console.print(table)
