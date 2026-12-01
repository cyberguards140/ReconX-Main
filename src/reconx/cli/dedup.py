"""
ReconX Stage 43 — Universal Deduplication & Intelligence Identity Management CLI (`reconx dedup`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.deduplication import (
    DEDUP_PROFILES,
    dedup_service,
    get_stage43_parameter_schema,
    redact_secrets_from_text,
    validate_safe_export_path,
)

app = typer.Typer(help="Universal Deduplication Engine & Intelligence Record Identity Management (Stage 43)")
console = Console()


def _emit_json(payload) -> None:
    print(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only.")) -> None:
    """List Stage 43 deduplication profiles and 52-parameter summary."""
    schema = get_stage43_parameter_schema()
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in DEDUP_PROFILES.items()},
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
    t = Table(title="Stage 43 Deduplication Profiles")
    t.add_column("Profile", style="cyan")
    t.add_column("Description")
    for k, v in DEDUP_PROFILES.items():
        t.add_row(k, v["description"])
    console.print(t)


@app.command("overview")
def cmd_overview(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """View canonical entity counts, duplicate associations, candidates, conflicts & job status."""
    ov = dedup_service.get_overview(workspace_id=workspace)
    if json_out:
        _emit_json(ov)
        return
    t = Table(title=f"Stage 43 Overview — workspace={workspace}")
    t.add_column("Metric", style="cyan")
    t.add_column("Value")
    for k, v in ov.items():
        t.add_row(str(k), json.dumps(v, default=str) if isinstance(v, dict) else str(v))
    console.print(t)


@app.command("entities")
def cmd_entities(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    entity_type: Optional[str] = typer.Option(None, "--type"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List canonical entities in a workspace."""
    items = dedup_service.list_entities(workspace_id=workspace, entity_type=entity_type, limit=limit)
    if json_out:
        _emit_json([e.model_dump(mode="json") for e in items])
        return
    t = Table(title=f"Canonical Entities ({len(items)})")
    t.add_column("Canonical ID", style="cyan")
    t.add_column("Type")
    t.add_column("Canonical Value")
    t.add_column("Sources", justify="right")
    t.add_column("Obs", justify="right")
    t.add_column("Agreement")
    for e in items:
        t.add_row(e.canonical_id, e.entity_type.value, e.canonical_value, str(e.distinct_source_count), str(e.observation_count), e.agreement_state.value)
    console.print(t)


@app.command("inspect")
def cmd_inspect(
    canonical_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect full canonical entity bundle including aliases, raw observations, decisions & conflicts."""
    bundle = dedup_service.get_entity(canonical_id, workspace_id=workspace)
    if not bundle:
        console.print(f"[red]Canonical entity '{canonical_id}' not found.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(bundle.model_dump(mode="json"))
        return
    console.print(f"[bold cyan]{bundle.entity.canonical_id}[/bold cyan] ({bundle.entity.entity_type.value}): {bundle.entity.canonical_value}")
    console.print(f"Sources={bundle.entity.distinct_source_count} Obs={bundle.entity.observation_count} Aliases={len(bundle.aliases)} Decisions={len(bundle.decisions)} Conflicts={len(bundle.conflicts)}")


@app.command("observations")
def cmd_observations(
    canonical_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List preserved immutable raw source observations for a canonical entity."""
    obs = dedup_service.repository.get_observations_for_entity(canonical_id, workspace_id=workspace)
    if json_out:
        _emit_json([o.model_dump(mode="json") for o in obs])
        return
    t = Table(title=f"Raw Observations for {canonical_id} ({len(obs)})")
    t.add_column("Obs ID", style="cyan")
    t.add_column("Source Stage")
    t.add_column("Tool")
    t.add_column("Raw Value")
    t.add_column("Confidence", justify="right")
    for o in obs:
        t.add_row(o.raw_obs_id, o.source_stage, o.source_tool, o.raw_value, f"{o.original_confidence:.2f}")
    console.print(t)


@app.command("search")
def cmd_search(
    query: Optional[str] = typer.Argument(None),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    entity_type: Optional[str] = typer.Option(None, "--type"),
    source: Optional[str] = typer.Option(None, "--source"),
    duplicate_only: bool = typer.Option(False, "--duplicate-only"),
    unresolved: bool = typer.Option(False, "--unresolved"),
    limit: int = typer.Option(50, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Search across canonical values, original raw values, normalized keys, aliases & source record IDs."""
    res = dedup_service.search(
        workspace_id=workspace, query=query, entity_type=entity_type,
        source_tool=source, duplicate_only=duplicate_only, unresolved_only=unresolved, limit=limit,
    )
    if json_out:
        _emit_json(res)
        return
    console.print(f"[cyan]{res['kind']}[/cyan] total={res['total']} returned={len(res['items'])}")


@app.command("normalize")
def cmd_normalize(
    entity_type: str = typer.Argument(..., help="Entity type (e.g., hostname, ipv6, url, api_endpoint)."),
    raw_value: str = typer.Argument(...),
    method: Optional[str] = typer.Option(None, "--method"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect deterministic Stage 43 normalization behavior without persisting changes."""
    attrs = {"http_method": method} if method else {}
    res = dedup_service.inspect_normalization(entity_type, raw_value, attributes=attrs)
    if json_out:
        _emit_json(res.model_dump(mode="json"))
        return
    console.print(f"status=[bold]{res.norm_status.value}[/bold] canonical_key=[cyan]{res.canonical_key}[/cyan] norm={res.normalized_value!r} err={res.error_reason}")


@app.command("ingest")
def cmd_ingest(
    entity_type: str = typer.Option(..., "--type"),
    raw_value: str = typer.Option(..., "--value"),
    source_tool: str = typer.Option("cli", "--source"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Ingest and deduplicate an observation safely through Stage 43 pipeline."""
    res = dedup_service.ingest_observation(
        {"workspace_id": workspace, "source_stage": "cli", "source_tool": source_tool, "entity_type": entity_type, "raw_value": raw_value},
        explicit_overrides={"dry_run": dry_run},
    )
    if json_out:
        _emit_json(res)
        return
    console.print(f"decision={res.get('decision_type') or res.get('decision', {}).get('decision_type')} canonical_id={res.get('canonical_id')}")


@app.command("candidates")
def cmd_candidates(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    status: Optional[str] = typer.Option("pending", "--status"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List duplicate candidates awaiting human review (never auto-merged)."""
    cands = dedup_service.list_candidates(workspace_id=workspace, status=status)
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in cands])
        return
    t = Table(title=f"Duplicate Candidates ({len(cands)})")
    t.add_column("Candidate ID", style="cyan")
    t.add_column("Category")
    t.add_column("Score", justify="right")
    t.add_column("Left")
    t.add_column("Right")
    t.add_column("Status")
    for c in cands:
        t.add_row(c.cand_id, c.match_category.value, f"{c.confidence_score:.2f}", c.left_canonical_id, c.right_canonical_id, c.review_status)
    console.print(t)


@app.command("preview-merge")
def cmd_preview_merge(
    left_id: str = typer.Argument(...),
    right_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Preview deterministic canonical survivor and impact before confirming merge."""
    prev = dedup_service.preview_manual_merge(left_id, right_id, workspace_id=workspace)
    if json_out:
        _emit_json(prev)
        return
    console.print(f"Survivor={prev['recommended_survivor_id']} | Absorbed={prev['absorbed_entity_id']} | Conflicting={prev['conflicting_attributes']}")


@app.command("merge")
def cmd_merge(
    left_id: str = typer.Argument(...),
    right_id: str = typer.Argument(...),
    confirm: bool = typer.Option(False, "--confirm", help="Mandatory explicit confirmation flag."),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    actor: str = typer.Option("cli_operator", "--actor"),
    reason: str = typer.Option("Operator-confirmed duplicate merge", "--reason"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Execute reversible manual canonical merge (requires --confirm)."""
    try:
        res = dedup_service.confirm_manual_merge(left_id, right_id, workspace_id=workspace, confirm=confirm, actor=actor, reason=reason)
    except Exception as exc:
        console.print(f"[red]Merge blocked:[/red] {exc}")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(res)
        return
    console.print(f"Merged into {res['survivor_id']} (decision={res['decision_id']}, reversible=True)")


@app.command("rollback")
def cmd_rollback(
    decision_id: str = typer.Argument(...),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    actor: str = typer.Option("cli_operator", "--actor"),
    reason: str = typer.Option("Operator rollback", "--reason"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Reverse a previous confirmed merge decision safely."""
    res = dedup_service.rollback_decision(decision_id, workspace_id=workspace, actor=actor, reason=reason)
    if json_out:
        _emit_json(res)
        return
    console.print(f"Reversed decision {decision_id}: restored {res['restored_absorbed_id']} ({res['restored_observations_count']} obs)")


@app.command("reconcile")
def cmd_reconcile(
    profile: str = typer.Option("full_ecosystem_reconcile", "--profile"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    resume: Optional[str] = typer.Option(None, "--resume", help="Resume job_id from last checkpoint."),
    batch_size: Optional[int] = typer.Option(None, "--batch-size"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Run dry-run preview or historical/cross-stage batch reconciliation."""
    ov = {"workspace_id": workspace}
    if batch_size is not None:
        ov["batch_size"] = batch_size
    job = dedup_service.run_reconciliation(profile=profile, explicit_overrides=ov, dry_run=dry_run, resume_job_id=resume)
    if json_out:
        _emit_json(job.model_dump(mode="json"))
        return
    console.print(f"Job [cyan]{job.job_id}[/cyan] status={job.status} dry_run={job.dry_run} scanned={job.total_scanned} exact={job.exact_merged} cands={job.candidates_created} conflicts={job.conflicts_flagged}")


@app.command("jobs")
def cmd_jobs(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List reconciliation jobs & progress."""
    jobs = dedup_service.list_jobs(workspace_id=workspace)
    if json_out:
        _emit_json([j.model_dump(mode="json") for j in jobs])
        return
    for j in jobs:
        console.print(f"{j.job_id} | {j.profile} | {j.status} | scanned={j.total_scanned} | dry_run={j.dry_run}")


@app.command("cancel")
def cmd_cancel(job_id: str = typer.Argument(...)) -> None:
    """Cancel an active reconciliation job safely."""
    ok = dedup_service.cancel_job(job_id)
    if not ok:
        console.print(f"[red]Job '{job_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"Cancelled reconciliation job {job_id}.")


@app.command("conflicts")
def cmd_conflicts(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect identity conflicts flagged across sources."""
    items = dedup_service.list_conflicts(workspace_id=workspace)
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in items])
        return
    for c in items:
        console.print(f"{c.conflict_id} | {c.conflicting_field}: {c.value_a} ({c.source_a}) vs {c.value_b} ({c.source_b})")


@app.command("unresolved")
def cmd_unresolved(
    workspace: str = typer.Option("default", "--workspace", "-w"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List raw observations held in unresolved or normalization-failed state."""
    items = dedup_service.list_unresolved(workspace_id=workspace)
    if json_out:
        _emit_json(items)
        return
    for i in items:
        console.print(f"{i['raw_obs_id']} | {i['entity_type']} | {i['raw_value']} | {i.get('norm_status')} | {i.get('error_reason')}")


@app.command("export")
def cmd_export(
    fmt: str = typer.Option("json", "--fmt"),
    workspace: str = typer.Option("default", "--workspace", "-w"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export secret-redacted Stage 43 deduplication report to JSON, Markdown, HTML or CSV."""
    text_out = dedup_service.export_report(workspace_id=workspace, fmt=fmt)
    if out:
        safe = validate_safe_export_path(str(out))
        safe.write_text(text_out, encoding="utf-8")
        console.print(f"Exported sanitized {fmt} report to {safe}")
        return
    print(text_out)
