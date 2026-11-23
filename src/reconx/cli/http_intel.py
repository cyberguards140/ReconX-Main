"""
ReconX Stage 24 — HTTP Intelligence, Advanced Web Response Analysis & Web Technology Discovery CLI Commands.
Provides command-line interfaces for HTTP/HTTPS probing, header inspection, cookie metadata,
redirect chain tracking, content classification, technology fingerprinting, response comparison, and export.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.http.models import HttpMethod, HttpRequestConfig
from reconx.core.http.service import http_intelligence_service

app = typer.Typer(
    name="http",
    help="HTTP intelligence, advanced web response analysis & web technology discovery",
    no_args_is_help=True,
)
console = Console()


@app.command("probe")
def probe_cmd(
    target: str = typer.Argument(..., help="Target URL, domain, or hostname"),
    method: str = typer.Option("GET", "-m", "--method", help="HTTP method (GET or HEAD)"),
    user_agent: Optional[str] = typer.Option(None, "-u", "--user-agent", help="Custom User-Agent"),
    timeout: float = typer.Option(15.0, "-t", "--timeout", help="Total request timeout in seconds"),
    no_redirects: bool = typer.Option(False, "--no-redirects", help="Do not follow HTTP redirects"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Authorize RFC 1918 / loopback targets"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Deeply inspect authorized web origin, headers, cookies, redirects, and technologies."""
    meth_enum = HttpMethod.HEAD if method.upper() == "HEAD" else HttpMethod.GET
    cfg = HttpRequestConfig(
        method=meth_enum,
        total_timeout=timeout,
        read_timeout=timeout,
        follow_redirects=not no_redirects,
        allow_private=allow_private,
    )
    if user_agent:
        cfg.user_agent = user_agent

    obs = http_intelligence_service.inspect_url(target, config=cfg)

    if json_out:
        print(obs.model_dump_json(indent=2))
        return

    if obs.is_error:
        console.print(f"[bold red]✗ Probe Failed for {target}:[/bold red] {obs.error_message}")
        console.print(f"[dim]Category: {obs.response_category.value}[/dim]")
        return

    table = Table(title=f"HTTP Intelligence: {obs.target} ({obs.status_code} {obs.reason_phrase})", border_style="cyan")
    table.add_column("Property", style="bold cyan")
    table.add_column("Observed Value", style="white")

    table.add_row("Requested URL", obs.requested_url)
    table.add_row("Final URL", obs.final_url)
    table.add_row("HTTP Status", f"{obs.status_code} ({obs.status_class.value})")
    table.add_row("Response Category", obs.response_category.value)
    table.add_row("Content Type", f"{obs.content_type_declared or 'N/A'} (Detected: {obs.content_type_detected.value})")
    table.add_row("Response Size", f"{obs.size_bytes} bytes")
    table.add_row("Duration", f"{obs.duration_ms} ms")
    table.add_row("Server Header", obs.headers.get("server", "N/A"))
    if obs.body_metadata and obs.body_metadata.title:
        table.add_row("HTML Page Title", obs.body_metadata.title)
    if obs.body_metadata and obs.body_metadata.meta_generator:
        table.add_row("Meta Generator", obs.body_metadata.meta_generator)
    if obs.fingerprint:
        table.add_row("Fingerprint ID", obs.fingerprint.fingerprint_id)

    console.print(table)

    # Technologies
    if obs.technologies:
        tech_table = Table(title=f"Technologies Detected ({len(obs.technologies)})", border_style="green")
        tech_table.add_column("Technology", style="bold green")
        tech_table.add_column("Category", style="magenta")
        tech_table.add_column("Confidence", style="yellow")
        tech_table.add_column("Evidence Source", style="dim")
        tech_table.add_column("Matched Pattern", style="dim white")

        for t in obs.technologies:
            tech_table.add_row(
                t.technology_name,
                t.category.value,
                f"{int(t.confidence * 100)}%",
                t.evidence_source,
                t.matched_pattern,
            )
        console.print(tech_table)


@app.command("headers")
def headers_cmd(
    target: str = typer.Argument(..., help="Target URL or domain"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Inspect and analyze HTTP response headers and security posture."""
    obs = http_intelligence_service.inspect_url(target)
    if json_out:
        print(json.dumps(obs.headers, indent=2))
        return

    table = Table(title=f"Response Headers: {obs.target} ({obs.status_code})", border_style="cyan")
    table.add_column("Header", style="bold cyan")
    table.add_column("Value", style="white")
    table.add_column("Type", style="magenta")

    for h in obs.header_observations:
        kind = "[bold green]Security[/bold green]" if h.is_security_header else ("[dim]Custom[/dim]" if h.is_custom else "Standard")
        table.add_row(h.original_name, h.value, kind)

    console.print(table)


@app.command("cookies")
def cookies_cmd(
    target: str = typer.Argument(..., help="Target URL or domain"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Inspect Set-Cookie response attributes with default sensitive value redaction."""
    obs = http_intelligence_service.inspect_url(target)
    if json_out:
        print(json.dumps([c.model_dump(mode="json") for c in obs.cookies], indent=2))
        return

    if not obs.cookies:
        console.print(f"[yellow]No Set-Cookie headers observed for {target}[/yellow]")
        return

    table = Table(title=f"Cookie Metadata: {obs.target} ({len(obs.cookies)} cookies)", border_style="cyan")
    table.add_column("Name", style="bold cyan")
    table.add_column("Domain", style="white")
    table.add_column("Path", style="dim")
    table.add_column("Secure", style="green")
    table.add_column("HttpOnly", style="green")
    table.add_column("SameSite", style="yellow")
    table.add_column("Value (Masked)", style="dim red")

    for c in obs.cookies:
        table.add_row(
            c.name,
            c.domain or "[Host-Only]",
            c.path or "/",
            "✓" if c.secure else "✗",
            "✓" if c.http_only else "✗",
            c.same_site or "None",
            c.raw_value_masked,
        )
    console.print(table)


@app.command("redirects")
def redirects_cmd(
    target: str = typer.Argument(..., help="Target URL or domain"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Trace and validate HTTP redirect chains and scheme transitions."""
    obs = http_intelligence_service.inspect_url(target)
    chain = obs.redirect_chain

    if json_out:
        print(chain.model_dump_json(indent=2))
        return

    console.print(f"[bold cyan]Initial URL:[/bold cyan] {chain.initial_url}")
    console.print(f"[bold cyan]Final URL:[/bold cyan]   {chain.final_url}")
    console.print(f"[bold]Total Hops:[/bold] {chain.hop_count} | [bold]Transition:[/bold] {chain.scheme_transition}")

    if not chain.hops:
        console.print("[dim]No redirects observed (direct response).[/dim]")
        return

    table = Table(title=f"Redirect Sequence ({len(chain.hops)} hops)", border_style="cyan")
    table.add_column("Hop #", style="bold cyan")
    table.add_column("From URL", style="dim")
    table.add_column("Status", style="yellow")
    table.add_column("Location Destination", style="white")
    table.add_column("Type", style="magenta")
    table.add_column("Scope Safe", style="green")

    for h in chain.hops:
        table.add_row(
            str(h.hop_index),
            h.from_url,
            str(h.status_code),
            h.to_url,
            h.redirect_type,
            "✓ Safe" if h.is_scope_valid else f"✗ Blocked ({h.blocked_reason})",
        )
    console.print(table)


@app.command("tech")
def tech_cmd(
    target: str = typer.Argument(..., help="Target URL or domain"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Identify web servers, reverse proxies, frameworks, and CMS components."""
    obs = http_intelligence_service.inspect_url(target)
    if json_out:
        print(json.dumps([t.model_dump(mode="json") for t in obs.technologies], indent=2))
        return

    if not obs.technologies:
        console.print(f"[yellow]No specific technologies fingerprinted for {target}[/yellow]")
        return

    table = Table(title=f"Web Technologies: {obs.target} ({len(obs.technologies)})", border_style="green")
    table.add_column("Technology", style="bold green")
    table.add_column("Category", style="magenta")
    table.add_column("Confidence", style="yellow")
    table.add_column("Evidence", style="dim")
    table.add_column("Matched Rule", style="white")

    for t in obs.technologies:
        table.add_row(
            t.technology_name,
            t.category.value,
            f"{int(t.confidence * 100)}%",
            t.evidence_source,
            t.matched_pattern,
        )
    console.print(table)


@app.command("compare")
def compare_cmd(
    target_a: str = typer.Argument(..., help="First target URL"),
    target_b: str = typer.Argument(..., help="Second target URL"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON comparison"),
):
    """Compare two HTTP responses across hosts, schemes, or ports for similarity."""
    obs_a = http_intelligence_service.inspect_url(target_a)
    obs_b = http_intelligence_service.inspect_url(target_b)

    comp = http_intelligence_service.compare_observations(obs_a, obs_b)
    if json_out:
        print(comp.model_dump_json(indent=2))
        return

    table = Table(title=f"Response Comparison: {obs_a.target} vs {obs_b.target}", border_style="cyan")
    table.add_column("Metric", style="bold cyan")
    table.add_column("Result", style="white")

    table.add_row("Exact Match", "YES" if comp.is_exact_match else "NO")
    table.add_row("Similar Structure", "YES" if comp.is_similar else "NO")
    table.add_row("Similarity Score", f"{int(comp.similarity_score * 100)}%")
    table.add_row("Status Codes", f"{obs_a.status_code} vs {obs_b.status_code}")
    table.add_row("Content Types", f"{obs_a.content_type_declared} vs {obs_b.content_type_declared}")
    table.add_row("Body Delta", f"{comp.body_delta_bytes} bytes")
    table.add_row("Shared Technologies", ", ".join(comp.shared_technologies) or "None")

    console.print(table)


@app.command("export")
def export_cmd(
    target: str = typer.Argument(..., help="Target URL or domain"),
    format_type: str = typer.Option("json", "-f", "--format", help="Export format: json, jsonl, csv, markdown"),
    output_file: Optional[Path] = typer.Option(None, "-o", "--out", help="Write export to file"),
):
    """Export HTTP intelligence observations to structured files."""
    obs = http_intelligence_service.inspect_url(target)
    exported = http_intelligence_service.export_observations([obs], format_type=format_type)

    if output_file:
        output_file.write_text(exported, encoding="utf-8")
        console.print(f"[bold green]✓ Dossier written to {output_file}[/bold green]")
    else:
        print(exported)
