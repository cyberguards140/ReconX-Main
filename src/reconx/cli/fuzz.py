"""ReconX CLI — Directory, Extension, VHost & Parameter Fuzzing Commands."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from reconx.core.recon.fuzzing_engine import FuzzingEngine

app = typer.Typer(help="Content, Directory, Extension, VHost & Parameter Fuzzing")
console = Console()


@app.command("directories")
def fuzz_directories(
    target: str = typer.Argument(..., help="Base URL to fuzz directories on"),
    wordlist: Optional[str] = typer.Option(None, "--wordlist", "-w", help="Custom wordlist name or path"),
    words: Optional[str] = typer.Option(None, "--words", help="Comma-separated custom words"),
    max_words: int = typer.Option(50, "--max-words", "-m", help="Maximum words to probe"),
    concurrency: int = typer.Option(10, "--concurrency", "-c", help="Concurrent HTTP requests"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Timeout per request in seconds"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
):
    """Execute directory discovery fuzzing with automated wildcard calibration."""
    engine = FuzzingEngine(timeout=timeout, concurrency=concurrency)
    custom_list = [w.strip() for w in words.split(",") if w.strip()] if words else None

    console.print(f"[bold cyan]Fuzzing directories on {target}...[/bold cyan]")
    res = asyncio.run(
        engine.fuzz(
            base_url=target,
            mode="DIR",
            wordlist_name=wordlist,
            custom_words=custom_list,
            max_words=max_words,
        )
    )

    if format == "json":
        import json
        console.print(json.dumps(res, indent=2))
        return

    _render_fuzz_results(res, "Directory Fuzzing Results")


@app.command("files")
def fuzz_files(
    target: str = typer.Argument(..., help="Base URL to fuzz files on"),
    extensions: str = typer.Option(".json,.php,.txt,.bak,.env", "--extensions", "-e", help="Comma-separated extensions"),
    wordlist: Optional[str] = typer.Option(None, "--wordlist", "-w", help="Custom wordlist name or path"),
    words: Optional[str] = typer.Option(None, "--words", help="Comma-separated custom words"),
    max_words: int = typer.Option(50, "--max-words", "-m", help="Maximum words to probe"),
    concurrency: int = typer.Option(10, "--concurrency", "-c", help="Concurrent requests"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Timeout per request"),
    format: str = typer.Option("table", "--format", "-f", help="Output format: table or json"),
):
    """Fuzz files by combining wordlist entries with target extensions."""
    engine = FuzzingEngine(timeout=timeout, concurrency=concurrency)
    ext_list = [ext.strip() if ext.strip().startswith(".") else f".{ext.strip()}" for ext in extensions.split(",") if ext.strip()]
    custom_list = [w.strip() for w in words.split(",") if w.strip()] if words else None

    console.print(f"[bold cyan]Fuzzing files with extensions {ext_list} on {target}...[/bold cyan]")
    res = asyncio.run(
        engine.fuzz(
            base_url=target,
            mode="EXT",
            wordlist_name=wordlist,
            custom_words=custom_list,
            extensions=ext_list,
            max_words=max_words,
        )
    )

    if format == "json":
        import json
        console.print(json.dumps(res, indent=2))
        return

    _render_fuzz_results(res, "File Discovery Results")


@app.command("extensions")
def fuzz_extensions(
    target: str = typer.Argument(..., help="Base URL to test extensions against"),
    path: str = typer.Option("index", "--path", "-p", help="Base file name to probe with different extensions"),
    extensions: str = typer.Option(".php,.html,.json,.txt,.bak,.old,.env,.zip", "--extensions", "-e", help="Extensions"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Timeout per request"),
):
    """Probe an individual resource path across multiple extension variants."""
    engine = FuzzingEngine(timeout=timeout)
    ext_list = [ext.strip() if ext.strip().startswith(".") else f".{ext.strip()}" for ext in extensions.split(",") if ext.strip()]

    console.print(f"[bold cyan]Probing extension variants for '{path}' on {target}...[/bold cyan]")
    res = asyncio.run(
        engine.fuzz(
            base_url=target,
            mode="EXT",
            custom_words=[path],
            extensions=ext_list,
            max_words=len(ext_list),
        )
    )

    _render_fuzz_results(res, f"Extension Probing: {path}")


@app.command("vhosts")
def fuzz_vhosts(
    target: str = typer.Argument(..., help="Base URL or IP address"),
    domain: str = typer.Option(..., "--domain", "-d", help="Base domain to construct host headers (e.g. example.com)"),
    wordlist: Optional[str] = typer.Option(None, "--wordlist", "-w", help="Custom wordlist name or path"),
    max_words: int = typer.Option(50, "--max-words", "-m", help="Maximum vhost candidates to probe"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Timeout per request"),
):
    """Fuzz HTTP Host headers to detect virtual host routing."""
    engine = FuzzingEngine(timeout=timeout)

    console.print(f"[bold cyan]Fuzzing virtual hosts on {target} for domain {domain}...[/bold cyan]")
    res = asyncio.run(
        engine.fuzz(
            base_url=target,
            mode="VHOST",
            vhost_domain=domain,
            wordlist_name=wordlist,
            max_words=max_words,
        )
    )

    _render_fuzz_results(res, f"Virtual Host Fuzzing: {domain}")


@app.command("parameters")
def fuzz_parameters(
    target: str = typer.Argument(..., help="Target URL endpoint to fuzz query parameters on"),
    wordlist: Optional[str] = typer.Option(None, "--wordlist", "-w", help="Custom wordlist name or path"),
    max_words: int = typer.Option(50, "--max-words", "-m", help="Maximum parameter names to test"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Timeout per request"),
):
    """Fuzz HTTP query parameters to discover hidden input processing."""
    engine = FuzzingEngine(timeout=timeout)

    console.print(f"[bold cyan]Fuzzing query parameters on {target}...[/bold cyan]")
    res = asyncio.run(
        engine.fuzz(
            base_url=target,
            mode="PARAM",
            wordlist_name=wordlist,
            max_words=max_words,
        )
    )

    _render_fuzz_results(res, "Parameter Discovery Results")


@app.command("calibrate")
def calibrate_wildcard(
    target: str = typer.Argument(..., help="Base URL to test for wildcard / soft-404 behavior"),
    timeout: float = typer.Option(3.0, "--timeout", "-t", help="Timeout per request"),
):
    """Send randomized non-existent probes to establish baseline wildcard response behavior."""
    engine = FuzzingEngine(timeout=timeout)

    console.print(f"[bold cyan]Calibrating wildcard response on {target}...[/bold cyan]")
    calib = asyncio.run(engine.calibrate_wildcard(target))

    table = Table(title="Wildcard Calibration Baseline", border_style="cyan")
    table.add_column("Property", style="bold white")
    table.add_column("Observed Value", style="bold green")

    status_str = "[bold red]YES (Wildcard/Soft-404 Active)[/bold red]" if calib.get("has_wildcard") else "[bold green]NO (Clean 404 Behavior)[/bold green]"
    table.add_row("Wildcard Active", status_str)
    table.add_row("Baseline HTTP Status", str(calib.get("baseline_status")))
    table.add_row("Baseline Response Size", f"{calib.get('baseline_size', 0)} bytes")
    table.add_row("Calibration Probe URL", calib.get("wildcard_url", "N/A"))

    console.print(table)


def _render_fuzz_results(res: dict, title: str):
    calib = res.get("wildcard_calibration", {})
    wildcard_note = "[yellow]Wildcard Active (Filtered)[/yellow]" if calib.get("has_wildcard") else "[green]Clean 404[/green]"

    console.print(Panel(
        f"[bold white]Target:[/bold white] {res.get('base_url')}\n"
        f"[bold white]Mode:[/bold white] {res.get('mode')} | "
        f"[bold white]Requests Sent:[/bold white] {res.get('requests_sent')} | "
        f"[bold white]Elapsed:[/bold white] {res.get('elapsed_seconds')}s\n"
        f"[bold white]Wildcard Behavior:[/bold white] {wildcard_note}\n"
        f"[bold white]Discoveries:[/bold white] [bold green]{res.get('discoveries_count', 0)}[/bold green]",
        title=f"[bold cyan]{title}[/bold cyan]",
        border_style="cyan",
    ))

    discoveries = res.get("discoveries", [])
    if not discoveries:
        console.print("[dim]No valid endpoints or resources discovered above calibration threshold.[/dim]")
        return

    table = Table(title="Discovered Resources", border_style="green")
    table.add_column("Discovered URL / Resource", style="bold cyan")
    table.add_column("Status", style="bold yellow")
    table.add_column("Size", style="white")
    table.add_column("Word / Candidate", style="magenta")

    for d in discoveries[:50]:
        table.add_row(
            d.get("url", d.get("path", "")),
            str(d.get("status_code", "")),
            f"{d.get('content_length', 0)}B",
            d.get("word", ""),
        )

    console.print(table)
