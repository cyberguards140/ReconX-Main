"""ReconX — Unified Cyber Reconnaissance, Enumeration & Attack Surface Intelligence CLI.

Authoritative CLI entrypoint providing comprehensive configuration-driven technical
reconnaissance capabilities, single-GUI web dashboard orchestration, and artifact intelligence.
"""

from __future__ import annotations

import typer
from rich.console import Console

from reconx.cli.assets import app as assets_app
from reconx.cli.capability import app as capability_app
from reconx.cli.config import app as config_app
from reconx.cli.crawl import app as crawl_app
from reconx.cli.dashboard import app as dashboard_app
from reconx.cli.doctor import app as doctor_app
from reconx.cli.enum import app as enum_app
from reconx.cli.evidence import app as evidence_app
from reconx.cli.fuzz import app as fuzz_app
from reconx.cli.history import app as history_app
from reconx.cli.intel import app as intel_app
from reconx.cli.js import app as js_app
from reconx.cli.plugins import app as plugins_app
from reconx.cli.project import app as project_app
from reconx.cli.recon import app as recon_app
from reconx.cli.report import app as report_app
from reconx.cli.reports import app as reports_alias_app
from reconx.cli.scan import app as scan_app
from reconx.cli.target import app as target_app
from reconx.cli.web import app as web_app
from reconx.cli.workflow import app as workflow_app

__version__ = "3.0.0"

console = Console()

app = typer.Typer(
    help="ReconX Reconnaissance, Enumeration & Attack Surface Intelligence Platform",
    no_args_is_help=True,
)


def version_callback(value: bool):
    if value:
        console.print(f"[bold cyan]ReconX Platform[/bold cyan] version [bold green]{__version__}[/bold green]")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        help="Show ReconX platform version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
):
    """ReconX: Pure technical personal reconnaissance, OSINT, network discovery & fuzzing platform."""
    pass


# Register all sub-command applications
app.add_typer(config_app, name="config", help="Manage modular YAML configurations and profiles")
app.add_typer(project_app, name="project", help="Manage multi-tenant reconnaissance workspaces")
app.add_typer(target_app, name="target", help="Manage targets and strict scope boundaries")
app.add_typer(recon_app, name="recon", help="Domain, DNS, WHOIS, ASN & infrastructure intelligence")
app.add_typer(enum_app, name="enum", help="Network host, port, service & banner enumeration")
app.add_typer(web_app, name="web", help="Web probing, headers, cookies, redirects & metadata")
app.add_typer(crawl_app, name="crawl", help="Web crawling, URL discovery, forms & parameters")
app.add_typer(js_app, name="js", help="JavaScript bundle inspection, routes & source maps")
app.add_typer(fuzz_app, name="fuzz", help="Content, directory, extension & parameter fuzzing")
app.add_typer(intel_app, name="intel", help="Attack surface graph, asset topology & correlation")
app.add_typer(history_app, name="history", help="Historical snapshots, timeline & differential deltas")
app.add_typer(evidence_app, name="evidence", help="Evidence artifacts and provenance tracking")
app.add_typer(report_app, name="report", help="Multi-format technical reconnaissance dossiers")
app.add_typer(reports_alias_app, name="reports", help="Legacy reports and metric summaries", hidden=True)
app.add_typer(workflow_app, name="workflow", help="Automated reconnaissance workflows and pipelines")
app.add_typer(dashboard_app, name="dashboard", help="Manage and launch authoritative Web Dashboard V2")
app.add_typer(doctor_app, name="doctor", help="Run comprehensive system health diagnostics")
app.add_typer(scan_app, name="scan", help="Scan execution and job lifecycle management")
app.add_typer(capability_app, name="capability", help="Tool capability registry and adapters")
app.add_typer(plugins_app, name="plugins", help="Extensible scanner plugin subsystem")
app.add_typer(assets_app, name="assets", help="Asset exploration and findings queries")


@app.command("api")
def run_api(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host address for API"),
    port: int = typer.Option(8000, "--port", "-p", help="Port for API"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable reload"),
):
    """Launch the ReconX REST API and authoritative Web Dashboard backend server."""
    import uvicorn
    from reconx.api.main import app as fastapi_app

    console.print(f"[bold green]Starting ReconX API & Web Dashboard at http://{host}:{port}[/bold green]")
    uvicorn.run(fastapi_app, host=host, port=port, reload=reload)


if __name__ == "__main__":
    app()
