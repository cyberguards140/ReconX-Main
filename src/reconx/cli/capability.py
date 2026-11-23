import json
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.tools.registry import tool_registry

app = typer.Typer(help="Tool registry, version detection, health diagnostics and capabilities")
console = Console()


@app.command("list")
def list_capabilities(
    all_tools: bool = typer.Option(True, "--all", "-a", help="Include roadmap preview tools"),
):
    """List all registered tools with installation, version, health, and readiness status."""
    table = Table(title="ReconX Capabilities — Universal Tool Registry")
    table.add_column("Tool ID", style="cyan", no_wrap=True)
    table.add_column("Name", style="bold white")
    table.add_column("Category", style="magenta")
    table.add_column("Installed", justify="center")
    table.add_column("Version", style="yellow")
    table.add_column("Health", justify="center")
    table.add_column("Readiness", justify="center")
    table.add_column("Level", style="dim")

    tools = tool_registry.list_tools(include_previews=all_tools)
    for tool in tools:
        is_inst = tool.get("installed", False)
        inst_text = "[green]YES[/green]" if is_inst else "[red]NO[/red]"

        health = tool.get("health_status", "unknown").upper()
        if health == "HEALTHY":
            health_text = "[bold green]HEALTHY[/bold green]"
        elif health == "WARNING":
            health_text = "[bold yellow]WARN[/bold yellow]"
        else:
            health_text = "[bold red]FAIL[/bold red]" if is_inst else "[dim]N/A[/dim]"

        readiness = tool.get("execution_readiness", "blocked").upper()
        if readiness == "READY":
            ready_text = "[bold green]READY[/bold green]"
        elif readiness == "REQUIRES_CONFIGURATION":
            ready_text = "[yellow]CONFIG[/yellow]"
        else:
            ready_text = "[red]BLOCKED[/red]"

        ver_str = tool.get("version") or (tool.get("version_status", "missing") if not is_inst else "detected")

        table.add_row(
            tool["id"],
            tool["name"],
            tool.get("category", "recon"),
            inst_text,
            ver_str,
            health_text,
            ready_text,
            "L5 (Adapter)" if tool.get("adapter_registered") else "L1 (Preview)",
        )

    console.print(table)


@app.command("show")
def show_tool(
    tool_id: str = typer.Argument(..., help="Tool identifier (e.g. subfinder, nmap, ffuf)"),
):
    """Show detailed tool metadata, paths, health checks, and parameter coverage."""
    defn = tool_registry.get_tool_definition(tool_id)
    if not defn:
        console.print(f"[red]Error:[/red] Tool '{tool_id}' not found in registry.")
        raise typer.Exit(code=1)

    health = tool_registry.check_health(tool_id, refresh=True)
    adapter = tool_registry.get_adapter(tool_id)

    console.print(Panel.fit(
        f"[bold cyan]{defn.name}[/bold cyan] ([yellow]{defn.id}[/yellow])\n"
        f"[dim]{defn.description}[/dim]\n\n"
        f"Category:             [magenta]{defn.category}[/magenta]\n"
        f"License:              {defn.license}\n"
        f"Documentation:        [blue underline]{defn.documentation_url}[/blue underline]\n"
        f"Executable Binary:    {defn.executable.name}\n"
        f"Resolved Path:        {health.resolved_path or '[red]Not located[/red]'}\n"
        f"Detected Version:     {health.detected_version or '[dim]Unknown[/dim]'}\n"
        f"Minimum Certified:    {defn.version_config.min_version or '[dim]None[/dim]'}\n"
        f"Version Status:       {health.version_status.value}\n"
        f"Overall Health:       {health.overall_health.value.upper()}\n"
        f"Execution Readiness:  {health.execution_readiness.value.upper()}\n"
        f"Integration Level:    {defn.integration_level}\n"
        f"Adapter Class:        {adapter.__class__.__name__ if adapter else '[dim]None (Preview)[/dim]'}\n"
        f"Parameter Registry:   {defn.parameter_ref.registry_id} ({defn.parameter_ref.total_parameters} parameters)\n"
        f"Supported Platforms:  {', '.join(defn.supported_platforms)}",
        title=f"Tool Metadata: {defn.name}",
    ))

    # Health Checks Table
    table = Table(title=f"Health Checks: {defn.name}")
    table.add_column("Check Name", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Message")

    for c in health.checks:
        status_text = "[bold green]PASS[/bold green]" if c.status == "pass" else ("[bold yellow]WARN[/bold yellow]" if c.status == "warn" else "[bold red]FAIL[/bold red]")
        table.add_row(c.check_name, status_text, c.message)

    console.print(table)


@app.command("health")
def health_check(
    tool_id: str = typer.Option(None, "--tool", "-t", help="Specific tool to test (default: all)"),
):
    """Run non-intrusive 8-point health checks for all registered tools."""
    if tool_id:
        show_tool(tool_id)
        return

    console.print("\n[bold blue]=== ReconX Universal Tool Health Diagnostics ===[/bold blue]\n")
    reports = tool_registry.check_all_health(refresh=True)

    table = Table(title="Tool Health Matrix")
    table.add_column("Tool", style="cyan", no_wrap=True)
    table.add_column("Binary", style="dim")
    table.add_column("Path", style="dim")
    table.add_column("Version", style="yellow")
    table.add_column("Health", justify="center")
    table.add_column("Readiness", justify="center")

    for tid, rep in reports.items():
        defn = tool_registry.get_tool_definition(tid)
        name = defn.name if defn else tid
        binary = defn.executable.name if defn else tid

        h_status = rep.overall_health.value.upper()
        if h_status == "HEALTHY":
            h_text = "[bold green]HEALTHY[/bold green]"
        elif h_status == "WARNING":
            h_text = "[bold yellow]WARN[/bold yellow]"
        else:
            h_text = "[bold red]FAIL[/bold red]" if rep.resolved_path else "[dim]MISSING[/dim]"

        ready = rep.execution_readiness.value.upper()
        if ready == "READY":
            r_text = "[bold green]READY[/bold green]"
        elif ready == "REQUIRES_CONFIGURATION":
            r_text = "[yellow]CONFIG[/yellow]"
        else:
            r_text = "[red]BLOCKED[/red]"

        table.add_row(
            name,
            binary,
            rep.resolved_path or "-",
            rep.detected_version or "-",
            h_text,
            r_text,
        )

    console.print(table)


@app.command("export")
def export_inventory(
    output_path: str = typer.Option(None, "--output", "-o", help="File path to save JSON inventory"),
):
    """Export complete machine-readable tool inventory."""
    inventory = tool_registry.export_inventory()
    json_str = json.dumps(inventory, indent=2)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(json_str)
        console.print(f"[green]Successfully exported tool inventory to '{output_path}'[/green]")
    else:
        console.print_json(json_str)


# ==============================================================================
# STAGE 6: UNIVERSAL TOOL EXECUTION SUBCOMMANDS
# ==============================================================================
@app.command("run")
def run_tool(
    tool_id: str = typer.Argument(..., help="Tool ID (e.g. subfinder, dnsx, httpx, nmap, ffuf, gau)"),
    target: str = typer.Argument(..., help="Target domain, IP, or URL"),
    options: str = typer.Option("{}", "--options", "-o", help="JSON dictionary of tool options"),
    timeout: float = typer.Option(300.0, "--timeout", "-t", help="Timeout in seconds"),
):
    """Execute an external reconnaissance tool through the Universal Execution Framework."""
    import asyncio
    from reconx.core.execution.models import ExecutionRequest
    from reconx.core.execution.service import execution_service

    try:
        opts_dict = json.loads(options) if options else {}
    except json.JSONDecodeError as e:
        console.print(f"[bold red]Error parsing --options JSON:[/bold red] {e}")
        raise typer.Exit(code=1)

    req = ExecutionRequest(
        tool_id=tool_id,
        target=target,
        options=opts_dict,
        timeout=timeout,
    )

    console.print(f"[bold cyan]Launching {tool_id} against {target}...[/bold cyan]")
    res = asyncio.run(execution_service.run_tool(req, on_stdout=lambda line: console.print(line, end="")))

    if res.state == "COMPLETED" and res.exit_code == 0:
        console.print(f"\n[bold green]✓ Execution Completed[/bold green] (ID: {res.execution_id}) in {res.duration_seconds:.2f}s")
        console.print(f"Extracted {res.assets_count} assets, {res.findings_count} findings.")
    else:
        console.print(f"\n[bold red]✗ Execution Ended with State: {res.state}[/bold red] (Exit Code: {res.exit_code})")
        if res.error_message:
            console.print(f"Error: {res.error_message}")


@app.command("status")
def execution_status(
    execution_id: str = typer.Argument(..., help="Execution ID (e.g. exec_123456)"),
):
    """Check the real-time execution lifecycle status."""
    from reconx.core.execution.service import execution_service

    st = execution_service.get_status(execution_id)
    if not st:
        console.print(f"[bold red]Error:[/bold red] Execution '{execution_id}' not found.")
        raise typer.Exit(code=1)

    console.print(f"Execution [bold cyan]{execution_id}[/bold cyan] Status: [bold green]{st}[/bold green]")


@app.command("cancel")
def cancel_execution_cmd(
    execution_id: str = typer.Argument(..., help="Execution ID to cancel"),
):
    """Cancel an active execution and terminate its process group."""
    import asyncio
    from reconx.core.execution.service import execution_service

    success = asyncio.run(execution_service.cancel_execution(execution_id))
    if success:
        console.print(f"[bold green]✓ Cancelled execution '{execution_id}' successfully.[/bold green]")
    else:
        console.print(f"[bold yellow]Unable to cancel '{execution_id}' (not active or already completed).[/bold yellow]")


@app.command("results")
def execution_results_cmd(
    execution_id: str = typer.Argument(..., help="Execution ID"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as raw JSON"),
):
    """View structured normalized assets and findings extracted from a tool execution."""
    from reconx.core.execution.service import execution_service

    results = execution_service.get_results(execution_id)
    if not results:
        console.print(f"[bold red]Error:[/bold red] No results found for execution '{execution_id}'.")
        raise typer.Exit(code=1)

    if as_json:
        console.print(json.dumps(results, indent=2))
        return

    console.print(f"[bold cyan]Execution Results for {execution_id}:[/bold cyan]")
    assets = results.get("assets", [])
    findings = results.get("findings", [])
    console.print(f"Total Assets: [bold green]{len(assets)}[/bold green]")
    for a in assets[:15]:
        console.print(f" - [{a.get('asset_type', 'asset')}] {a.get('value')} (Conf: {a.get('confidence')})")
    if len(assets) > 15:
        console.print(f"   ... and {len(assets) - 15} more")

    if findings:
        console.print(f"\nTotal Findings: [bold yellow]{len(findings)}[/bold yellow]")
        for f in findings[:10]:
            console.print(f" - [{f.get('severity', 'info').upper()}] {f.get('title')}")


@app.command("output")
def execution_output_cmd(
    execution_id: str = typer.Argument(..., help="Execution ID"),
):
    """Display raw stdout/stderr output captured during execution."""
    from reconx.core.execution.service import execution_service

    out = execution_service.get_output(execution_id)
    if out is None:
        console.print(f"[bold red]Error:[/bold red] Output not found for execution '{execution_id}'.")
        raise typer.Exit(code=1)

    console.print(out)

