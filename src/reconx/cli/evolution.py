"""
ReconX Stage 45 — Historical Asset Comparison, Change Detection & Evolution CLI (`reconx evolution`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.evolution import (
    EVOLUTION_PROFILES,
    MANDATORY_EVOLUTION_GUARDS,
    evolution_service,
    get_stage45_parameter_schema,
)
from reconx.core.evolution.security import redact_secrets_from_text, validate_safe_export_path

app = typer.Typer(help="Historical Asset Comparison, Change Detection & Attack Surface Evolution (Stage 45)")
console = Console()


def _emit_json(payload: Any) -> None:
    print(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


def _parse_set_overrides(pairs: List[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for item in pairs:
        if "=" not in item:
            raise typer.BadParameter(f"Invalid --set override '{item}'; expected KEY=VALUE.")
        k, v = item.split("=", 1)
        k = k.strip()
        raw = v.strip()
        low = raw.lower()
        if low in ("true", "on", "yes", "1"):
            parsed: Any = True
        elif low in ("false", "off", "no", "0"):
            parsed = False
        else:
            try:
                parsed = int(raw)
            except ValueError:
                try:
                    parsed = float(raw)
                except ValueError:
                    parsed = raw
        out[k] = parsed
    return out


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List Stage 45 evolution profiles, mandatory guards, and universal parameter schema."""
    schema = get_stage45_parameter_schema()
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in EVOLUTION_PROFILES.items()},
        "mandatory_guards": sorted(MANDATORY_EVOLUTION_GUARDS),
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
    t = Table(title="Stage 45 Evolution Profiles")
    t.add_column("Profile", style="cyan")
    t.add_column("Description")
    for k, v in EVOLUTION_PROFILES.items():
        t.add_row(k, v["description"])
    console.print(t)


@app.command("overview")
def cmd_overview(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """View Stage 45 overview metrics across snapshots, presence states, deltas and open assessments."""
    ov = evolution_service.get_overview(workspace_id=workspace)
    if json_out:
        _emit_json(ov)
        return
    t = Table(title=f"Stage 45 Evolution Overview — workspace={workspace}")
    t.add_column("Metric", style="cyan")
    t.add_column("Value")
    for k, v in ov.items():
        t.add_row(str(k), str(v))
    console.print(t)


@app.command("snapshots")
def cmd_snapshots(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: Optional[str] = typer.Option(None, "--target"),
    completeness: Optional[str] = typer.Option(None, "--completeness"),
    limit: int = typer.Option(50, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List captured and reconstructed historical snapshots with completeness states."""
    snaps = evolution_service.list_snapshots(
        workspace_id=workspace,
        target_scope=target,
        completeness_state=completeness,
        limit=limit,
    )
    if json_out:
        _emit_json([s.model_dump(mode="json") for s in snaps])
        return
    t = Table(title=f"Historical Snapshots ({len(snaps)})")
    t.add_column("Snapshot ID", style="cyan")
    t.add_column("Target")
    t.add_column("Completeness")
    t.add_column("Entities")
    t.add_column("Relationships")
    t.add_column("Reconstructed")
    for s in snaps:
        t.add_row(
            s.snapshot_id,
            s.target_scope,
            s.completeness_state.value,
            str(s.entity_count),
            str(s.relationship_count),
            "yes" if s.is_reconstructed else "no",
        )
    console.print(t)


@app.command("snapshot-detail")
def cmd_snapshot_detail(
    snapshot_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect a snapshot's execution context, source health, completeness & entity preview."""
    try:
        detail = evolution_service.get_snapshot_detail(snapshot_id, workspace_id=workspace)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if not detail:
        console.print(f"[red]Snapshot '{snapshot_id}' not found in workspace '{workspace}'.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(detail)
        return
    snap = detail["snapshot"]
    console.print(
        f"[cyan]{snap['snapshot_id']}[/cyan] target={snap['target_scope']} "
        f"completeness={snap['completeness_state']} entities={detail['entities_count']} rels={detail['relationships_count']}"
    )


@app.command("capture")
def cmd_capture(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: str = typer.Option("default", "--target"),
    status: str = typer.Option("completed", "--status"),
    scope_ref: str = typer.Option("default", "--scope-ref"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Capture or reconstruct a Stage 45 snapshot from ReconX's database records."""
    snap = evolution_service.create_snapshot(
        workspace_id=workspace,
        target_scope=target,
        collection_status=status,
        scope_definition_ref=scope_ref,
    )
    if json_out:
        _emit_json(snap.model_dump(mode="json"))
        return
    console.print(
        f"Captured snapshot [cyan]{snap.snapshot_id}[/cyan] completeness={snap.completeness_state.value} "
        f"entities={snap.entity_count} relationships={snap.relationship_count}"
    )


@app.command("completeness")
def cmd_completeness(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect snapshot completeness states, source failures, rate-limits & reconstruct flags."""
    snaps = evolution_service.list_snapshots(workspace_id=workspace, limit=200)
    by_state: Dict[str, int] = {}
    issues: List[Dict[str, Any]] = []
    for s in snaps:
        st = s.completeness_state.value
        by_state[st] = by_state.get(st, 0) + 1
        if s.completeness_state.value != "complete":
            issues.append({
                "snapshot_id": s.snapshot_id,
                "state": st,
                "unavailable_tools": s.unavailable_tools,
                "rate_limited_providers": s.rate_limited_providers,
                "timed_out_sources": s.timed_out_sources,
                "is_reconstructed": s.is_reconstructed,
            })
    payload = {"workspace_id": workspace, "counts_by_state": by_state, "qualified_snapshots": issues}
    if json_out:
        _emit_json(payload)
        return
    console.print(f"Workspace [cyan]{workspace}[/cyan] completeness summary: {by_state}")


@app.command("compare")
def cmd_compare(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    baseline: Optional[str] = typer.Option(None, "--baseline", "-b"),
    current: Optional[str] = typer.Option(None, "--current", "-c"),
    profile: str = typer.Option("latest_compatible_diff", "--profile"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    complete_only: Optional[bool] = typer.Option(None, "--complete-only/--no-complete-only"),
    entity_focus: Optional[str] = typer.Option(None, "--entity-focus"),
    app_focus: Optional[str] = typer.Option(None, "--app-focus"),
    set_opt: List[str] = typer.Option([], "--set", help="Explicit Stage 45 parameter override KEY=VALUE."),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Compare two compatible historical snapshots (explicit or latest compatible)."""
    ov = _parse_set_overrides(set_opt)
    if complete_only is not None:
        ov["compare_complete_only"] = complete_only
    try:
        res = evolution_service.compare_snapshots(
            workspace_id=workspace,
            baseline_snapshot_id=baseline,
            current_snapshot_id=current,
            profile=profile,
            explicit_overrides=ov,
            dry_run=dry_run,
            entity_focus=entity_focus,
            app_focus=app_focus,
        )
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    cmp_d = res["comparison"]
    console.print(
        f"Comparison [cyan]{cmp_d['comparison_id']}[/cyan] compat={cmp_d['compatibility_status']} "
        f"dry_run={res['dry_run']} changes={cmp_d['total_changes']} "
        f"(new={cmp_d['new_assets_count']}, unobserved={cmp_d['no_longer_observed_count']}, "
        f"pot_absent={cmp_d['potentially_absent_count']}, conf_absent={cmp_d['confirmed_absent_count']}, "
        f"reappeared={cmp_d['reappeared_count']}, attr={cmp_d['attribute_changes_count']}, rel={cmp_d['relationship_changes_count']})"
    )


@app.command("changes")
def cmd_changes(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    comparison_id: Optional[str] = typer.Option(None, "--comparison-id"),
    family: Optional[str] = typer.Option(None, "--family"),
    change_type: Optional[str] = typer.Option(None, "--type"),
    entity_type: Optional[str] = typer.Option(None, "--entity-type"),
    priority: Optional[str] = typer.Option(None, "--priority"),
    query: Optional[str] = typer.Option(None, "--query", "-q"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Query detected historical change events across categories, entities and priorities."""
    res = evolution_service.query_changes(
        workspace_id=workspace,
        comparison_id=comparison_id,
        change_family=family,
        change_type=change_type,
        entity_type=entity_type,
        priority_class=priority,
        query=query,
        min_confidence=min_confidence,
        limit=limit,
    )
    if json_out:
        _emit_json({"total": res["total"], "items": [c.model_dump(mode="json") for c in res["items"]]})
        return
    t = Table(title=f"Historical Change Events ({res['total']})")
    t.add_column("Change ID", style="cyan")
    t.add_column("Family")
    t.add_column("Type")
    t.add_column("Entity")
    t.add_column("Priority")
    t.add_column("Conf")
    for ch in res["items"]:
        t.add_row(ch.change_id, ch.change_family.value, ch.change_type.value, ch.entity_value, ch.priority_class.value, f"{ch.confidence_score:.2f}")
    console.print(t)


@app.command("inspect")
def cmd_inspect(
    change_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect full attribute deltas, interval bounds, rationale and reversal history of a change event."""
    detail = evolution_service.get_change_detail(change_id, workspace_id=workspace)
    if not detail:
        console.print(f"[red]Change '{change_id}' not found.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(detail)
        return
    ch = detail["change"]
    console.print(f"[cyan]{ch['change_id']}[/cyan] {ch['change_type']} on {ch['entity_type']}={ch['entity_value']}")
    console.print(f"Priority: {ch['priority_class']} | Status: {ch['assessment_status']} | Confidence: {ch['confidence_score']}")
    console.print(f"Explanation: {ch['assessment_explanation']}")


@app.command("reverse")
def cmd_reverse(
    change_id: str = typer.Argument(...),
    status: str = typer.Option("reversed", "--status"),
    actor: str = typer.Option("cli-operator", "--actor"),
    rationale: str = typer.Option("Operator review", "--rationale"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Reversibly update a change assessment status without deleting immutable historical evidence."""
    try:
        res = evolution_service.reverse_assessment(
            change_id,
            workspace_id=workspace,
            new_status=status,
            actor=actor,
            rationale=rationale,
        )
    except (KeyError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    console.print(f"Change {change_id}: {res['previous_status']} -> {res['new_status']} (rev_id={res['rev_id']})")


@app.command("timeline")
def cmd_timeline(
    entity: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """View chronological timeline for an entity preserving observation, collection & assessment times."""
    tl = evolution_service.get_entity_timeline(entity, workspace_id=workspace, limit=limit)
    if json_out:
        _emit_json(tl)
        return
    console.print(
        f"Timeline for [cyan]{entity}[/cyan] events={tl['observation_events_count']} "
        f"reappearances={tl['reappearance_count']} first_obs={tl['first_observed']} last_obs={tl['last_observed']}"
    )
    for ev in tl["timeline"]:
        console.print(f"  {ev['collected_at']} | {ev['event_kind']} | obs={ev['observed_at']} | {ev['summary']}")


@app.command("graph-delta")
def cmd_graph_delta(
    comparison_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect historical attack-surface graph delta (added/unobserved/restored nodes & edges)."""
    gd = evolution_service.get_graph_delta(comparison_id, workspace_id=workspace)
    if not gd:
        console.print(f"[red]Graph delta for '{comparison_id}' not found.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(gd)
        return
    console.print(
        f"Graph Delta {gd['gdelta_id']} | added_nodes={len(gd['added_nodes'])} "
        f"unobserved_nodes={len(gd['no_longer_observed_nodes'])} reappeared={len(gd['reappeared_nodes'])} "
        f"added_edges={len(gd['added_edges'])} changed_edges={len(gd['changed_edges'])} "
        f"unobserved_edges={len(gd['no_longer_observed_edges'])} restored_edges={len(gd['restored_edges'])}"
    )


@app.command("backfill")
def cmd_backfill(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    target: str = typer.Option("default", "--target"),
    profile: str = typer.Option("dry_run_backfill", "--profile"),
    dry_run: bool = typer.Option(True, "--dry-run/--apply"),
    resume: Optional[str] = typer.Option(None, "--resume"),
    set_opt: List[str] = typer.Option([], "--set"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Manually trigger or dry-run a bounded reconstructed historical backfill job."""
    ov = _parse_set_overrides(set_opt)
    job = evolution_service.run_backfill(
        workspace_id=workspace,
        target_scope=target,
        profile=profile,
        dry_run=dry_run,
        explicit_overrides=ov,
        resume_job_id=resume,
    )
    if json_out:
        _emit_json(job.model_dump(mode="json"))
        return
    console.print(
        f"Backfill job [cyan]{job.job_id}[/cyan] status={job.status} dry_run={job.dry_run} "
        f"items={job.processed_items}/{job.total_items} changes={job.changes_detected}"
    )


@app.command("jobs")
def cmd_jobs(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List Stage 45 historical backfill & comparison jobs."""
    jobs = evolution_service.list_jobs(workspace_id=workspace)
    if json_out:
        _emit_json([j.model_dump(mode="json") for j in jobs])
        return
    for j in jobs:
        console.print(f"{j.job_id} | {j.profile} | {j.status} | dry_run={j.dry_run} | items={j.processed_items}/{j.total_items}")


@app.command("cancel")
def cmd_cancel(job_id: str = typer.Argument(...)) -> None:
    """Cancel an active Stage 45 backfill job."""
    if not evolution_service.cancel_job(job_id):
        console.print(f"[red]Job '{job_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"Cancelled Stage 45 job {job_id}.")


@app.command("export")
def cmd_export(
    fmt: str = typer.Option("json", "--fmt"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export secret-redacted evolution report in JSON, Markdown, HTML or CSV."""
    txt = evolution_service.export_report(workspace_id=workspace, fmt=fmt)
    if out:
        safe = validate_safe_export_path(str(out))
        safe.write_text(txt, encoding="utf-8")
        console.print(f"Exported sanitized {fmt} evolution report to {safe}")
        return
    print(txt)
