"""
ReconX Stage 12 — DNS Intelligence CLI Subsystem.
Provides operators with commands to query DNS records, inspect email routing,
trace CNAME chains, evaluate DNSSEC/CAA posture, execute reverse DNS, compare resolvers,
and inspect cache performance.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.dns.caa import caa_analyzer
from reconx.core.dns.cache import dns_cache
from reconx.core.dns.cname import cname_analyzer
from reconx.core.dns.dnssec import dnssec_analyzer
from reconx.core.dns.email_intel import email_infrastructure_analyzer
from reconx.core.dns.models import DNSQueryConfig, DNSRecordType
from reconx.core.dns.resolvers import resolver_manager
from reconx.core.dns.reverse import reverse_dns_analyzer
from reconx.core.dns.service import dns_intelligence_service

app = typer.Typer(
    name="dns",
    help="Advanced DNS record intelligence, relationship analysis & infrastructure reconnaissance",
    no_args_is_help=True,
)
console = Console()


@app.command("query")
def query_cmd(
    domain: str = typer.Argument(..., help="Domain or hostname to query (e.g. example.com)"),
    types: Optional[str] = typer.Option(None, "--types", "-t", help="Comma-separated record types (e.g. A,AAAA,MX,NS,TXT,CAA,SOA)"),
    resolvers: Optional[str] = typer.Option(None, "--resolvers", "-r", help="Comma-separated custom resolver IPs"),
    timeout: float = typer.Option(3.0, "--timeout", help="DNS query timeout in seconds"),
    no_cache: bool = typer.Option(False, "--no-cache", help="Bypass DNS cache"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Query DNS records for a domain with configurable types and resolvers."""
    r_types = None
    if types:
        r_types = []
        for t in types.split(","):
            t_clean = t.strip().upper()
            if t_clean:
                try:
                    r_types.append(DNSRecordType.from_str(t_clean))
                except ValueError:
                    console.print(f"[bold yellow]Warning:[/bold yellow] Skipping unknown record type '{t_clean}'")

    res_list = [r.strip() for r in resolvers.split(",") if r.strip()] if resolvers else None
    cfg = DNSQueryConfig(resolvers=res_list or [], timeout=timeout, use_cache=not no_cache)

    try:
        records = asyncio.run(
            dns_intelligence_service.query_records(domain=domain, record_types=r_types, config=cfg)
        )
    except Exception as exc:
        console.print(f"[bold red]DNS Query Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(json.dumps([r.model_dump(mode="json") for r in records], indent=2))
        return

    console.print(Panel(f"[bold cyan]DNS Records Dossier:[/bold cyan] [bold yellow]{domain}[/bold yellow]"))

    if not records:
        console.print("[yellow]No DNS records returned for the specified query.[/yellow]")
        return

    table = Table(title=f"Resolved DNS Records ({len(records)} Total)", show_header=True)
    table.add_column("Type", style="bold yellow")
    table.add_column("Value / Destination", style="bold green")
    table.add_column("TTL", style="cyan")
    table.add_column("Resolver", style="white")
    table.add_column("Source", style="magenta")

    for r in records:
        table.add_row(
            r.record_type.value,
            r.record_value,
            str(r.ttl),
            r.resolver,
            r.source,
        )
    console.print(table)


@app.command("dossier")
def dossier_cmd(
    domain: str = typer.Argument(..., help="Target domain for full DNS reconnaissance dossier"),
    resolvers: Optional[str] = typer.Option(None, "--resolvers", "-r", help="Comma-separated custom resolver IPs"),
    persist: bool = typer.Option(False, "--persist", "-p", help="Persist findings to Stage 7 intelligence graph"),
    project_id: str = typer.Option("default-project", "--project", help="Project identifier for persistence"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Execute end-to-end DNS dossier analysis: records, CNAME, email, DNSSEC, CAA & topology."""
    res_list = [r.strip() for r in resolvers.split(",") if r.strip()] if resolvers else None
    cfg = DNSQueryConfig(resolvers=res_list or [])

    try:
        dossier = asyncio.run(
            dns_intelligence_service.get_dns_dossier(
                domain=domain, config=cfg, persist=persist, project_id=project_id
            )
        )
    except Exception as exc:
        console.print(f"[bold red]Dossier Generation Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(dossier.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Comprehensive DNS Intelligence Dossier:[/bold cyan] [bold yellow]{dossier.target}[/bold yellow]"))

    t_metrics = Table(title="Execution Telemetry", show_header=True)
    t_metrics.add_column("Metric", style="cyan")
    t_metrics.add_column("Value", style="green")
    t_metrics.add_row("Root Domain", dossier.root_domain)
    t_metrics.add_row("Total Records Collected", str(dossier.total_records_count))
    t_metrics.add_row("Execution Duration", f"{dossier.execution_duration_ms:.2f} ms")
    t_metrics.add_row("Cache Hits", str(dossier.cache_hits))
    t_metrics.add_row("Resolvers Used", ", ".join(dossier.resolvers_used))
    console.print(t_metrics)

    if dossier.configuration_observations:
        t_obs = Table(title="Configuration Observations", show_header=True)
        t_obs.add_column("Observation", style="white")
        for obs in dossier.configuration_observations:
            t_obs.add_row(f"• {obs}")
        console.print(t_obs)

    if dossier.relationships:
        t_rel = Table(title=f"Extracted Graph Relationships ({len(dossier.relationships)})", show_header=True)
        t_rel.add_column("Source", style="cyan")
        t_rel.add_column("Relationship", style="bold yellow")
        t_rel.add_column("Target", style="bold green")
        t_rel.add_column("Confidence", style="magenta")
        for rel in dossier.relationships[:20]:
            t_rel.add_row(
                f"{rel['source_type']}:{rel['source_value']}",
                rel["relationship_type"],
                f"{rel['target_type']}:{rel['target_value']}",
                f"{rel['confidence']:.2f}",
            )
        console.print(t_rel)


@app.command("resolvers")
def resolvers_cmd(
    check_health: bool = typer.Option(False, "--check-health", "-c", help="Execute live latency and health probes"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List system and public DNS resolvers with optional live health diagnostics."""
    system_res = resolver_manager.get_system_resolvers()
    all_res = list(dict.fromkeys(system_res + resolver_manager.DEFAULT_PUBLIC_RESOLVERS))

    if not check_health:
        if as_json:
            console.print_json(json.dumps({"system": system_res, "public": resolver_manager.DEFAULT_PUBLIC_RESOLVERS}, indent=2))
            return
        t = Table(title="Configured DNS Resolvers", show_header=True)
        t.add_column("Resolver Address", style="bold green")
        t.add_column("Role / Source", style="cyan")
        for r in all_res:
            role = "System Nameserver" if r in system_res else "Curated Public"
            t.add_row(r, role)
        console.print(t)
        return

    # Health check
    async def run_checks():
        tasks = [resolver_manager.check_resolver_health(r) for r in all_res]
        return await asyncio.gather(*tasks)

    health_profiles = asyncio.run(run_checks())

    if as_json:
        console.print_json(json.dumps([h.model_dump(mode="json") for h in health_profiles], indent=2))
        return

    t = Table(title="DNS Resolver Health Diagnostics", show_header=True)
    t.add_column("Resolver", style="bold white")
    t.add_column("Status", style="bold")
    t.add_column("Latency", style="cyan")
    t.add_column("IPv6", style="magenta")
    t.add_column("Error Detail", style="red")

    for h in health_profiles:
        status_str = "[green]HEALTHY[/green]" if h.is_alive else "[red]UNRESPONSIVE[/red]"
        lat_str = f"{h.latency_ms:.1f} ms" if h.is_alive else "-"
        t.add_row(h.address, status_str, lat_str, str(h.is_ipv6), h.error_message or "-")
    console.print(t)


@app.command("cname")
def cname_cmd(
    hostname: str = typer.Argument(..., help="Hostname to trace CNAME chain for"),
    max_depth: int = typer.Option(10, "--max-depth", "-d", help="Maximum redirection hops to follow"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Trace CNAME redirection hierarchy, detect loops, and resolve final canonical IPs."""
    chain = asyncio.run(cname_analyzer.trace_chain(hostname=hostname))

    if as_json:
        console.print_json(chain.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]CNAME Chain Trace:[/bold cyan] [bold yellow]{hostname}[/bold yellow]"))

    if not chain.chain:
        console.print(f"[white]{hostname}[/white] has no CNAME redirection record (direct apex or non-alias).")
        return

    t = Table(title=f"CNAME Redirection Chain ({chain.depth} Hops)", show_header=True)
    t.add_column("Hop", style="cyan")
    t.add_column("Source Hostname", style="white")
    t.add_column("Redirection Target", style="bold green")
    t.add_column("TTL", style="yellow")

    for link in chain.chain:
        t.add_row(str(link.link_order), link.source, link.target, str(link.ttl))
    console.print(t)

    if chain.has_loop:
        console.print("[bold red]WARNING: Circular CNAME reference loop detected![/bold red]")
    if chain.resolved_ips:
        console.print(f"[bold green]Final Canonical IPs:[/bold green] {', '.join(chain.resolved_ips)}")


@app.command("reverse")
def reverse_cmd(
    ip: str = typer.Argument(..., help="IPv4 or IPv6 address for reverse PTR lookup"),
    no_forward: bool = typer.Option(False, "--no-forward", help="Skip forward-confirmation lookup"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Perform scoped reverse DNS (PTR) lookup with forward-confirmed reverse DNS (FCrDNS)."""
    intel = asyncio.run(reverse_dns_analyzer.lookup(ip_str=ip, verify_forward=not no_forward))

    if as_json:
        console.print_json(intel.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Reverse DNS (PTR) Dossier:[/bold cyan] [bold yellow]{ip}[/bold yellow]"))

    t = Table(show_header=True)
    t.add_column("Parameter", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("IP Address", intel.ip_address)
    t.add_row("IP Version", f"IPv{intel.ip_version}")
    t.add_row("Reverse Pointer", intel.reverse_pointer or "-")
    t.add_row("PTR Records", ", ".join(intel.ptr_records) if intel.ptr_records else "[yellow]None (NXDOMAIN)[/yellow]")
    if intel.forward_confirmed is not None:
        fc_str = "[green]CONFIRMED (Symmetric)[/green]" if intel.forward_confirmed else "[yellow]NOT CONFIRMED (Asymmetric)[/yellow]"
        t.add_row("Forward-Confirmed (FCrDNS)", fc_str)
    t.add_row("Response Status", intel.status.value)
    t.add_row("Query Duration", f"{intel.duration_ms:.2f} ms")
    console.print(t)


@app.command("email")
def email_cmd(
    domain: str = typer.Argument(..., help="Domain to analyze email infrastructure for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Analyze mail exchangers (MX), SPF, DMARC, DKIM, and MTA-STS configurations."""
    intel = asyncio.run(email_infrastructure_analyzer.analyze(domain=domain))

    if as_json:
        console.print_json(intel.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Email Infrastructure Intelligence:[/bold cyan] [bold yellow]{domain}[/bold yellow]"))

    t_mx = Table(title="Mail Exchanger (MX) Records", show_header=True)
    t_mx.add_column("Preference", style="cyan")
    t_mx.add_column("Mail Server", style="bold green")
    t_mx.add_column("Resolved IP(s)", style="white")

    for mx in intel.mx_records:
        pref = str(mx.parsed_fields.get("preference", "-"))
        exch = mx.parsed_fields.get("exchange", mx.record_value)
        ips = ", ".join(intel.resolved_mail_ips.get(exch, [])) or "-"
        t_mx.add_row(pref, exch, ips)
    console.print(t_mx)

    t_auth = Table(title="Email Authentication & Routing Policies", show_header=True)
    t_auth.add_column("Policy Protocol", style="yellow")
    t_auth.add_column("Status", style="bold")
    t_auth.add_column("Policy Details", style="white")

    spf_st = "[green]PUBLISHED[/green]" if intel.has_spf else "[red]ABSENT[/red]"
    t_auth.add_row("SPF (Sender Policy)", spf_st, intel.spf_record or "No SPF record found")

    dmarc_st = "[green]PUBLISHED[/green]" if intel.has_dmarc else "[red]ABSENT[/red]"
    dmarc_det = f"Policy: {intel.dmarc_policy or 'none'}"
    if intel.dmarc_record:
        dmarc_det = f"{dmarc_det} | {intel.dmarc_record}"
    t_auth.add_row("DMARC (Domain-based Auth)", dmarc_st, dmarc_det)

    mta_st = "[green]PUBLISHED[/green]" if intel.has_mta_sts else "[white]NOT CONFIGURED[/white]"
    t_auth.add_row("MTA-STS (Mail Transport Security)", mta_st, intel.mta_sts_record or "-")
    console.print(t_auth)


@app.command("dnssec")
def dnssec_cmd(
    domain: str = typer.Argument(..., help="Domain to analyze DNSSEC posture for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect DNSSEC cryptographic records (DNSKEY, DS, RRSIG, NSEC) and validation state."""
    intel = asyncio.run(dnssec_analyzer.analyze(domain=domain))

    if as_json:
        console.print_json(intel.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]DNSSEC Cryptographic Posture:[/bold cyan] [bold yellow]{domain}[/bold yellow]"))

    t = Table(show_header=True)
    t.add_column("Parameter", style="cyan")
    t.add_column("Status / Observation", style="white")

    status_color = "green" if intel.has_dnssec else "yellow"
    t.add_row("DNSSEC Status", f"[{status_color}]{intel.validation_status}[/{status_color}]")
    t.add_row("DNSKEY Records Observed", str(len(intel.dnskey_records)))
    t.add_row("DS Delegation Records", str(len(intel.ds_records)))
    t.add_row("RRSIG Signatures", str(len(intel.rrsig_records)))
    t.add_row("Algorithm IDs", ", ".join(map(str, intel.algorithm_ids)) or "-")
    t.add_row("Key Tags", ", ".join(map(str, intel.key_tags)) or "-")
    console.print(t)


@app.command("caa")
def caa_cmd(
    domain: str = typer.Argument(..., help="Domain to inspect CAA policy for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Inspect Certification Authority Authorization (CAA) issuance policies."""
    intel = asyncio.run(caa_analyzer.analyze(domain=domain))

    if as_json:
        console.print_json(intel.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]CAA Certificate Policy Inspection:[/bold cyan] [bold yellow]{domain}[/bold yellow]"))

    if not intel.has_caa:
        console.print("[yellow]No CAA records configured; any public CA may issue certificates.[/yellow]")
        return

    t = Table(title="Published CAA Records", show_header=True)
    t.add_column("Tag", style="bold yellow")
    t.add_column("Value / Restriction", style="bold green")
    t.add_column("Flags", style="cyan")

    for r in intel.caa_records:
        t.add_row(
            str(r.parsed_fields.get("tag", "-")),
            str(r.parsed_fields.get("value", r.record_value)),
            str(r.parsed_fields.get("flags", 0)),
        )
    console.print(t)


@app.command("compare")
def compare_cmd(
    domain: str = typer.Argument(..., help="Domain to compare across resolvers"),
    record_type: str = typer.Option("A", "--type", "-t", help="Record type to compare (default: A)"),
    resolvers: Optional[str] = typer.Option(None, "--resolvers", "-r", help="Comma-separated resolver IPs"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Compare DNS responses and TTLs across multiple resolvers to detect propagation discrepancies."""
    rtype = DNSRecordType.from_str(record_type)
    res_list = [r.strip() for r in resolvers.split(",") if r.strip()] if resolvers else None

    comp = asyncio.run(
        resolver_manager.compare_resolvers(target=domain, record_type=rtype, resolvers=res_list)
    )

    if as_json:
        console.print_json(comp.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Multi-Resolver Comparison:[/bold cyan] [bold yellow]{domain} ({rtype.value})[/bold yellow]"))

    t = Table(title="Resolver Answer Matrix", show_header=True)
    t.add_column("Resolver IP", style="cyan")
    t.add_column("Answers Returned", style="bold green")
    t.add_column("TTL", style="yellow")

    for r_ip, answers in comp.resolver_answers.items():
        ans_str = ", ".join(answers) if answers else "[italic]None / NXDOMAIN[/italic]"
        ttl_val = str(comp.resolver_ttls.get(r_ip, "-"))
        t.add_row(r_ip, ans_str, ttl_val)
    console.print(t)

    if comp.has_discrepancy:
        console.print("[bold red]Discrepancy Detected:[/bold red] Resolver answers vary across endpoints.")
        for d in comp.discrepancy_details:
            console.print(f"• {d}")
    else:
        console.print("[green]Consensus Verified:[/green] All responsive resolvers returned identical answers.")


@app.command("cache")
def cache_cmd(
    clear: bool = typer.Option(False, "--clear", "-c", help="Clear all entries from in-memory DNS cache"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Display in-memory DNS cache statistics or invalidate cached entries."""
    if clear:
        cleared = dns_cache.invalidate()
        console.print(f"[bold green]Cleared {cleared} entries from DNS cache.[/bold green]")
        return

    stats = dns_cache.get_stats()
    if as_json:
        console.print_json(json.dumps(stats, indent=2))
        return

    t = Table(title="DNS Cache Statistics", show_header=True)
    t.add_column("Metric", style="cyan")
    t.add_column("Value", style="green")

    for k, v in stats.items():
        t.add_row(k.replace("_", " ").title(), str(v))
    console.print(t)


# ============================================================================
# STAGE 13 COMMANDS: ADVANCED RESOLUTION, VALIDATION & BULK OPERATIONS
# ============================================================================

@app.command("resolve")
def resolve_cmd(
    hostname: str = typer.Argument(..., help="Hostname to resolve and validate (e.g. api.example.com)"),
    types: Optional[str] = typer.Option(None, "--types", "-t", help="Comma-separated record types (default: A,AAAA,CNAME,MX,NS,TXT)"),
    resolvers: Optional[str] = typer.Option(None, "--resolvers", "-r", help="Comma-separated resolver IPs"),
    policy: str = typer.Option("SYSTEM_DEFAULT", "--policy", "-p", help="Resolver policy (SYSTEM_DEFAULT, LOWEST_LATENCY, HEALTH_AWARE, ROUND_ROBIN)"),
    timeout: float = typer.Option(3.0, "--timeout", help="Query timeout in seconds"),
    retries: int = typer.Option(2, "--retries", help="Query retries on transient failure"),
    follow_cnames: bool = typer.Option(True, "--follow-cnames/--no-follow-cnames", help="Recursively trace CNAME chains"),
    check_wildcards: bool = typer.Option(True, "--wildcard-check/--no-wildcard-check", help="Detect and suppress wildcard answers"),
    scope: Optional[str] = typer.Option(None, "--scope", help="Comma-separated authorized root domains"),
    project_id: Optional[str] = typer.Option(None, "--project-id", help="Active project ID for Stage 7 pipeline ingestion"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Resolve and thoroughly validate a hostname with IPv4/IPv6 classification and confidence scoring."""
    from reconx.core.dns.coordinator import dns_coordinator
    from reconx.core.dns.models import ResolverSelectionPolicy

    r_types = None
    if types:
        r_types = []
        for t in types.split(","):
            tc = t.strip().upper()
            if tc:
                try:
                    r_types.append(DNSRecordType.from_str(tc))
                except ValueError:
                    pass

    res_list = [r.strip() for r in resolvers.split(",") if r.strip()] if resolvers else None
    roots = [s.strip() for s in scope.split(",") if s.strip()] if scope else None

    pol_enum = ResolverSelectionPolicy.SYSTEM_DEFAULT
    try:
        pol_enum = ResolverSelectionPolicy(policy.upper())
    except ValueError:
        console.print(f"[yellow]Unknown policy '{policy}', defaulting to SYSTEM_DEFAULT[/yellow]")

    res = asyncio.run(
        dns_coordinator.resolve_hostname(
            hostname=hostname,
            record_types=r_types,
            resolvers=res_list,
            policy=pol_enum,
            timeout=timeout,
            retries=retries,
            follow_cnames=follow_cnames,
            check_wildcard=check_wildcards,
            authorized_roots=roots,
            project_id=project_id,
        )
    )

    if as_json:
        console.print_json(res.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]DNS Resolution & Validation Report:[/bold cyan] [bold yellow]{hostname}[/bold yellow]"))

    # Summary table
    t = Table(title="Resolution Telemetry", show_header=True)
    t.add_column("Property", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("Canonical Hostname", res.hostname_info.normalized)
    t.add_row("Punycode (IDN)", res.hostname_info.punycode)
    t.add_row("Overall Status", res.overall_status.value)
    if res.ip_validation:
        t.add_row("Dual-Stack State", res.ip_validation.state.value)
        t.add_row("IPv4 Addresses", ", ".join(res.ip_validation.ipv4_addresses) or "None")
        t.add_row("IPv6 Addresses", ", ".join(res.ip_validation.ipv6_addresses) or "None")
    t.add_row("Confidence Score", f"{res.confidence.score:.2f} / 1.00")
    t.add_row("Confidence Reasons", "; ".join(res.confidence.reasons))
    t.add_row("Wildcard Suppressed", str(res.is_wildcard_suppressed))
    t.add_row("Resolvers Used", ", ".join(res.resolvers_used))
    t.add_row("Duration", f"{res.duration_ms:.2f} ms")
    console.print(t)

    # CNAME details if present
    if res.cname_chain and res.cname_chain.chain:
        ct = Table(title="CNAME Chain Links", show_header=True)
        ct.add_column("Hop", style="cyan")
        ct.add_column("Source", style="white")
        ct.add_column("Target", style="yellow")
        ct.add_column("TTL", style="green")
        for link in res.cname_chain.chain:
            ct.add_row(str(link.link_order), link.source, link.target, str(link.ttl))
        console.print(ct)


@app.command("bulk")
def bulk_cmd(
    targets: Optional[str] = typer.Option(None, "--targets", "-t", help="Comma-separated target hostnames"),
    file_path: Optional[str] = typer.Option(None, "--file", "-f", help="File containing target hostnames (one per line)"),
    resolvers: Optional[str] = typer.Option(None, "--resolvers", "-r", help="Comma-separated resolver IPs"),
    policy: str = typer.Option("ROUND_ROBIN", "--policy", "-p", help="Resolver policy (SYSTEM_DEFAULT, ROUND_ROBIN, LOWEST_LATENCY)"),
    concurrency: int = typer.Option(20, "--concurrency", "-c", help="Concurrent resolution workers (1-100)"),
    rate_limit: float = typer.Option(50.0, "--rate-limit", help="Max queries per second"),
    timeout: float = typer.Option(3.0, "--timeout", help="Timeout per query in seconds"),
    retries: int = typer.Option(2, "--retries", help="Max retries for transient failures"),
    scope: Optional[str] = typer.Option(None, "--scope", help="Comma-separated authorized root domains"),
    project_id: Optional[str] = typer.Option(None, "--project-id", help="Active project ID"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Execute bounded, rate-controlled bulk resolution across a list or file of hostnames."""
    from reconx.core.dns.coordinator import dns_coordinator
    from reconx.core.dns.models import BulkResolutionConfig, ResolverSelectionPolicy

    host_list: list[str] = []
    if targets:
        host_list.extend([t.strip() for t in targets.split(",") if t.strip()])
    if file_path:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    c = line.strip()
                    if c and not c.startswith("#"):
                        host_list.append(c)
        except Exception as e:
            console.print(f"[bold red]Error reading file {file_path}:[/bold red] {e}")
            raise typer.Exit(code=1)

    if not host_list:
        console.print("[bold red]Error:[/bold red] No targets provided. Specify --targets or --file.")
        raise typer.Exit(code=1)

    res_list = [r.strip() for r in resolvers.split(",") if r.strip()] if resolvers else None
    roots = [s.strip() for s in scope.split(",") if s.strip()] if scope else None

    pol_enum = ResolverSelectionPolicy.ROUND_ROBIN
    try:
        pol_enum = ResolverSelectionPolicy(policy.upper())
    except ValueError:
        pass

    cfg = BulkResolutionConfig(
        targets=host_list,
        resolvers=res_list or [],
        policy=pol_enum,
        concurrency=concurrency,
        rate_limit_qps=rate_limit,
        timeout=timeout,
        retries=retries,
        authorized_roots=roots or [],
        project_id=project_id,
    )

    console.print(f"[bold cyan]Starting bulk DNS resolution for {len(host_list)} targets...[/bold cyan]")
    results, summary = asyncio.run(dns_coordinator.bulk_resolve(cfg))

    if as_json:
        console.print_json(summary.model_dump_json(indent=2))
        return

    st = Table(title=f"Bulk Resolution Job Summary [{summary.job_id}]", show_header=True)
    st.add_column("Metric", style="cyan")
    st.add_column("Count", style="green")

    st.add_row("Total Targets", str(summary.total_targets))
    st.add_row("Completed Targets", str(summary.completed_targets))
    st.add_row("Successful (NOERROR/NODATA)", str(summary.successful_targets))
    st.add_row("Failed (Errors/Timeouts)", str(summary.failed_targets))
    st.add_row("Dual-Stack Verified", str(summary.dual_stack_count))
    st.add_row("IPv4-Only Verified", str(summary.ipv4_only_count))
    st.add_row("IPv6-Only Verified", str(summary.ipv6_only_count))
    st.add_row("NXDOMAIN (Non-existent)", str(summary.nxdomain_count))
    st.add_row("Wildcard Suppressed", str(summary.wildcard_suppressed_count))
    st.add_row("Elapsed Time", f"{summary.duration_seconds:.2f} seconds")
    console.print(st)


@app.command("changes")
def changes_cmd(
    hostname: str = typer.Argument(..., help="Hostname to inspect for historical changes"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Detect DNS mutations, additions, removals, and TTL changes compared to prior observations."""
    from reconx.core.dns.coordinator import dns_coordinator

    # Run resolution to get current and compare with history
    res = asyncio.run(dns_coordinator.resolve_hostname(hostname=hostname))
    current_recs = []
    for resp in res.responses.values():
        current_recs.extend(resp.records)

    diff = asyncio.run(dns_coordinator.detect_changes_for_target(hostname, current_recs))

    if as_json:
        console.print_json(diff.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]DNS Change Detection Report:[/bold cyan] [bold yellow]{hostname}[/bold yellow]"))

    if not diff.has_changes and not diff.new_records and not diff.removed_records:
        console.print("[green]No DNS changes detected compared to historical baseline.[/green]")
        return

    dt = Table(title="Detected DNS Changes", show_header=True)
    dt.add_column("Change Type", style="cyan")
    dt.add_column("Details", style="yellow")

    for r in diff.new_records:
        dt.add_row("[green]New Record[/green]", f"{r.record_type.value}: {r.record_value}")
    for r in diff.removed_records:
        dt.add_row("[red]Removed Record[/red]", f"{r.record_type.value}: {r.record_value}")
    for m in diff.modified_records:
        dt.add_row("[yellow]Modified Type[/yellow]", f"{m.get('record_type')}: {m.get('previous_values')} -> {m.get('current_values')}")
    for t in diff.ttl_changes:
        dt.add_row("[blue]TTL Change[/blue]", f"{t.get('record_type')} {t.get('value')}: {t.get('old_ttl')}s -> {t.get('new_ttl')}s")
    for rc in diff.rcode_changes:
        dt.add_row("[magenta]RCODE Change[/magenta]", f"{rc.get('record_type')}: {rc.get('old_rcode')} -> {rc.get('new_rcode')}")

    console.print(dt)

