"""
ReconX Stage 15 — Cloud & Hosting Infrastructure CLI Subsystem.
Commands for provider catalog inspection, multi-role cloud classification,
official IP dataset management, and infrastructure drift tracking.
"""

from __future__ import annotations

import asyncio
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.cloud.models import (
    CloudProviderCategory,
    CloudQueryConfig,
)
from reconx.core.cloud.service import cloud_service

app = typer.Typer(
    name="cloud",
    help="Cloud assets, hosting providers, CDN platforms & infrastructure intelligence",
    no_args_is_help=True,
)
datasets_app = typer.Typer(
    name="datasets",
    help="Official cloud provider IP range dataset management",
    no_args_is_help=True,
)
app.add_typer(datasets_app, name="datasets")

console = Console()


@app.command("providers")
def list_providers_cmd(
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category (cloud, hosting, cdn, app)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List recognized cloud, hosting, CDN, and application platform providers."""
    cat_filter = None
    if category:
        c_upper = category.upper()
        if "CLOUD" in c_upper:
            cat_filter = CloudProviderCategory.CLOUD_INFRASTRUCTURE
        elif "HOST" in c_upper:
            cat_filter = CloudProviderCategory.HOSTING_PLATFORM
        elif "CDN" in c_upper or "EDGE" in c_upper:
            cat_filter = CloudProviderCategory.CDN_EDGE
        elif "APP" in c_upper:
            cat_filter = CloudProviderCategory.APPLICATION_PLATFORM

    provs = cloud_service.list_providers(category=cat_filter)

    if as_json:
        import json
        console.print_json(json.dumps([p.model_dump() for p in provs], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Recognized Infrastructure & Cloud Providers ({len(provs)})[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("Provider ID", style="cyan")
    t.add_column("Official Name", style="bold green")
    t.add_column("Category", style="yellow")
    t.add_column("Associated ASNs", style="magenta")
    t.add_column("Official Website", style="blue")

    for p in provs:
        asns_str = ", ".join(f"AS{a}" for a in p.asn_list) if p.asn_list else "None"
        t.add_row(p.provider_id, p.name, p.category.value, asns_str, p.website)

    console.print(t)


@app.command("classify")
def classify_target_cmd(
    target: str = typer.Argument(..., help="Domain name or IP address to classify (e.g. example.com or 1.1.1.1)"),
    ips: Optional[str] = typer.Option(None, "--ips", help="Comma-separated known IP addresses"),
    cnames: Optional[str] = typer.Option(None, "--cnames", help="Comma-separated known CNAME targets"),
    asns: Optional[str] = typer.Option(None, "--asns", help="Comma-separated known ASNs"),
    no_datasets: bool = typer.Option(False, "--no-datasets", help="Skip official cloud IP range matching"),
    no_patterns: bool = typer.Option(False, "--no-patterns", help="Skip DNS/CNAME pattern matching"),
    project_id: Optional[str] = typer.Option(None, "--project-id", help="Active project ID for Stage 7 persistence"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Classify cloud hosting, CDN fronting, and service categories for a domain or IP."""
    cfg = CloudQueryConfig(
        enable_datasets=not no_datasets,
        enable_patterns=not no_patterns,
        project_id=project_id,
    )

    ip_list = [x.strip() for x in ips.split(",") if x.strip()] if ips else None
    cname_list = [x.strip() for x in cnames.split(",") if x.strip()] if cnames else None
    asn_list = [int(x.strip()) for x in asns.split(",") if x.strip().isdigit()] if asns else None

    res = asyncio.run(cloud_service.classify_target(
        target=target,
        config=cfg,
        ips=ip_list,
        cnames=cname_list,
        asns=asn_list,
    ))

    if as_json:
        console.print_json(res.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Cloud Infrastructure Classification:[/bold cyan] [bold yellow]{res.target}[/bold yellow]"))

    t = Table(title="Attribution & Telemetry", show_header=True)
    t.add_column("Property", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("Target Identifier", res.target)
    t.add_row("Target Type", res.target_type.upper())
    t.add_row("Primary Provider", f"{res.provider_name} ({res.primary_provider or 'none'})")
    t.add_row("Provider Category", res.provider_category.value)
    if res.detected_providers:
        t.add_row("Detected Providers", ", ".join(res.detected_providers))
    if res.service_categories:
        t.add_row("Service Categories", ", ".join(s.value for s in res.service_categories))
    if res.infrastructure_roles:
        t.add_row("Infrastructure Roles", ", ".join(r.value for r in res.infrastructure_roles))

    t.add_row("Confidence Band", res.confidence_band.value)
    t.add_row("Confidence Score", f"{res.confidence_score:.2f} / 1.00")
    t.add_row("Confidence Explanation", res.confidence_explanation)
    t.add_row("Duration", f"{res.duration_ms:.2f} ms")
    console.print(t)

    # Supporting Evidence Table
    if res.supporting_evidence:
        et = Table(title=f"Supporting Evidence ({len(res.supporting_evidence)})", show_header=True)
        et.add_column("Type", style="cyan")
        et.add_column("Indicator", style="yellow")
        et.add_column("Provider", style="green")
        et.add_column("Weight", style="magenta")
        et.add_column("Details", style="white")

        for ev in res.supporting_evidence:
            et.add_row(ev.evidence_type.value, ev.indicator, ev.provider_id, f"{ev.weight:.2f}", ev.details or "")
        console.print(et)

    # Attribution Disclaimer Panel
    console.print(Panel(f"[bold red]Attribution Boundary:[/bold red] {res.attribution_disclaimer}", style="italic"))


# ---------------------------------------------------------------------------
# Dataset Management Commands
# ---------------------------------------------------------------------------

@datasets_app.command("list")
def list_datasets_cmd(
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """List loaded official cloud provider IP range datasets."""
    dsets = cloud_service.list_datasets()
    if as_json:
        import json
        console.print_json(json.dumps([d.model_dump() for d in dsets], default=str, indent=2))
        return

    console.print(Panel(f"[bold cyan]Active Cloud IP Range Datasets ({len(dsets)})[/bold cyan]"))
    t = Table(show_header=True)
    t.add_column("Dataset ID", style="cyan")
    t.add_column("Provider", style="green")
    t.add_column("Version", style="yellow")
    t.add_column("Total Prefixes", style="magenta")
    t.add_column("IPv4 / IPv6", style="blue")
    t.add_column("SHA-256 Checksum", style="dim")

    for d in dsets:
        t.add_row(
            d.dataset_id,
            d.provider_id.upper(),
            d.version,
            f"{d.record_count:,}",
            f"{d.ipv4_count} / {d.ipv6_count}",
            f"{d.checksum_sha256[:12]}...",
        )
    console.print(t)


@datasets_app.command("status")
def dataset_status_cmd(
    provider_id: str = typer.Argument(..., help="Provider ID (e.g. aws, cloudflare, gcp, azure)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Display status and metadata for a provider IP dataset."""
    meta = cloud_service.get_dataset_status(provider_id)
    if not meta:
        console.print(f"[bold red]Error:[/bold red] No dataset metadata found for provider '{provider_id}'")
        raise typer.Exit(code=1)

    if as_json:
        console.print_json(meta.model_dump_json(indent=2))
        return

    console.print(Panel(f"[bold cyan]Dataset Metadata:[/bold cyan] [bold yellow]{provider_id.upper()}[/bold yellow]"))
    t = Table(show_header=True)
    t.add_column("Field", style="cyan")
    t.add_column("Value", style="green")

    t.add_row("Dataset ID", meta.dataset_id)
    t.add_row("Provider ID", meta.provider_id)
    t.add_row("Source URL", meta.source_url)
    t.add_row("Version", meta.version)
    t.add_row("Record Count", str(meta.record_count))
    t.add_row("IPv4 Prefixes", str(meta.ipv4_count))
    t.add_row("IPv6 Prefixes", str(meta.ipv6_count))
    t.add_row("File Size", f"{meta.file_size_bytes:,} bytes")
    t.add_row("SHA-256 Checksum", meta.checksum_sha256)
    t.add_row("Publication Date", meta.publication_date or "Unknown")
    t.add_row("Last Parsed", meta.parsed_at.isoformat())
    console.print(t)


@datasets_app.command("update")
def update_dataset_cmd(
    provider_id: str = typer.Argument(..., help="Provider ID to update (e.g. aws, cloudflare)"),
    url: Optional[str] = typer.Option(None, "--url", help="Custom official published range URL"),
):
    """Fetch, validate, and update IP prefix ranges for a provider."""
    console.print(f"[cyan]Fetching and verifying dataset for provider:[/cyan] [bold yellow]{provider_id}[/bold yellow]...")
    try:
        meta = asyncio.run(cloud_service.update_dataset(provider_id, custom_url=url))
        console.print(f"[bold green]Success![/bold green] Updated dataset to version [bold yellow]{meta.version}[/bold yellow] ({meta.record_count} prefixes)")
    except Exception as e:
        console.print(f"[bold red]Update Failed:[/bold red] {e}")
        raise typer.Exit(code=1)


@datasets_app.command("compare")
def compare_dataset_cmd(
    provider_id: str = typer.Argument(..., help="Provider ID to compare"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Compare active dataset against previous version for prefix additions or removals."""
    diff = cloud_service.compare_datasets(provider_id)
    if as_json:
        import json
        console.print_json(json.dumps(diff, indent=2))
        return

    console.print(Panel(f"[bold cyan]Dataset Version Comparison:[/bold cyan] [bold yellow]{provider_id.upper()}[/bold yellow]"))
    console.print(f"Status: [bold green]{diff.get('status')}[/bold green]")
    console.print(f"Added Prefixes: [green]{diff.get('added_count', 0)}[/green]")
    console.print(f"Removed Prefixes: [red]{diff.get('removed_count', 0)}[/red]")


@app.command("history")
def target_history_cmd(
    target: str = typer.Argument(..., help="Target domain or IP to view history for"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Display historical infrastructure and hosting drift timeline for an asset."""
    hist = cloud_service.get_target_history(target)
    if as_json:
        import json
        console.print_json(json.dumps(hist, default=str, indent=2))
        return

    if not hist:
        console.print(f"[yellow]No historical snapshots recorded for target:[/yellow] {target}")
        return

    console.print(Panel(f"[bold cyan]Infrastructure Drift Timeline ({len(hist)} snapshots):[/bold cyan] [bold yellow]{target}[/bold yellow]"))
    t = Table(show_header=True)
    t.add_column("Timestamp", style="cyan")
    t.add_column("Primary Provider", style="green")
    t.add_column("Category", style="yellow")
    t.add_column("Services", style="magenta")
    t.add_column("CDN Fronting", style="blue")

    for s in hist:
        t.add_row(
            str(s.get("timestamp")),
            s.get("provider_name") or "Unknown",
            str(s.get("category")),
            ", ".join(s.get("service_categories", [])),
            "YES" if s.get("has_cdn") else "NO",
        )
    console.print(t)
