"""ReconX CLI: Configuration Management Commands."""

from __future__ import annotations

import json
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from reconx.core.config.manager import config_manager

app = typer.Typer(help="Manage and inspect ReconX configuration")
console = Console()


@app.command("show")
def config_show(
    section: Optional[str] = typer.Option(None, "--section", "-s", help="Filter by specific configuration section"),
    profile: Optional[str] = typer.Option(None, "--profile", "-p", help="Load configuration with specific execution profile (passive, standard, deep, custom)"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output raw JSON"),
):
    """Display effective configuration, optionally applying an execution profile."""
    if profile:
        data = config_manager.load_profile(profile)
        if section and section in data:
            data = {section: data[section]}
    else:
        data = config_manager.show(section)

    if as_json:
        console.print(json.dumps(data, indent=2))
        return

    profile_label = f" (Profile: {profile})" if profile else ""
    console.print(f"[bold cyan]Active Config Directory:[/bold cyan] {config_manager.get_path()}{profile_label}")
    for sec_name, sec_val in data.items():
        if isinstance(sec_val, dict):
            table = Table(title=f"Configuration: {sec_name}")
            table.add_column("Setting", style="cyan")
            table.add_column("Value", style="green")
            for k, v in sec_val.items():
                table.add_row(k, str(v))
            console.print(table)
        else:
            console.print(f"[bold green]{sec_name}:[/bold green] {sec_val}")


@app.command("validate")
def config_validate():
    """Validate all modular configuration files against schema and security policies."""
    is_valid, errors, warnings = config_manager.validate_all()
    if warnings:
        for w in warnings:
            console.print(f"[yellow]⚠ Warning:[/yellow] {w}")
    if not is_valid:
        console.print("[bold red]❌ Configuration Validation Failed:[/bold red]")
        for err in errors:
            console.print(f"  [red]• {err}[/red]")
        raise typer.Exit(code=1)
    else:
        console.print("[bold green]✔ All configuration modules are valid and adhere to safety policies.[/bold green]")


@app.command("edit")
def config_edit(
    key: str = typer.Argument(..., help="Configuration key path (e.g., app.log_level or active_profile)"),
    value: str = typer.Argument(..., help="New setting value"),
):
    """Edit a setting in config.yaml."""
    # Convert bools or ints if applicable
    parsed_val: any = value
    if value.lower() in ("true", "yes", "1"):
        parsed_val = True
    elif value.lower() in ("false", "no", "0"):
        parsed_val = False
    elif value.isdigit():
        parsed_val = int(value)

    success = config_manager.edit(key, parsed_val)
    if success:
        console.print(f"[bold green]✔ Updated '{key}' = {parsed_val}[/bold green]")
    else:
        console.print(f"[bold red]❌ Failed updating '{key}'[/bold red]")
        raise typer.Exit(code=1)


@app.command("path")
def config_path():
    """Display the active configuration directory path."""
    console.print(config_manager.get_path())
