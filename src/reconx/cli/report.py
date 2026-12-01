"""ReconX CLI — Comprehensive Reconnaissance Reporting Commands."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sqlalchemy import select

from reconx.core.database.models import Project
from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.models import AttackSurfaceNode
from reconx.core.recon.recon_reporter import ReconnaissanceReportGenerator

app = typer.Typer(help="Multi-Format Reconnaissance Dossiers and Intelligence Reports")
console = Console()


async def _compile_project_recon_data(db, project_id: str, target: Optional[str] = None) -> dict[str, Any]:
    """Compile multi-domain project intelligence from attack surface graph."""
    graph = AttackSurfaceGraph(db)
    surface = await graph.get_attack_surface(project_id, limit=2000)

    subdomains = []
    ips = []
    ports = []
    services = []
    endpoints = []
    technologies = []
    js_assets = []
    fuzzing_disc = []

    for n in surface.get("nodes", []):
        etype = n.get("entity_type")
        val = n.get("value")
        meta = n.get("metadata", {})

        if etype == "SUBDOMAIN":
            subdomains.append(val)
        elif etype == "IP":
            ips.append(val)
        elif etype == "PORT":
            ports.append({"port": meta.get("port", val), "protocol": meta.get("protocol", "tcp"), "service": meta.get("service", "unknown"), "banner": meta.get("banner", "")})
        elif etype == "SERVICE":
            services.append({"name": val, **meta})
        elif etype == "ENDPOINT":
            endpoints.append({"url": val, "path": meta.get("path", val), "method": meta.get("method", "GET")})
        elif etype == "TECHNOLOGY":
            technologies.append({"name": meta.get("name", val), "category": meta.get("category", "General"), "confidence": n.get("confidence_level", "CONFIRMED")})
        elif etype == "ASSET" and "js" in val.lower():
            js_assets.append(meta)

    # Determine resolved target
    resolved_target = target
    if not resolved_target:
        domains = [n.get("value") for n in surface.get("nodes", []) if n.get("entity_type") == "DOMAIN"]
        resolved_target = domains[0] if domains else "ReconX Target"

    return {
        "target": resolved_target,
        "project_id": project_id,
        "subdomains": subdomains,
        "ips": ips,
        "dns_records": [],
        "ports": ports,
        "services": services,
        "tls_info": [],
        "endpoints": endpoints,
        "forms": [],
        "parameters": [],
        "technologies": technologies,
        "web_origins": [],
        "cookies": [],
        "security_headers": {},
        "robots_paths": [],
        "javascript_assets": js_assets,
        "fuzzing_discoveries": fuzzing_disc,
    }


@app.command("generate")
def generate_report(
    target: Optional[str] = typer.Option(None, "--target", "-t", help="Target domain or identifier"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    format: str = typer.Option("markdown", "--format", "-f", help="Format: markdown, json, csv, html, all"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file path (default: stdout or auto-named)"),
):
    """Generate technical reconnaissance dossiers in Markdown, JSON, CSV, or HTML."""
    async def _run():
        async with async_session_factory() as db:
            if not project_id:
                proj = await db.scalar(select(Project).order_by(Project.created_at.desc()))
                pid = proj.id if proj else "default-workspace"
            else:
                pid = project_id

            data = await _compile_project_recon_data(db, pid, target=target)

            fmt = format.lower().strip()
            content = ""
            filename = output

            if fmt in ("md", "markdown"):
                content = ReconnaissanceReportGenerator.generate_markdown_report(data)
                if not filename and output:
                    filename = output
            elif fmt == "json":
                content = ReconnaissanceReportGenerator.generate_json_report(data)
            elif fmt == "csv":
                csv_map = ReconnaissanceReportGenerator.generate_csv_reports(data)
                content = csv_map.get("subdomains.csv", "")
            elif fmt == "html":
                content = ReconnaissanceReportGenerator.generate_html_report(data)
            elif fmt == "all":
                content = ReconnaissanceReportGenerator.generate_markdown_report(data)
            else:
                console.print(f"[red]Unsupported format: {format}. Use 'markdown', 'json', 'csv', or 'html'.[/red]")
                return

            if filename:
                out_path = Path(filename).resolve()
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(content, encoding="utf-8")
                console.print(f"[bold green]Report successfully written to {out_path}[/bold green]")
            else:
                console.print(content)

    asyncio.run(_run())


@app.command("export")
def export_report(
    target: Optional[str] = typer.Option(None, "--target", "-t", help="Target domain"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    format: str = typer.Option("json", "--format", "-f", help="Format: json or csv"),
    output: str = typer.Option(..., "--output", "-o", help="Destination file path"),
):
    """Export project reconnaissance findings to file."""
    generate_report(target=target, project_id=project_id, format=format, output=output)


@app.command("formats")
def list_formats():
    """List supported reconnaissance report output formats."""
    table = Table(title="Supported Report Formats", border_style="cyan")
    table.add_column("Format", style="bold green")
    table.add_column("Extension", style="cyan")
    table.add_column("Description", style="white")

    table.add_row("markdown", ".md", "Executive and technical Markdown reconnaissance dossier")
    table.add_row("json", ".json", "Machine-readable comprehensive JSON attack surface payload")
    table.add_row("csv", ".csv", "Comma-separated structured asset lists (subdomains, IPs, ports)")
    table.add_row("html", ".html", "Self-contained interactive HTML reconnaissance report")

    console.print(table)


# --- Stage 49 Unified Reporting Subcommands ---

@app.command("unified-generate")
def unified_generate(
    target: str = typer.Option("*", "--target"),
    workspace: str = typer.Option("default", "--workspace"),
    report_type: str = typer.Option("executive_intelligence", "--type"),
    fmt: str = typer.Option("json", "--format"),
    exclude: Optional[str] = typer.Option(None, "--exclude-sections"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Generate and persist a unified Stage 49 redacted report (types A–I, json/markdown/html/csv/burp_xml)."""
    from reconx.core.unified_workflow import (
        ReportCustomizationContract,
        ReportFormat,
        ReportType,
        UnifiedWorkflowOrchestrator,
    )

    excl = [s.strip() for s in (exclude or "").split(",") if s.strip()]
    spec = ReportCustomizationContract(
        workspace_id=workspace,
        target_scope=target,
        report_type=ReportType(report_type),
        output_format=ReportFormat(fmt),
        exclude_sections=excl,
    )
    rec, rendered = UnifiedWorkflowOrchestrator().reporting.generate_and_persist(spec)
    if json_out:
        print(json.dumps({"report": rec.model_dump(mode="json"), "preview": rendered[:1000]}, indent=2, default=str))
        return
    console.print(f"Generated report {rec.report_id} ({rec.output_format.value}) sha256={rec.content_sha256[:16]}...")


@app.command("unified-verify")
def unified_report_verify(
    report_id: str = typer.Argument(..., help="Report ID to verify SHA-256"),
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Verify SHA-256 integrity of a stored Stage 49 report."""
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    res = UnifiedWorkflowOrchestrator().reporting.verify_report_integrity(report_id, workspace_id=workspace)
    if json_out:
        print(json.dumps(res, indent=2))
        return
    console.print(res)

