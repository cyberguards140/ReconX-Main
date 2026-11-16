import typer
from rich.console import Console
from rich.table import Table

from reconx.core.tools.registry import tool_registry

app = typer.Typer()
console = Console()


@app.command("list")
def list_capabilities():
    """List all registered capabilities and tool adapters."""
    table = Table(title="ReconX Capabilities")
    table.add_column("Capability Name", style="cyan", no_wrap=True)
    table.add_column("Category", style="magenta")
    table.add_column("Installed", style="green")
    table.add_column("Description")

    tools = tool_registry.list_tools()
    for tool in tools:
        table.add_row(
            tool["name"],
            tool.get("category", "recon"),
            "Yes" if tool.get("installed") else "No",
            tool.get("description", ""),
        )

    console.print(table)
