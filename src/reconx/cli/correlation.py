"""
ReconX Stage 44 — Cross-Source Intelligence Correlation CLI (`reconx correlation`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.correlation import (
    CORRELATION_PROFILES,
    GraphQueryParams,
    correlation_service,
    get_stage44_parameter_schema,
)
from reconx.core.correlation.security import redact_secrets_from_text, validate_safe_export_path

app = typer.Typer(help="Cross-Source Intelligence Correlation & Unified Relationship Analysis (Stage 44)")
console = Console()


def _emit_json(payload) -> None:
    print(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List Stage 44 correlation profiles and universal parameter schema summary."""
    schema = get_stage44_parameter_schema()
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in CORRELATION_PROFILES.items()},
        "schema_summary": {
            "tool_id": schema.tool_id,
            "version": schema.version,
            "total_parameters": schema.total_parameters,
            "boolean_count": schema.boolean_count,
            "non_boolean_count": schema.non_boolean_count,
            "groups": schema.groups,
        },
    }
    if json_out:
        _emit_json(payload)
        return
    t = Table(title="Stage 44 Correlation Profiles")
    t.add_column("Profile", style="cyan")
    t.add_column("Description")
    for k, v in CORRELATION_PROFILES.items():
        t.add_row(k, v["description"])
    console.print(t)


@app.command("overview")
def cmd_overview(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """View correlation metrics across relationships, evidence, conflicts, rules and jobs."""
    ov = correlation_service.get_overview(workspace_id=workspace)
    if json_out:
        _emit_json(ov)
        return
    t = Table(title=f"Stage 44 Overview — workspace={workspace}")
    t.add_column("Metric", style="cyan")
    t.add_column("Value")
    for k, v in ov.items():
        t.add_row(str(k), str(v))
    console.print(t)


@app.command("rules")
def cmd_rules(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List registered correlation rules across all 13 categories."""
    rules = correlation_service.list_rules()
    if json_out:
        _emit_json([r.model_dump(mode="json") for r in rules])
        return
    t = Table(title=f"Correlation Rules ({len(rules)})")
    t.add_column("Rule ID", style="cyan")
    t.add_column("Category")
    t.add_column("Relationship")
    t.add_column("Enabled")
    for r in rules:
        t.add_row(r.rule_id, r.category.value, r.relationship_type.value, "ON" if r.enabled else "OFF")
    console.print(t)


@app.command("run")
def cmd_run(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    profile: str = typer.Option("incremental_strict", "--profile"),
    target: Optional[str] = typer.Option(None, "--target"),
    entity: Optional[str] = typer.Option(None, "--entity", help="Correlate focused entity value or canonical ID."),
    application: Optional[str] = typer.Option(None, "--application", help="Correlate focused application."),
    rule_groups: str = typer.Option("all", "--rule-groups", help="Comma-separated rule groups."),
    dry_run: bool = typer.Option(False, "--dry-run"),
    resume: Optional[str] = typer.Option(None, "--resume"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Run cross-source correlation across new, incremental or targeted observations."""
    ov = {"rule_groups": rule_groups}
    job = correlation_service.run_correlation(
        workspace_id=workspace,
        profile=profile,
        target_scope=target,
        dry_run=dry_run,
        entity_focus=entity,
        app_focus=application,
        resume_job_id=resume,
        explicit_overrides=ov,
    )
    if json_out:
        _emit_json(job.model_dump(mode="json"))
        return
    console.print(
        f"Job [cyan]{job.job_id}[/cyan] status={job.status} dry_run={job.dry_run} "
        f"inputs={job.total_inputs} rules={job.evaluated_rules} created={job.relationships_created} "
        f"updated={job.relationships_updated} conflicts={job.conflicts_detected}"
    )


@app.command("list")
def cmd_list(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    query: Optional[str] = typer.Option(None, "--query", "-q"),
    rel_type: Optional[str] = typer.Option(None, "--type"),
    epistemic: Optional[str] = typer.Option(None, "--epistemic"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    min_sources: Optional[int] = typer.Option(None, "--min-sources"),
    conflicts_only: bool = typer.Option(False, "--conflicts-only"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Search and list correlated relationships with provenance & confidence."""
    res = correlation_service.search(
        workspace_id=workspace,
        query=query,
        relationship_type=rel_type,
        epistemic_class=epistemic,
        min_confidence=min_confidence,
        min_independent_sources=min_sources,
        has_conflicts=True if conflicts_only else None,
        limit=limit,
    )
    if json_out:
        _emit_json({"total": res["total"], "items": [r.model_dump(mode="json") for r in res["items"]]})
        return
    t = Table(title=f"Correlated Relationships ({res['total']})")
    t.add_column("ID", style="cyan")
    t.add_column("Source")
    t.add_column("Type")
    t.add_column("Target")
    t.add_column("Epistemic")
    t.add_column("Conf")
    t.add_column("IndSrc")
    for r in res["items"]:
        t.add_row(r.relationship_id, r.source_value, r.relationship_type.value, r.target_value, r.epistemic_class.value, f"{r.confidence_score:.2f}", str(r.independent_source_count))
    console.print(t)


@app.command("inspect")
def cmd_inspect(
    relationship_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect a relationship's evidence, confidence math, source corroboration & history."""
    detail = correlation_service.get_relationship(relationship_id, workspace_id=workspace)
    if not detail:
        console.print(f"[red]Relationship '{relationship_id}' not found.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(detail)
        return
    rel = detail["relationship"]
    console.print(f"[cyan]{rel['relationship_id']}[/cyan]: {rel['source_value']} -[{rel['relationship_type']}]-> {rel['target_value']}")
    console.print(f"Epistemic: {rel['epistemic_class']} | Confidence: {rel['confidence_score']} ({rel['confidence_label']}) | Independent Sources: {rel['independent_source_count']}")
    console.print(f"Explanation: {rel['explanation']}")
    console.print(f"Evidence items: {len(detail['evidence'])} | Assessments: {len(detail['assessments'])} | History events: {len(detail['history'])}")


@app.command("graph")
def cmd_graph(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    seed: Optional[str] = typer.Option(None, "--seed"),
    depth: int = typer.Option(2, "--depth"),
    max_nodes: int = typer.Option(100, "--max-nodes"),
    include_tools: bool = typer.Option(False, "--include-tools"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect bounded relationship neighborhood graph."""
    res = correlation_service.query_graph(
        GraphQueryParams(workspace_id=workspace, seed_canonical_id=seed, max_depth=depth, max_nodes=max_nodes, include_tool_ecosystem=include_tools)
    )
    if json_out:
        _emit_json(res)
        return
    console.print(f"Graph nodes={res['nodes_count']} edges={res['edges_count']} depth<={res['depth_limit']} truncated={res['truncated']}")


@app.command("conflicts")
def cmd_conflicts(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    state: Optional[str] = typer.Option(None, "--state"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List cross-source conflicts preserved without destroying raw evidence."""
    items = correlation_service.list_conflicts(workspace_id=workspace, resolution_state=state)
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in items])
        return
    for c in items:
        console.print(f"{c.conflict_id} | {c.conflict_kind} | {c.severity_class.value} | {c.resolution_state.value} | {', '.join(c.sources)}")


@app.command("resolve-conflict")
def cmd_resolve_conflict(
    conflict_id: str = typer.Argument(...),
    new_state: str = typer.Option("accepted_legitimate_variation", "--state"),
    rationale: str = typer.Option("CLI operator resolution", "--rationale"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Reversibly resolve or annotate a detected conflict while keeping original observations."""
    try:
        rec = correlation_service.resolve_conflict(conflict_id, workspace_id=workspace, new_state=new_state, rationale=rationale)
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(rec.model_dump(mode="json"))
        return
    console.print(f"Conflict {conflict_id}: {rec.previous_state.value} -> {rec.new_state.value} (resolution {rec.resolution_id})")


@app.command("history")
def cmd_history(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    relationship_id: Optional[str] = typer.Option(None, "--relationship"),
    compare: bool = typer.Option(False, "--compare"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """View historical relationship events or compare correlation graph snapshots."""
    if compare:
        diff = correlation_service.compare_snapshots(workspace_id=workspace)
        if json_out:
            _emit_json(diff)
            return
        console.print(diff["summary"])
        return
    evs = correlation_service.list_history(workspace_id=workspace, relationship_id=relationship_id)
    if json_out:
        _emit_json([e.model_dump(mode="json") for e in evs])
        return
    for e in evs[:50]:
        console.print(f"{e.recorded_at.isoformat()} | {e.event_type.value} | {e.relationship_id} | {e.reason}")


@app.command("jobs")
def cmd_jobs(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List historical correlation execution jobs."""
    jobs = correlation_service.list_jobs(workspace_id=workspace)
    if json_out:
        _emit_json([j.model_dump(mode="json") for j in jobs])
        return
    for j in jobs:
        console.print(f"{j.job_id} | {j.profile} | {j.status} | inputs={j.total_inputs} | rels+={j.relationships_created} | conflicts={j.conflicts_detected}")


@app.command("cancel")
def cmd_cancel(job_id: str = typer.Argument(...)) -> None:
    """Cancel an active correlation job."""
    if not correlation_service.cancel_job(job_id):
        console.print(f"[red]Job '{job_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"Cancelled correlation job {job_id}.")


@app.command("export")
def cmd_export(
    fmt: str = typer.Option("json", "--fmt"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export secret-redacted correlation report in JSON, Markdown, HTML or CSV."""
    txt = correlation_service.export_report(workspace_id=workspace, fmt=fmt)
    if out:
        safe = validate_safe_export_path(str(out))
        safe.write_text(txt, encoding="utf-8")
        console.print(f"Exported sanitized {fmt} report to {safe}")
        return
    print(txt)
