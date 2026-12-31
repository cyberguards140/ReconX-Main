import typer
from rich.console import Console
from rich.table import Table

from reconx.core.dependency_manager.doctor import Doctor

app = typer.Typer(help="System and tool health diagnostic checks")
console = Console()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """Run full diagnostic checks if no subcommand is given."""
    if ctx.invoked_subcommand is None:
        check()


@app.command("check")
def check():
    """Run health checks on system dependencies, database, and security tools."""
    console.print("\n[bold blue]=== ReconX Doctor Diagnostic Report ===[/bold blue]\n")
    doc = Doctor()
    checks = doc.run_all()
    summary = doc.summary()

    table = Table(title="System & Tool Health")
    table.add_column("Component", style="cyan")
    table.add_column("Status", justify="center")
    table.add_column("Details", style="white")

    for c in checks:
        if c["status"] is True:
            status_text = "[bold green]PASS[/bold green]"
        elif c["status"] is False:
            status_text = "[bold red]FAIL[/bold red]"
        else:
            status_text = "[bold yellow]WARN[/bold yellow]"

        table.add_row(c["name"], status_text, c["detail"] or "")

    console.print(table)
    console.print(
        f"\n[bold]Summary:[/bold] [green]{summary['passed']} passed[/green], "
        f"[red]{summary['failed']} failed[/red], "
        f"[yellow]{summary['warned']} warnings[/yellow] "
        f"(Total: {summary['total']})\n"
    )
    if summary["failed"] > 0:
        raise typer.Exit(code=1)
