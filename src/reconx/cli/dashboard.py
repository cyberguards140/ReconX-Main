"""ReconX CLI — Authoritative Web Dashboard Commands.

Serves and controls the authoritative ReconX Web Dashboard V2 at /dashboard.
"""

from __future__ import annotations

import socket
import webbrowser
from typing import Optional

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(help="Manage and Launch the Authoritative ReconX Web Dashboard V2")
console = Console()


@app.callback(invoke_without_command=True)
def default_dashboard(
    ctx: typer.Context,
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host interface to bind"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to listen on"),
    browser: bool = typer.Option(False, "--browser", "-b", help="Automatically open browser to dashboard"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable code autoreload"),
):
    """Launch the ReconX Web Dashboard V2 by default if no subcommand is passed."""
    if ctx.invoked_subcommand is None:
        start_dashboard(host=host, port=port, browser=browser, reload=reload)


@app.command("start")
def start_dashboard(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host interface to bind"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to listen on"),
    browser: bool = typer.Option(False, "--browser", "-b", help="Automatically open browser to dashboard"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable code autoreload"),
):
    """Start the ReconX Web Dashboard V2 and REST API server."""
    from reconx.api.main import app as fastapi_app

    url = f"http://{host}:{port}/dashboard"
    console.print(Panel(
        f"[bold white]Server Binding:[/bold white] [cyan]http://{host}:{port}[/cyan]\n"
        f"[bold white]Authoritative GUI:[/bold white] [bold green]{url}[/bold green]\n"
        f"[bold white]API Documentation:[/bold white] [cyan]http://{host}:{port}/docs[/cyan]\n"
        f"[bold white]Autoreload:[/bold white] {reload}",
        title="[bold green]ReconX Web Dashboard V2 Server[/bold green]",
        border_style="green",
    ))

    if browser:
        console.print(f"[bold cyan]Opening web browser to {url}...[/bold cyan]")
        try:
            webbrowser.open(url)
        except Exception as e:
            console.print(f"[yellow]Could not launch browser automatically: {e}[/yellow]")

    uvicorn.run(fastapi_app, host=host, port=port, reload=reload)


@app.command("status")
def check_status(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host to check"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to check"),
):
    """Check if the ReconX Web Dashboard server is running and accepting connections."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2.0)
    try:
        s.connect((host, port))
        s.close()
        console.print(f"[bold green]ReconX Web Dashboard server is ONLINE at http://{host}:{port}/dashboard[/bold green]")
    except Exception:
        console.print(f"[bold red]ReconX Web Dashboard server is OFFLINE at http://{host}:{port}[/bold red]")


@app.command("open")
def open_browser(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host interface"),
    port: int = typer.Option(8000, "--port", "-p", help="Port number"),
):
    """Open the local web browser directly to the ReconX Web Dashboard V2."""
    url = f"http://{host}:{port}/dashboard"
    console.print(f"[bold cyan]Opening browser to {url}...[/bold cyan]")
    webbrowser.open(url)
