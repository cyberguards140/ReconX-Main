"""ReconX CLI: Web and HTTP Intelligence Commands."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from reconx.core.recon.web_enum import WebEnumerationEngine

app = typer.Typer(help="HTTP probing, headers, technologies, cookies, metadata, and robots")
console = Console()


@app.command("probe")
def web_probe(
    url: str = typer.Argument(..., help="Target URL or domain"),
    timeout: float = typer.Option(5.0, "--timeout", "-t", help="Timeout in seconds"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Deeply inspect web origin, HTTP headers, cookies, tech stack, and robots.txt."""

    async def _run():
        engine = WebEnumerationEngine(timeout=timeout)
        res = await engine.probe_url(url)
        if as_json:
            console.print(json.dumps(res, indent=2))
            return

        console.print(f"[bold cyan]Web Origin:[/bold cyan] {res.get('origin')}")
        console.print(f"[bold]Status Code:[/bold] {res.get('status_code')} | [bold]Title:[/bold] {res.get('title')}")
        console.print(f"[bold]Content-Type:[/bold] {res.get('content_type')} [dim]({res.get('content_length')} bytes)[/dim]")

        # Technologies
        techs = res.get("technologies", [])
        if techs:
            console.print(f"[bold green]Technologies Detected ({len(techs)}):[/bold green]")
            for t in techs:
                console.print(f"  • {t['name']} [dim]({t.get('category')})[/dim]")

        # Security Headers
        sec = res.get("security_headers", {})
        console.print("[bold cyan]Security Headers:[/bold cyan]")
        for h, v in sec.items():
            status = f"[green]{v}[/green]" if v else "[red]Missing[/red]"
            console.print(f"  • {h}: {status}")

    asyncio.run(_run())


@app.command("headers")
def web_headers(
    url: str = typer.Argument(..., help="Target URL"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Inspect HTTP response headers."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        headers = res.get("headers", {})
        if as_json:
            console.print(json.dumps(headers, indent=2))
            return

        table = Table(title=f"Response Headers: {url}")
        table.add_column("Header", style="cyan")
        table.add_column("Value", style="green")
        for k, v in headers.items():
            table.add_row(k, v)
        console.print(table)

    asyncio.run(_run())


@app.command("technologies")
def web_technologies(
    url: str = typer.Argument(..., help="Target URL"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Detect technologies, CMS, frameworks, and web servers."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        techs = res.get("technologies", [])
        if as_json:
            console.print(json.dumps({"url": url, "technologies": techs}, indent=2))
            return

        table = Table(title=f"Fingerprinted Technologies: {url}")
        table.add_column("Technology", style="green")
        table.add_column("Category", style="cyan")
        table.add_column("Confidence", style="magenta")

        for t in techs:
            table.add_row(t["name"], t.get("category", "General"), t.get("confidence", "HIGH"))
        console.print(table)

    asyncio.run(_run())


@app.command("cookies")
def web_cookies(
    url: str = typer.Argument(..., help="Target URL"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Inspect cookies and security flags (Secure, HttpOnly, SameSite)."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        cookies = res.get("cookies", [])
        if as_json:
            console.print(json.dumps({"url": url, "cookies": cookies}, indent=2))
            return

        table = Table(title=f"Cookies: {url}")
        table.add_column("Name", style="green")
        table.add_column("Secure", style="cyan")
        table.add_column("HttpOnly", style="cyan")
        table.add_column("SameSite", style="magenta")

        for c in cookies:
            table.add_row(c.get("name", ""), str(c.get("secure")), str(c.get("httponly")), str(c.get("samesite")))
        console.print(table)

    asyncio.run(_run())


@app.command("redirects")
def web_redirects(
    url: str = typer.Argument(..., help="Target URL"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Inspect redirect chain and final destination."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        if as_json:
            console.print(json.dumps({"initial_url": url, "final_url": res.get("target_url"), "status": res.get("status_code")}, indent=2))
            return

        console.print(f"Initial URL: {url}")
        console.print(f"Final Destination: [green]{res.get('target_url')}[/green]")
        console.print(f"Final Status: {res.get('status_code')}")

    asyncio.run(_run())


@app.command("metadata")
def web_metadata(
    url: str = typer.Argument(..., help="Target URL"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Extract HTML title, meta tags, and document properties."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        meta = res.get("meta_tags", {})
        if as_json:
            console.print(json.dumps({"title": res.get("title"), "meta_tags": meta}, indent=2))
            return

        console.print(f"[bold cyan]HTML Title:[/bold cyan] {res.get('title')}")
        table = Table(title="HTML Meta Tags")
        table.add_column("Name/Property", style="cyan")
        table.add_column("Content", style="green")
        for k, v in meta.items():
            table.add_row(k, v)
        console.print(table)

    asyncio.run(_run())


@app.command("robots")
def web_robots(
    url: str = typer.Argument(..., help="Target URL or domain"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Parse and inspect robots.txt paths."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        paths = res.get("robots_paths", [])
        if as_json:
            console.print(json.dumps({"url": url, "robots_paths": paths}, indent=2))
            return

        console.print(f"[bold cyan]Disallowed/Allowed robots.txt paths ({len(paths)}):[/bold cyan]")
        for p in paths:
            console.print(f"  • {p}")

    asyncio.run(_run())


@app.command("sitemap")
def web_sitemap(
    url: str = typer.Argument(..., help="Target URL or domain"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Parse sitemap.xml endpoints."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        sitemaps = res.get("sitemap_urls", [])
        if as_json:
            console.print(json.dumps({"url": url, "sitemaps": sitemaps}, indent=2))
            return

        console.print(f"[bold cyan]Sitemap URL endpoints ({len(sitemaps)}):[/bold cyan]")
        for sm in sitemaps:
            console.print(f"  • {sm}")

    asyncio.run(_run())


@app.command("methods")
def web_methods(
    url: str = typer.Argument(..., help="Target URL"),
    as_json: bool = typer.Option(False, "--json", "-j", help="Output as JSON"),
):
    """Query supported HTTP methods (OPTIONS)."""

    async def _run():
        engine = WebEnumerationEngine()
        res = await engine.probe_url(url)
        methods = res.get("http_methods", [])
        if as_json:
            console.print(json.dumps({"url": url, "allowed_methods": methods}, indent=2))
            return

        console.print(f"[bold cyan]Allowed HTTP Methods for {url}:[/bold cyan]")
        if methods:
            for m in methods:
                console.print(f"  • {m}")
        else:
            console.print("  [dim]OPTIONS request did not return Allow header[/dim]")

    asyncio.run(_run())
