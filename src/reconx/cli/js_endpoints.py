"""ReconX Stage 33 — JavaScript Endpoint & Reference Extraction CLI.

Provides command-line commands to extract API routes, recognize HTTP clients,
extract query/path parameters, discover GraphQL/WebSockets, and export intelligence.
"""

from __future__ import annotations

import asyncio
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table

from reconx.core.js_endpoints.models import JsExtractionConfig
from reconx.core.js_endpoints.service import js_endpoint_service

app = typer.Typer(help="JavaScript Endpoint & Reference Extraction Intelligence (Stage 33)")
console = Console()


@app.command("profiles")
def list_profiles():
    """List available operational endpoint extraction configuration profiles."""
    profiles = js_endpoint_service.get_profiles()
    table = Table(title="JavaScript Endpoint Extraction Profiles (Stage 33)", border_style="cyan")
    table.add_column("Profile Key", style="bold cyan", no_wrap=True)
    table.add_column("Constants", style="magenta", justify="center")
    table.add_column("Fetch/XHR", style="blue", justify="center")
    table.add_column("Axios", style="yellow", justify="center")
    table.add_column("GraphQL", style="green", justify="center")
    table.add_column("WebSockets", style="red", justify="center")
    table.add_column("Params", style="cyan", justify="center")
    table.add_column("Hosts", style="white", justify="center")

    for k, v in profiles.items():
        table.add_row(
            k,
            "✓" if v.get("enable_constant_propagation", False) else "✗",
            "✓" if v.get("include_fetch_xhr", False) else "✗",
            "✓" if v.get("include_axios_clients", False) else "✗",
            "✓" if v.get("include_graphql", False) else "✗",
            "✓" if v.get("include_websockets", False) else "✗",
            "✓" if v.get("include_parameters", False) else "✗",
            "✓" if v.get("include_hosts", False) else "✗",
        )
    console.print(table)


@app.command("extract")
def extract_endpoints(
    target: str = typer.Argument(..., help="Seed URL, domain, or script target"),
    profile: str = typer.Option("comprehensive_endpoint_extraction", "--profile", "-p", help="Profile preset"),
    max_scripts: int = typer.Option(500, "--max-scripts", "-m", help="Maximum scripts to analyze"),
    constant_propagation: bool = typer.Option(True, "--constant-propagation/--no-constant-propagation", help="Resolve constants"),
    fetch_xhr: bool = typer.Option(True, "--fetch-xhr/--no-fetch-xhr", help="Inspect fetch and XMLHttpRequest calls"),
    axios_clients: bool = typer.Option(True, "--axios/--no-axios", help="Inspect Axios, jQuery, Angular HTTP clients"),
    graphql: bool = typer.Option(True, "--graphql/--no-graphql", help="Discover GraphQL operations and endpoints"),
    websockets: bool = typer.Option(True, "--websockets/--no-websockets", help="Discover WebSockets and EventSource"),
    parameters: bool = typer.Option(True, "--parameters/--no-parameters", help="Extract query and path parameter names"),
    hosts: bool = typer.Option(True, "--hosts/--no-hosts", help="Extract external hostnames and SaaS domains"),
    historical: bool = typer.Option(True, "--historical/--no-historical", help="Compare with historical archive URLs"),
    allow_private: bool = typer.Option(False, "--allow-private-ips", help="Allow private/loopback IP scanning"),
):
    """Execute AST-based JavaScript endpoint and reference extraction."""
    console.print(f"[bold blue]Starting JS Endpoint Extraction on:[/] [cyan]{target}[/] (Profile: [yellow]{profile}[/])")

    config = JsExtractionConfig(
        target=target,
        profile=profile,
        max_scripts=max_scripts,
        enable_constant_propagation=constant_propagation,
        include_fetch_xhr=fetch_xhr,
        include_axios_clients=axios_clients,
        include_graphql=graphql,
        include_websockets=websockets,
        include_parameters=parameters,
        include_hosts=hosts,
        include_historical=historical,
        allow_private_ips=allow_private,
    )

    try:
        session = asyncio.run(js_endpoint_service.extract_endpoints(config))
    except Exception as e:
        console.print(f"[bold red]Extraction failed:[/] {e}")
        raise typer.Exit(code=1)

    console.print(f"\n[bold green]✓ Endpoint Extraction Completed![/] Session ID: [bold white on blue] {session.session_id} [/]")
    console.print(
        f"  Total Endpoints: [bold cyan]{session.total_endpoints}[/] "
        f"([green]Resolved: {session.resolved_endpoints}[/], "
        f"[yellow]Partial: {session.partially_resolved_endpoints}[/], "
        f"[red]Unresolved: {session.unresolved_endpoints}[/])"
    )
    console.print(
        f"  Parameters: [bold magenta]{session.total_parameters}[/] | "
        f"GraphQL: [bold green]{session.total_graphql_refs}[/] | "
        f"WebSockets: [bold blue]{session.total_websocket_refs}[/] | "
        f"Hosts: [bold yellow]{session.total_host_refs}[/]"
    )


@app.command("list")
def list_endpoints(
    session_id: str = typer.Argument(..., help="Session ID from extract"),
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category (rest_api, graphql, auth_route, etc.)"),
    client: Optional[str] = typer.Option(None, "--client", help="Filter by HTTP client (fetch, axios, xmlhttprequest, etc.)"),
    limit: int = typer.Option(50, "--limit", "-l", help="Max rows to display"),
):
    """List extracted endpoints and URL references from an extraction session."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Extracted Endpoints — {session.target} ({session.total_endpoints} total)", border_style="cyan")
    table.add_column("Method", style="bold green", width=7)
    table.add_column("Endpoint", style="bold cyan")
    table.add_column("Category", style="yellow")
    table.add_column("Resolution", style="magenta")
    table.add_column("Client", style="blue")
    table.add_column("Conf", style="white", justify="right")
    table.add_column("Params", style="dim cyan")

    count = 0
    for ep in session.endpoints:
        if category and ep.category.value.lower() != category.lower():
            continue
        if client and ep.http_client.value.lower() != client.lower():
            continue

        p_str = ", ".join((ep.query_parameters + ep.path_parameters)[:3])
        if len(ep.query_parameters + ep.path_parameters) > 3:
            p_str += "..."

        table.add_row(
            ep.http_method or "GET",
            ep.normalized_endpoint[:60],
            ep.category.value,
            ep.resolution_status.value,
            ep.http_client.value,
            f"{ep.confidence:.2f}",
            p_str,
        )
        count += 1
        if count >= limit:
            break

    console.print(table)


@app.command("show")
def show_endpoint(
    session_id: str = typer.Argument(..., help="Session ID"),
    endpoint_id: str = typer.Argument(..., help="Endpoint ID to inspect"),
):
    """Show detailed record, extraction reason, and parameters for an endpoint."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    match = next((ep for ep in session.endpoints if ep.endpoint_id == endpoint_id), None)
    if not match:
        console.print(f"[bold red]Endpoint '{endpoint_id}' not found in session.[/]")
        raise typer.Exit(code=1)

    console.print(f"[bold cyan]Endpoint:[/] [bold white]{match.normalized_endpoint}[/]")
    console.print(f"  Method: [green]{match.http_method or 'GET'}[/] | Category: [yellow]{match.category.value}[/]")
    console.print(f"  Resolution: [magenta]{match.resolution_status.value}[/] | Client: [blue]{match.http_client.value}[/]")
    console.print(f"  Confidence: [white]{match.confidence:.2f}[/] ({match.confidence_level.value})")
    console.print(f"  Evidence: [dim]{match.confidence_reason}[/]")
    console.print(f"  Source Script: [dim cyan]{match.source_script_url}[/] (Line {match.source_line or '?'})")
    if match.query_parameters:
        console.print(f"  Query Parameters: [cyan]{', '.join(match.query_parameters)}[/]")
    if match.path_parameters:
        console.print(f"  Path Parameters: [yellow]{', '.join(match.path_parameters)}[/]")
    if match.headers_referenced:
        console.print(f"  Headers: [blue]{', '.join(match.headers_referenced)}[/]")


@app.command("params")
def list_parameters(
    session_id: str = typer.Argument(..., help="Session ID"),
    limit: int = typer.Option(50, "--limit", "-l", help="Max parameters to display"),
):
    """List extracted query parameter keys and path placeholders."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Extracted Parameters — {session.target} ({session.total_parameters} total)", border_style="cyan")
    table.add_column("Parameter Name", style="bold cyan")
    table.add_column("Type", style="magenta")
    table.add_column("Example Literal", style="dim yellow")
    table.add_column("Source Line", style="dim white")

    for p in session.parameters[:limit]:
        table.add_row(
            p.param_name,
            p.param_type.value,
            p.example_literal or "-",
            str(p.source_line or "-"),
        )
    console.print(table)


@app.command("graphql")
def list_graphql(session_id: str = typer.Argument(..., help="Session ID")):
    """List statically identified GraphQL operations and endpoints."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"GraphQL References — {session.target} ({session.total_graphql_refs} total)", border_style="green")
    table.add_column("Type", style="bold yellow")
    table.add_column("Operation Name", style="bold green")
    table.add_column("Endpoint URL", style="cyan")
    table.add_column("Confidence", style="white")

    for g in session.graphql_refs:
        table.add_row(
            g.operation_type.value,
            g.operation_name or "-",
            g.endpoint_url or "-",
            f"{g.confidence:.2f}",
        )
    console.print(table)


@app.command("websockets")
def list_websockets(session_id: str = typer.Argument(..., help="Session ID")):
    """List real-time WebSocket and EventSource connections."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"WebSocket / SSE References — {session.target} ({session.total_websocket_refs} total)", border_style="blue")
    table.add_column("Protocol", style="bold blue")
    table.add_column("Target URL", style="bold cyan")
    table.add_column("Secure", style="green")
    table.add_column("Constructor", style="yellow")

    for w in session.websocket_refs:
        table.add_row(
            w.protocol.value,
            w.url,
            "✓" if w.is_secure else "✗",
            w.constructor_type.value,
        )
    console.print(table)


@app.command("hosts")
def list_hosts(session_id: str = typer.Argument(..., help="Session ID")):
    """List external hostnames, SaaS providers, and CDNs referenced in JS."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        console.print(f"[bold red]Session '{session_id}' not found.[/]")
        raise typer.Exit(code=1)

    table = Table(title=f"Referenced Hostnames & Services — {session.target} ({session.total_host_refs} total)", border_style="yellow")
    table.add_column("Hostname", style="bold cyan")
    table.add_column("Classification", style="magenta")
    table.add_column("Service Name", style="green")
    table.add_column("Refs", style="white", justify="right")

    for h in session.host_refs:
        table.add_row(
            h.hostname,
            h.hosting_classification.value,
            h.service_name or "-",
            str(h.reference_count),
        )
    console.print(table)


@app.command("export")
def export_session(
    session_id: str = typer.Argument(..., help="Session ID"),
    fmt: str = typer.Option("json", "--format", "-f", help="Output format: json, jsonl, csv, markdown, html"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="File path to save exported data"),
):
    """Export JavaScript endpoint intelligence in json, jsonl, csv, markdown, or html format."""
    try:
        exported = js_endpoint_service.export_session(session_id, fmt)
        if output:
            with open(output, "w", encoding="utf-8") as f:
                f.write(exported)
            console.print(f"[bold green]✓ Exported session to:[/] [cyan]{output}[/]")
        else:
            console.print(exported)
    except Exception as e:
        console.print(f"[bold red]Export failed:[/] {e}")
        raise typer.Exit(code=1)
