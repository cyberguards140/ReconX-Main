"""ReconX CLI — Evidence Provenance and Artifact Commands."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sqlalchemy import desc, select

from reconx.core.database.models import Project, User
from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.models import AttackSurfaceEvidenceLink, AttackSurfaceNode

app = typer.Typer(help="Evidence Artifacts and Provenance Tracing")
console = Console()


async def _get_project_id(db, project_id: Optional[str]) -> str:
    if project_id:
        return project_id
    proj = await db.scalar(select(Project).order_by(Project.created_at.desc()))
    if not proj:
        user = await db.scalar(select(User).order_by(User.created_at.asc()))
        if not user:
            import hashlib
            user = User(
                username="admin",
                email="admin@reconx.local",
                password_hash=hashlib.sha256(b"admin").hexdigest(),
                role="admin",
                is_active=True,
            )
            db.add(user)
            await db.flush()
        new_proj = Project(name="Default Workspace", owner_id=user.id)
        db.add(new_proj)
        await db.commit()
        await db.refresh(new_proj)
        return new_proj.id
    return proj.id


@app.command("list")
def list_evidence(
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
    limit: int = typer.Option(50, "--limit", "-m", help="Maximum evidence links to list"),
):
    """List recorded evidence artifacts and linked attack surface entities."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            stmt = (
                select(AttackSurfaceEvidenceLink)
                .where(AttackSurfaceEvidenceLink.project_id == pid)
                .order_by(desc(AttackSurfaceEvidenceLink.created_at))
                .limit(limit)
            )
            res = await db.execute(stmt)
            links = res.scalars().all()

            if not links:
                console.print("[yellow]No evidence records found for this project.[/yellow]")
                return

            table = Table(title=f"Evidence Provenance Links ({len(links)})", border_style="cyan")
            table.add_column("Evidence ID", style="bold cyan")
            table.add_column("Source Tool", style="bold green")
            table.add_column("Strength", style="yellow")
            table.add_column("Node ID", style="dim")
            table.add_column("Recorded At", style="dim white")

            for l in links:
                table.add_row(
                    l.evidence_id[:24],
                    l.source_system,
                    l.strength,
                    (l.node_id or "N/A")[:12],
                    l.created_at.strftime("%Y-%m-%d %H:%M") if l.created_at else "N/A",
                )
            console.print(table)

    asyncio.run(_run())


@app.command("show")
def show_evidence(
    evidence_id: str = typer.Argument(..., help="Evidence ID to inspect"),
    project_id: Optional[str] = typer.Option(None, "--project", "-p", help="Project ID"),
):
    """Display provenance details and raw metadata for a specific evidence link."""
    async def _run():
        async with async_session_factory() as db:
            pid = await _get_project_id(db, project_id)
            stmt = select(AttackSurfaceEvidenceLink).where(
                AttackSurfaceEvidenceLink.project_id == pid,
                AttackSurfaceEvidenceLink.evidence_id.ilike(f"%{evidence_id}%"),
            )
            res = await db.execute(stmt)
            link = res.scalars().first()

            if not link:
                console.print(f"[red]Evidence artifact '{evidence_id}' not found.[/red]")
                return

            meta = json.loads(link.metadata_json) if link.metadata_json else {}

            console.print(Panel(
                f"[bold white]Evidence ID:[/bold white] {link.evidence_id}\n"
                f"[bold white]Project ID:[/bold white] {link.project_id}\n"
                f"[bold white]Source Tool:[/bold white] {link.source_system}\n"
                f"[bold white]Strength:[/bold white] {link.strength}\n"
                f"[bold white]Linked Node ID:[/bold white] {link.node_id or 'None'}\n"
                f"[bold white]Linked Edge ID:[/bold white] {link.edge_id or 'None'}\n"
                f"[bold white]Recorded At:[/bold white] {link.created_at}\n\n"
                f"[bold cyan]Provenance Metadata:[/bold cyan]\n"
                f"{json.dumps(meta, indent=2)}",
                title="[bold green]Evidence Provenance Dossier[/bold green]",
                border_style="green",
            ))

    asyncio.run(_run())


# --- Stage 49 Unified Evidence Management Subcommands ---

@app.command("unified-sync")
def unified_sync(
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Index cross-stage evidence (Stages 6–48) into the unified Stage 49 index."""
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    cnt = UnifiedWorkflowOrchestrator().evidence.sync_cross_stage_evidence(workspace_id=workspace)
    payload = {"indexed": cnt, "workspace_id": workspace}
    if json_out:
        print(json.dumps(payload, indent=2))
        return
    console.print(f"Indexed {cnt} cross-stage evidence records in workspace '{workspace}'.")


@app.command("unified-verify")
def unified_verify(
    workspace: str = typer.Option("default", "--workspace"),
    evidence_id: Optional[str] = typer.Option(None, "--id"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Verify SHA-256 integrity of indexed evidence artifacts."""
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    ev_mgr = UnifiedWorkflowOrchestrator().evidence
    res = ev_mgr.verify_integrity(evidence_id, workspace_id=workspace) if evidence_id else ev_mgr.verify_workspace(workspace)
    if json_out:
        print(json.dumps(res, indent=2, default=str))
        return
    console.print(res)


@app.command("unified-list")
def unified_list(
    workspace: str = typer.Option("default", "--workspace"),
    limit: int = typer.Option(50, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List unified Stage 49 evidence records cleanly."""
    from reconx.core.unified_workflow import UnifiedWorkflowOrchestrator

    rows = UnifiedWorkflowOrchestrator().repo.list_table("wf49_evidence_index", workspace_id=workspace, limit=limit)
    if json_out:
        print(json.dumps({"evidence": rows, "total": len(rows)}, indent=2, default=str))
        return
    console.print(f"Unified evidence count in '{workspace}': {len(rows)}")

