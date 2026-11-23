"""
ReconX Stage 23 — Network Tool Configuration & Unified Workflow CLI Commands.
Provides command-line interfaces for network tool inventory inspection, parameter parity catalogues,
boolean toggle audits, validation, dry-run serialization, profile management, and workflow planning.
"""

from __future__ import annotations

import json
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
import typer

from reconx.core.network_config.models import (
    NetworkProfileDomain,
    NetworkToolCategory,
)
from reconx.core.network_config.service import network_config_service

app = typer.Typer(
    name="network-config",
    help="Network tool configuration, advanced parameter parity & unified workflow controls",
    no_args_is_help=True,
)
console = Console()


@app.command("tools")
def tools_cmd(
    category: Optional[str] = typer.Option(None, "-c", "--category", help="Filter by category (PORT_DISCOVERY, SERVICE_DETECTION, TLS_INTELLIGENCE, etc.)"),
    installed_only: bool = typer.Option(False, "-i", "--installed", help="Display installed and active tools only"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """List network reconnaissance tools with installation status, binary paths, and versions."""
    cat_filter = None
    if category:
        try:
            cat_filter = NetworkToolCategory(category.strip().upper())
        except ValueError:
            console.print(f"[bold red]Invalid category '{category}'.[/bold red]")
            raise typer.Exit(code=1)

    tools = network_config_service.list_network_tools(category=cat_filter, installed_only=installed_only)

    if json_out:
        print(json.dumps([t.model_dump(mode="json") for t in tools], indent=2))
        return

    table = Table(title="ReconX Network Reconnaissance Tool Inventory", border_style="cyan")
    table.add_column("Tool ID", style="bold cyan")
    table.add_column("Name", style="bold white")
    table.add_column("Category", style="magenta")
    table.add_column("Readiness", style="yellow")
    table.add_column("Version", style="green")
    table.add_column("Executable Path", style="dim white")

    for t in tools:
        r_style = "[bold green]" if "ACTIVE" in t.readiness.value else ("[yellow]" if "PREVIEW" in t.readiness.value else "[dim]")
        table.add_row(
            t.tool_id,
            t.name,
            t.category.value,
            f"{r_style}{t.readiness.value}[/]",
            t.installed_version or "-",
            t.executable_path or "-",
        )

    console.print(table)
    console.print(f"[dim]Total Tracked Network Tools: {len(tools)}[/dim]")


@app.command("parameters")
def parameters_cmd(
    tool_id: str = typer.Argument(..., help="Tool ID (e.g. nmap, naabu, openssl, native_socket)"),
    booleans_only: bool = typer.Option(False, "-b", "--booleans", help="Show boolean options only"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Display the authoritative parameter catalogue for a network tool."""
    params = network_config_service.get_tool_parameters(tool_id)
    if not params:
        console.print(f"[bold red]Error:[/bold red] No catalogued parameters found for tool '{tool_id}'.")
        raise typer.Exit(code=1)

    if booleans_only:
        params = [p for p in params if p.param_type == "boolean"]

    if json_out:
        print(json.dumps([p.model_dump(mode="json") for p in params], indent=2))
        return

    table = Table(title=f"Network Parameter Catalogue: {tool_id} ({len(params)} parameters)", border_style="cyan")
    table.add_column("Parameter ID", style="bold cyan")
    table.add_column("Flag / Option", style="bold white")
    table.add_column("Type", style="magenta")
    table.add_column("Toggle Mode", style="yellow")
    table.add_column("Default", style="green")
    table.add_column("Description", style="dim white")

    for p in params:
        flag_str = p.long_form or p.short_form or p.argument
        if p.short_form and p.long_form and p.short_form != p.long_form:
            flag_str = f"{p.long_form} / {p.short_form}"

        def_str = str(p.default) if p.default is not None else "-"
        table.add_row(
            p.parameter_id.split(".")[-1],
            flag_str,
            p.param_type,
            p.boolean_toggle_mode.value if p.param_type == "boolean" else "-",
            def_str,
            p.description[:50] + "..." if len(p.description) > 50 else p.description,
        )

    console.print(table)


@app.command("audit")
def audit_cmd(
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON audit report"),
):
    """Run parameter parity audit and boolean ON/OFF toggle classification across network tools."""
    audit = network_config_service.audit_parameter_parity()

    if json_out:
        print(json.dumps(audit, indent=2))
        return

    table = Table(title="Network Parameter Parity & Tool Coverage Matrix", border_style="cyan")
    table.add_column("Tool", style="bold white")
    table.add_column("Category", style="magenta")
    table.add_column("Readiness", style="yellow")
    table.add_column("Total Params", justify="right", style="cyan")
    table.add_column("Booleans", justify="right", style="green")
    table.add_column("Non-Bool", justify="right", style="blue")
    table.add_column("CLI/API/GUI Parity", justify="center", style="bold green")

    for t_id, info in audit["tools"].items():
        table.add_row(
            f"{info['name']} ({t_id})",
            info["category"],
            info["readiness"],
            str(info["total_parameters"]),
            str(info["boolean_count"]),
            str(info["non_boolean_count"]),
            info["cli_parity"],
        )

    console.print(table)
    console.print(f"[bold green]Total Catalogued Network Parameters:[/bold green] {audit['total_catalogued_parameters']}")


def _parse_options_input(options_str: str) -> dict:
    """Parse JSON or key=val,key2=val2 string into dictionary."""
    if not options_str or options_str.strip() == "{}":
        return {}
    raw = options_str.strip()
    if raw.startswith("{"):
        return json.loads(raw)
    parsed: dict = {}
    for part in raw.split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            k = k.strip()
            v = v.strip()
            if v.lower() == "true":
                parsed[k] = True
            elif v.lower() == "false":
                parsed[k] = False
            elif v.isdigit():
                parsed[k] = int(v)
            else:
                parsed[k] = v
    return parsed


@app.command("validate")
def validate_cmd(
    tool_id: str = typer.Argument(..., help="Tool ID (e.g. nmap, naabu)"),
    options: str = typer.Option("{}", "--options", "-o", help="JSON dictionary or key=val,key2=val2 of options"),
    target: Optional[str] = typer.Option(None, "--target", "-t", help="Target hostname or IP address"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Authorize RFC 1918 / loopback targets"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON results"),
):
    """Validate parameter options against network tool constraints, boundaries, and dependencies."""
    try:
        opts_dict = _parse_options_input(options)
    except Exception as e:
        console.print(f"[bold red]Options Parse Error:[/bold red] {e}")
        raise typer.Exit(code=1)

    result = network_config_service.validate_options(
        tool_id=tool_id,
        options=opts_dict,
        target=target,
        allow_private=allow_private,
    )

    if json_out:
        print(result.model_dump_json(indent=2))
        return

    if result.is_valid:
        console.print(f"[bold green]✓ Validation Succeeded for '{tool_id}'[/bold green]")
        console.print(Panel(json.dumps(result.sanitized_options, indent=2), title="Sanitized Options"))
    else:
        console.print(f"[bold red]✗ Validation Failed for '{tool_id}' ({len(result.errors)} errors):[/bold red]")
        for err in result.errors:
            console.print(f"  • [red]{err}[/red]")
        raise typer.Exit(code=1)


@app.command("build")
def build_cmd(
    tool_id: str = typer.Argument(..., help="Tool ID (e.g. nmap, naabu, openssl)"),
    target: str = typer.Argument(..., help="Target host, IP address, or URL"),
    options: str = typer.Option("{}", "--options", "-o", help="JSON dictionary or key=val,key2=val2 of options"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON command representation"),
):
    """Preview safe, validated argument array constructed by Universal Argument Serializer (dry-run mode)."""
    try:
        opts_dict = _parse_options_input(options)
    except Exception as e:
        console.print(f"[bold red]Options Parse Error:[/bold red] {e}")
        raise typer.Exit(code=1)

    tokens, preview = network_config_service.build_command(
        tool_id=tool_id,
        options=opts_dict,
        target=target,
    )

    if json_out:
        print(json.dumps({"tool_id": tool_id, "target": target, "tokens": tokens, "safe_preview": preview}, indent=2))
        return

    console.print(f"\n[bold cyan]Built Command for {tool_id}:[/bold cyan]")
    console.print(Panel(f"[bold green]{preview}[/bold green]", title="Dry-Run Command Preview"))
    console.print("Tokens:")
    for i, t in enumerate(tokens):
        console.print(f"  [{i}] {t}")


@app.command("profiles")
def profiles_cmd(
    domain: Optional[str] = typer.Option(None, "-d", "--domain", help="Filter by profile domain"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON profile list"),
):
    """List network configuration profiles across the 10 functional reconnaissance domains."""
    d_filter = None
    if domain:
        try:
            d_filter = NetworkProfileDomain(domain.strip().upper())
        except ValueError:
            console.print(f"[bold red]Invalid profile domain '{domain}'.[/bold red]")
            raise typer.Exit(code=1)

    profs = network_config_service.list_profiles(domain=d_filter)

    if json_out:
        print(json.dumps([p.model_dump(mode="json") for p in profs], indent=2))
        return

    table = Table(title=f"ReconX Network Configuration Profiles ({len(profs)} profiles)", border_style="cyan")
    table.add_column("Profile ID", style="bold cyan")
    table.add_column("Name", style="bold white")
    table.add_column("Domain", style="magenta")
    table.add_column("Builtin", style="yellow")
    table.add_column("Steps", justify="right", style="green")
    table.add_column("Description", style="dim white")

    for p in profs:
        table.add_row(
            p.profile_id,
            p.name,
            p.domain.value,
            "YES" if p.is_builtin else "NO",
            str(len(p.workflow_steps)),
            p.description[:50] + "..." if len(p.description) > 50 else p.description,
        )

    console.print(table)


@app.command("profile-show")
def profile_show_cmd(
    profile_id: str = typer.Argument(..., help="Profile ID (e.g. port_discovery_default)"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON profile definition"),
):
    """Display comprehensive details, tools, limits, and workflow steps for a profile."""
    prof = network_config_service.get_profile(profile_id)
    if not prof:
        console.print(f"[bold red]Error:[/bold red] Profile '{profile_id}' not found.")
        raise typer.Exit(code=1)

    if json_out:
        print(prof.model_dump_json(indent=2))
        return

    console.print(Panel(
        f"[bold white]{prof.name}[/bold white] ({prof.profile_id})\n"
        f"[dim]{prof.description}[/dim]\n\n"
        f"Domain:      [cyan]{prof.domain.value}[/cyan]\n"
        f"Version:     {prof.version}\n"
        f"Built-in:    {'[green]YES[/green]' if prof.is_builtin else 'NO'}\n"
        f"Rate Limit:  {prof.limits.max_rate_pps} pps\n"
        f"Concurrency: {prof.limits.max_concurrency}\n"
        f"Timeout:     {prof.limits.timeout_seconds}s",
        title=f"Profile: {prof.profile_id}",
        border_style="cyan",
    ))


@app.command("plan")
def plan_cmd(
    target: str = typer.Argument(..., help="Target host, domain, or IP address"),
    profile_id: str = typer.Option("combined_network_recon_pipeline", "-p", "--profile", help="Profile ID"),
    allow_private: bool = typer.Option(False, "--allow-private", help="Authorize RFC 1918 / loopback targets"),
    json_out: bool = typer.Option(False, "--json", help="Output raw JSON workflow plan"),
):
    """Generate dry-run multi-stage network workflow execution plan."""
    try:
        plan = network_config_service.plan_workflow(
            target=target,
            profile_id=profile_id,
            allow_private=allow_private,
        )
    except Exception as e:
        console.print(f"[bold red]Workflow Planning Error:[/bold red] {e}")
        raise typer.Exit(code=1)

    if json_out:
        print(plan.model_dump_json(indent=2))
        return

    console.print(Panel(
        f"[bold white]Target:[/bold white] {plan.target}\n"
        f"[bold white]Profile:[/bold white] {plan.profile_name} ({plan.profile_id})\n"
        f"[bold white]Stages:[/bold white] {' ➔ '.join(plan.stages)}\n"
        f"[bold white]Est. Duration:[/bold white] ~{plan.estimated_duration_seconds}s",
        title="Compiled Network Workflow Plan",
        border_style="cyan",
    ))

    table = Table(title="Workflow Execution Steps & Dry-Run Previews", border_style="cyan")
    table.add_column("Step ID", style="bold cyan")
    table.add_column("Stage", style="magenta")
    table.add_column("Tool", style="yellow")
    table.add_column("Dry-Run Command", style="dim white")

    for s in plan.steps:
        prev = plan.safe_command_previews.get(s.step_id, "-")
        table.add_row(s.step_id, s.stage, s.tool_id, prev)

    console.print(table)
