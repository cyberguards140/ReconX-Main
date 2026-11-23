"""
CLI Commands for Tool Parameter Management in ReconX V3.0.0.
Stage 5: Inspect, validate, build, and audit tool parameters from terminal.
"""

import json
from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.parameters.builder import ParameterValidationError
from reconx.core.parameters.definitions import ParameterType
from reconx.core.parameters.registry import parameter_registry

app = typer.Typer(help="Universal tool parameter management and argument construction")
console = Console()


@app.command("list")
def list_parameters(
    tool_id: str = typer.Argument(..., help="Tool ID (e.g. subfinder, nmap, httpx)"),
    group: Optional[str] = typer.Option(None, "--group", "-g", help="Filter by parameter group"),
    booleans_only: bool = typer.Option(False, "--booleans", "-b", help="Display boolean toggles only"),
):
    """List all supported parameters, flags, types, and defaults for a tool."""
    schema = parameter_registry.get_schema(tool_id)
    if not schema:
        console.print(f"[bold red]Error:[/bold red] Tool '{tool_id}' not found in parameter registry.")
        raise typer.Exit(code=1)

    table = Table(title=f"Parameter Registry: {schema.tool_name} (v{schema.version})")
    table.add_column("Parameter ID", style="cyan", no_wrap=True)
    table.add_column("Flag / Option", style="bold white")
    table.add_column("Type", style="magenta")
    table.add_column("Control", style="yellow")
    table.add_column("Group", style="dim")
    table.add_column("Default", justify="center")
    table.add_column("Support", justify="center")

    params = list(schema.parameters.values())
    if group:
        params = [p for p in params if p.group.value == group.lower()]
    if booleans_only:
        params = [p for p in params if p.param_type == ParameterType.BOOLEAN]

    for p in params:
        flag_str = p.long_flag or p.short_flag or "(positional)"
        if p.short_flag and p.long_flag:
            flag_str = f"{p.long_flag} / {p.short_flag}"

        supp_str = "[green]YES[/green]" if p.is_supported else "[red]NO[/red]"
        def_str = str(p.default) if p.default is not None else "-"

        table.add_row(
            p.parameter_id.split(".")[-1],
            flag_str,
            p.param_type.value,
            p.control.value,
            p.group.value,
            def_str,
            supp_str,
        )

    console.print(table)
    console.print(
        f"[dim]Total: {schema.total_parameters} parameters | "
        f"{schema.boolean_count} boolean toggles | "
        f"{schema.supported_count} supported | "
        f"{schema.unsupported_count} unsupported[/dim]\n"
    )


@app.command("show")
def show_parameter(
    tool_id: str = typer.Argument(..., help="Tool ID (e.g. subfinder, nmap)"),
    param_id: str = typer.Argument(..., help="Parameter name or ID"),
):
    """Display comprehensive metadata, dependencies, conflicts, and constraints for a parameter."""
    param = parameter_registry.get_parameter(tool_id, param_id)
    if not param:
        console.print(f"[bold red]Error:[/bold red] Parameter '{param_id}' not found for tool '{tool_id}'.")
        raise typer.Exit(code=1)

    flag_str = param.long_flag or param.short_flag or "(positional)"
    if param.short_flag and param.long_flag:
        flag_str = f"{param.long_flag} (short: {param.short_flag})"

    dep_str = ", ".join(param.dependencies) if param.dependencies else "[dim]None[/dim]"
    conflict_str = ", ".join(param.conflicts) if param.conflicts else "[dim]None[/dim]"
    choices_str = ", ".join(param.allowed_values) if param.allowed_values else "[dim]None[/dim]"

    content = (
        f"[bold white]{param.name}[/bold white]\n"
        f"[dim]{param.description}[/dim]\n\n"
        f"Parameter ID:   [cyan]{param.parameter_id}[/cyan]\n"
        f"Tool ID:        {param.tool_id}\n"
        f"Command Flag:   [bold green]{flag_str}[/bold green]\n"
        f"Data Type:      {param.param_type.value}\n"
        f"UI Control:     {param.control.value}\n"
        f"Group:          {param.group.value}\n"
        f"Default Value:  {param.default}\n"
        f"Required:       {'[bold red]YES[/bold red]' if param.required else 'NO'}\n"
        f"Serialization:  {param.serialization.value}\n"
        f"Allowed Values: {choices_str}\n"
        f"Dependencies:   {dep_str}\n"
        f"Conflicts:      {conflict_str}\n"
        f"Supported:      {'[green]YES[/green]' if param.is_supported else '[red]NO[/red]'}"
    )

    if not param.is_supported and param.unsupported_reason:
        content += f"\nUnsupported Reason: [red]{param.unsupported_reason}[/red]"

    console.print(Panel(content, title=f"Parameter: {param.parameter_id}"))


@app.command("validate")
def validate_options(
    tool_id: str = typer.Argument(..., help="Tool ID"),
    options: str = typer.Option("{}", "--options", "-o", help="JSON string of options"),
    target: Optional[str] = typer.Option(None, "--target", "-t", help="Target host or URL"),
):
    """Validate options dictionary against tool's parameter constraints."""
    try:
        opts_dict = json.loads(options)
    except json.JSONDecodeError as e:
        console.print(f"[bold red]JSON Error:[/bold red] {e}")
        raise typer.Exit(code=1)

    result = parameter_registry.validate_parameters(tool_id, opts_dict, target=target)
    if result.is_valid:
        console.print(f"[bold green]✓ Validation Passed[/bold green] for tool '{tool_id}'")
        console.print(f"Sanitized Options:\n{json.dumps(result.sanitized_options, indent=2)}")
    else:
        console.print(f"[bold red]✗ Validation Failed ({len(result.errors)} errors):[/bold red]")
        for err in result.errors:
            console.print(f"  • [red]{err}[/red]")
        raise typer.Exit(code=1)


@app.command("build")
def build_command(
    tool_id: str = typer.Argument(..., help="Tool ID"),
    target: str = typer.Argument(..., help="Target host, domain, or URL"),
    options: str = typer.Option("{}", "--options", "-o", help="JSON string of options"),
):
    """Preview the safe, validated argument array constructed by Universal Argument Builder."""
    try:
        opts_dict = json.loads(options)
    except json.JSONDecodeError as e:
        console.print(f"[bold red]JSON Error:[/bold red] {e}")
        raise typer.Exit(code=1)

    try:
        built = parameter_registry.build_arguments(tool_id, opts_dict, target)
        console.print(f"\n[bold green]Built Command for {tool_id}:[/bold green]")
        console.print(f"[cyan]{built.safe_preview}[/cyan]\n")
        console.print("Argument Array Tokens:")
        for idx, token in enumerate(built.command_args):
            console.print(f"  [{idx}] {token}")
    except ParameterValidationError as e:
        console.print(f"[bold red]Parameter Validation Error:[/bold red] {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        console.print(f"[bold red]Build Error:[/bold red] {e}")
        raise typer.Exit(code=1)


@app.command("coverage")
def coverage_report():
    """Display comprehensive parameter coverage audit report across all registered tools."""
    audit = parameter_registry.get_coverage_audit()

    table = Table(title="ReconX Universal Parameter Coverage Audit")
    table.add_column("Tool", style="cyan", no_wrap=True)
    table.add_column("Discovered", justify="right")
    table.add_column("Supported", justify="right")
    table.add_column("Booleans", justify="right")
    table.add_column("Non-Bool", justify="right")
    table.add_column("Unsupported", justify="right")
    table.add_column("Coverage", justify="center")

    for tid, info in audit["tools"].items():
        cov_pct = info["coverage_percentage"]
        cov_style = "[bold green]" if cov_pct >= 90 else ("[yellow]" if cov_pct > 0 else "[dim]")
        cov_str = f"{cov_style}{cov_pct}%[/]"

        table.add_row(
            f"{info['tool_name']} ({tid})",
            str(info["discovered_arguments"]),
            str(info["reconx_supported"]),
            str(info["boolean_controls_count"]),
            str(info["non_boolean_controls_count"]),
            str(info["unsupported_arguments_count"]),
            cov_str,
        )

    console.print(table)
    console.print(
        f"\n[bold]Summary:[/bold] {audit['total_catalogued_parameters']} total arguments | "
        f"{audit['total_boolean_switches']} boolean switches | "
        f"{audit['total_supported_parameters']} supported | "
        f"{audit['total_unsupported_parameters']} unsupported | "
        f"[green]{audit['overall_supported_percentage']}% overall coverage[/green]\n"
    )
