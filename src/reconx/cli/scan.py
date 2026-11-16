import asyncio

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import select

from reconx.core.database.models import Scan
from reconx.core.database.session import async_session_factory
from reconx.core.tools.registry import tool_registry

app = typer.Typer(help="Manage reconnaissance scans")
console = Console()


@app.command("list")
def list_scans():
    """List recent scans."""

    async def _run():
        async with async_session_factory() as session:
            scans = (
                await session.scalars(select(Scan).order_by(Scan.created_at.desc()).limit(20))
            ).all()
            table = Table(title="Recent Scans")
            table.add_column("Scan ID", style="cyan")
            table.add_column("Profile", style="green")
            table.add_column("Status", style="yellow")
            table.add_column("Created", style="white")

            for s in scans:
                table.add_row(s.id[:8] + "...", s.profile, s.status, str(s.created_at)[:19])
            console.print(table)

    asyncio.run(_run())


@app.command("quick")
def quick_scan(target: str, tool: str = "httpx"):
    """Quickly run an individual tool against a target from the CLI."""
    from urllib.parse import urlsplit

    from reconx.core.scope import TargetValidationError, normalize_target
    from reconx.core.utils.http_client import is_private_ip

    try:
        norm = normalize_target(target)
    except TargetValidationError as e:
        console.print(f"[bold red]Invalid target '{target}': {e}[/bold red]")
        return

    if norm.target_type == "url":
        host = urlsplit(norm.value).hostname or ""
    else:
        host = norm.value.split("/")[0].split(":")[0]
    if is_private_ip(host) or host.lower() in ("localhost", "0.0.0.0", "::1"):  # nosec B104
        console.print(
            f"[bold red]Target address '{target}' is restricted (internal/loopback/metadata). Execution blocked.[/bold red]"
        )
        return

    adapter = tool_registry.get_adapter(tool)
    if not adapter:
        console.print(f"[bold red]Tool '{tool}' not found in registry.[/bold red]")
        return
    if getattr(adapter, "is_retired", False):
        console.print(
            f"[bold red]Tool '{tool}' is retired from ReconX: vulnerability scanning is excluded from the pure reconnaissance platform.[/bold red]"
        )
        return

    async def _run():
        console.print(f"[bold blue]Executing {tool} against {target}...[/bold blue]")
        res = await adapter.run(
            target, timeout=60, on_stdout=lambda line: console.print(line, end="")
        )
        assets = adapter.normalize_assets(res.stdout, target)
        findings = adapter.normalize_findings(res.stdout, target)
        console.print(
            f"\n[bold green]Scan finished ({res.duration_seconds:.2f}s):[/bold green] {len(assets)} assets, {len(findings)} findings."
        )

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor() as pool:
            pool.submit(asyncio.run, _run()).result()
    else:
        asyncio.run(_run())
