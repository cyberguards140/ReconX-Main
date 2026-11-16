import asyncio

import typer
from rich.console import Console

from reconx.core.database.session import async_session_factory
from reconx.reporting.dashboard_service import DashboardService
from reconx.reporting.report_engine import ReportEngine

app = typer.Typer(help="Manage Reporting and Dashboards")
console = Console()


@app.command("generate")
def generate(format: str = "json"):
    """Generate a report in the specified format"""

    async def _run():
        async with async_session_factory() as db:
            engine = ReportEngine(db)
            path = await engine.export_report(format)
            console.print(f"Report generated successfully: {path}")

    asyncio.run(_run())


@app.command("export")
def export(format: str = "csv"):
    """Export data"""
    generate(format)


@app.command("dashboard")
def dashboard():
    """View dashboard summary"""
    import logging
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

    async def _run():
        async with async_session_factory() as db:
            service = DashboardService(db)
            metrics = await service.get_metrics()
            
            from rich.panel import Panel
            from rich.table import Table
            
            table = Table(title="[bold cyan]Security Overview[/bold cyan]", border_style="cyan")
            table.add_column("Metric", style="bold white")
            table.add_column("Value", style="bold green")
            
            table.add_row("Total Discovered Assets", str(metrics.get("total_assets", 0)))
            table.add_row("Global Risk Score", str(metrics.get("risk_score", 0)))
            table.add_row("Critical Findings", f"[bold red]{metrics.get('critical_findings', 0)}[/bold red]")
            table.add_row("High Findings", f"[bold dark_orange]{metrics.get('high_findings', 0)}[/bold dark_orange]")
            table.add_row("Medium Findings", f"[bold yellow]{metrics.get('medium_findings', 0)}[/bold yellow]")
            table.add_row("Low Findings", f"[bold blue]{metrics.get('low_findings', 0)}[/bold blue]")
            table.add_row("Informational", f"[dim white]{metrics.get('info_findings', 0)}[/dim white]")
            
            trends = metrics.get("trends", {})
            table.add_row("New Assets (Delta)", str(trends.get("new_assets", 0)))
            table.add_row("Resolved Findings", str(trends.get("resolved_findings", 0)))
            
            console.print(Panel(table, title="[bold]Platform Dashboard[/bold]", border_style="bright_blue"))

    asyncio.run(_run())
