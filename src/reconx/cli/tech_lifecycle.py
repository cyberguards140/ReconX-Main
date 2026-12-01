"""
ReconX Stage 41 — Technology Lifecycle, Version Intelligence & Support Status CLI (`reconx tech-lifecycle`).

Aliases: `lifecycle`, `eol`.
Exposes all 52 `tech_lifecycle` schema options cleanly with `--json-out` JSON-only support
and zero secrets printed to console outputs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.external_intel.providers.base import ProviderHttpRequest
from reconx.core.tech_lifecycle.catalogue import STAGE41_PROFILES, get_stage41_parameter_schema
from reconx.core.tech_lifecycle.security import redact_secrets_from_text
from reconx.core.tech_lifecycle.service import tech_lifecycle_service
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine


app = typer.Typer(
    name="tech-lifecycle",
    help="Technology Lifecycle, Version Intelligence & Software Support Status (Stage 41).",
    no_args_is_help=True,
)
console = Console()


def _emit_json(payload: Any) -> None:
    typer.echo(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


def _load_mock_fetcher(mock_json_path: Optional[Path]):
    if mock_json_path is None:
        return None
    if not mock_json_path.exists():
        console.print(f"[red]Mock fixture not found: {mock_json_path}[/red]")
        raise typer.Exit(code=1)
    fixture = json.loads(mock_json_path.read_text(encoding="utf-8"))

    def _fetcher(pid: str, req: ProviderHttpRequest, _timeout: float, _max_bytes: int):
        item = fixture.get(pid) or fixture.get("*") or {}
        st = int(item.get("status", 200))
        hdr = dict(item.get("headers", {}))
        body = item.get("body", "{}")
        if not isinstance(body, str):
            body = json.dumps(body)
        return st, hdr, body

    return _fetcher


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only.")) -> None:
    """List built-in Stage 41 lifecycle profiles and full 52-parameter schema."""
    schema = get_stage41_parameter_schema()
    data = {
        "profiles": STAGE41_PROFILES,
        "schema": {
            "tool_id": schema.tool_id,
            "version": schema.version,
            "total_parameters": schema.total_parameters,
            "boolean_count": schema.boolean_count,
            "non_boolean_count": schema.non_boolean_count,
            "groups": schema.groups,
        },
    }
    if json_out:
        _emit_json(data)
        return
    tbl = Table(title=f"Stage 41 Profiles ({schema.total_parameters} parameters)")
    tbl.add_column("Profile", style="cyan")
    tbl.add_column("Ext Lookup")
    tbl.add_column("Refresh Mode")
    tbl.add_column("Description")
    for name, cfg in STAGE41_PROFILES.items():
        tbl.add_row(
            name,
            str(cfg.get("enable_external_lifecycle_lookup", False)),
            str(cfg.get("refresh_mode", "cache_first")),
            str(cfg.get("description", "")),
        )
    console.print(tbl)


@app.command("catalogue")
def cmd_catalogue(
    category: Optional[str] = typer.Option(None, "--category", "-c"),
    search: Optional[str] = typer.Option(None, "--search", "-s"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Browse normalized vendor & product lifecycle catalogue."""
    items = tech_lifecycle_service.list_products(category=category, search=search)
    if json_out:
        _emit_json([p.model_dump(mode="json") for p in items])
        return
    tbl = Table(title=f"Normalized Vendor & Product Catalogue ({len(items)})")
    tbl.add_column("ID", style="cyan")
    tbl.add_column("Product", style="green")
    tbl.add_column("Vendor")
    tbl.add_column("Category")
    tbl.add_column("Scheme")
    for p in items:
        tbl.add_row(p.product_id, p.canonical_name, p.vendor_name, p.category.value, p.versioning_scheme)
    console.print(tbl)


@app.command("product")
def cmd_product(product_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Inspect product metadata, support branches, EOL dates & release history."""
    det = tech_lifecycle_service.get_product_detail(product_id)
    if not det:
        console.print(f"[red]Unknown product '{product_id}'.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(det)
        return
    p = det["product"]
    console.print(f"[bold cyan]{p['canonical_name']}[/bold cyan] ({p['vendor_name']}) [{p['category']}]")
    console.print(f"Website: {p.get('official_website') or '-'} | Lifecycle Policy: {p.get('lifecycle_policy_url') or '-'}")
    for pol in det["policies"]:
        console.print(
            f"  Branch {pol['branch_cycle']}: {pol['lifecycle_status']} | latest={pol.get('latest_branch_release') or '-'} "
            f"| eol={pol.get('eol_effective_date') or '-'} | source={pol['date_source']}"
        )


@app.command("releases")
def cmd_releases(product_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Inspect normalized release history for a product."""
    det = tech_lifecycle_service.get_product_detail(product_id)
    if not det:
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(det["releases"])
        return
    for r in det["releases"]:
        console.print(f"{r['version_str']} ({r['channel']}) date={r.get('release_date') or '-'} source={r['source_name']}")


@app.command("import-dataset")
def cmd_import_dataset(
    dataset_file: Path = typer.Argument(..., help="Path to local JSON lifecycle dataset."),
    label: str = typer.Option("local_import", "--label"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Validate and import a local offline lifecycle JSON dataset cleanly."""
    if not dataset_file.exists():
        console.print(f"[red]File not found: {dataset_file}[/red]")
        raise typer.Exit(code=1)
    res = tech_lifecycle_service.import_local_dataset(dataset_file.read_text(encoding="utf-8"), source_label=label)
    if json_out:
        _emit_json(res)
        return
    console.print(f"[green]Imported dataset '{label}': {res['products_imported']} products, {res['policies_imported']} policies.[/green]")


@app.command("providers")
def cmd_providers(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List external lifecycle sources registered on Stage 40 infrastructure."""
    rows = tech_lifecycle_service.list_lifecycle_providers()
    if json_out:
        _emit_json(rows)
        return
    tbl = Table(title="Stage 41 External Lifecycle Data Sources (via Stage 40)")
    tbl.add_column("ID", style="cyan")
    tbl.add_column("Name")
    tbl.add_column("Enabled")
    tbl.add_column("Health")
    for r in rows:
        tbl.add_row(r["provider_id"], r["display_name"], "yes" if r["enabled"] else "no", r["health_status"])
    console.print(tbl)


@app.command("refresh")
def cmd_refresh(
    products: Optional[str] = typer.Option(None, "--products", help="Comma-separated product IDs."),
    sources: Optional[str] = typer.Option(None, "--sources", help="Comma-separated Stage 40 source IDs."),
    confirm_ext: bool = typer.Option(False, "--confirm-ext", help="Explicit confirmation required for external requests."),
    http_mock_json: Optional[Path] = typer.Option(None, "--http-mock-json"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Explicitly refresh external lifecycle sources (requires `--confirm-ext`)."""
    p_list = [p.strip() for p in products.split(",") if p.strip()] if products else None
    s_list = [s.strip() for s in sources.split(",") if s.strip()] if sources else None
    recs = tech_lifecycle_service.refresh_external_sources(
        product_ids=p_list,
        source_ids=s_list,
        confirm_external_disclosure=confirm_ext,
        http_fetcher=_load_mock_fetcher(http_mock_json),
    )
    if json_out:
        _emit_json([r.model_dump(mode="json") for r in recs])
        return
    for r in recs:
        console.print(f"{r.source_id} [{r.scope}]: {r.status} items={r.items_updated} err={r.error_message or '-'}")


@app.command("refresh-history")
def cmd_refresh_history(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Show catalogue/provider refresh execution logs & freshness TTLs."""
    rows = tech_lifecycle_service.list_refresh_history()
    if json_out:
        _emit_json(rows)
        return
    for r in rows:
        console.print(f"{r['refreshed_at']} | {r['source_id']} | {r['status']} | items={r['items_updated']}")


@app.command("compare-versions")
def cmd_compare_versions(
    detected: str = typer.Option(..., "--detected"),
    latest: str = typer.Option(..., "--latest"),
    scheme: Optional[str] = typer.Option(None, "--scheme"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Parse and compare two version strings using strict non-fabricating scheme rules."""
    det = LifecycleVersionEngine.parse_version(detected, version_scheme_hint=scheme)
    outcome, explanation = LifecycleVersionEngine.compare_versions(det, latest)
    res = {
        "detected_parsed": det.model_dump(mode="json"),
        "latest": latest,
        "outcome": outcome.value,
        "explanation": explanation,
    }
    if json_out:
        _emit_json(res)
        return
    console.print(f"[cyan]{outcome.value}[/cyan]: {explanation}")


@app.command("evaluate")
def cmd_evaluate(
    target: str = typer.Option(..., "--target", "-t"),
    profile: str = typer.Option("passive_local_only", "--profile", "-p"),
    as_of_date: Optional[str] = typer.Option(None, "--as-of-date"),
    categories: Optional[str] = typer.Option(None, "--categories"),
    sources: Optional[str] = typer.Option(None, "--sources"),
    refresh_mode: Optional[str] = typer.Option(None, "--refresh-mode"),
    uncertainty_policy: Optional[str] = typer.Option(None, "--uncertainty-policy"),
    tech_lifecycle: Optional[bool] = typer.Option(None, "--tech-lifecycle/--no-tech-lifecycle"),
    ingest_s38: Optional[bool] = typer.Option(None, "--ingest-s38/--no-ingest-s38"),
    ingest_s39: Optional[bool] = typer.Option(None, "--ingest-s39/--no-ingest-s39"),
    ingest_s37: Optional[bool] = typer.Option(None, "--ingest-s37/--no-ingest-s37"),
    ingest_s20: Optional[bool] = typer.Option(None, "--ingest-s20/--no-ingest-s20"),
    inc_web_servers: Optional[bool] = typer.Option(None, "--inc-web-servers/--no-inc-web-servers"),
    inc_frameworks: Optional[bool] = typer.Option(None, "--inc-frameworks/--no-inc-frameworks"),
    inc_cms_db: Optional[bool] = typer.Option(None, "--inc-cms-db/--no-inc-cms-db"),
    inc_edge_cloud: Optional[bool] = typer.Option(None, "--inc-edge-cloud/--no-inc-edge-cloud"),
    inc_other: Optional[bool] = typer.Option(None, "--inc-other/--no-inc-other"),
    normalize_versions: Optional[bool] = typer.Option(None, "--normalize-versions/--no-normalize-versions"),
    strict_non_fab: Optional[bool] = typer.Option(None, "--strict-non-fab/--no-strict-non-fab"),
    match_releases: Optional[bool] = typer.Option(None, "--match-releases/--no-match-releases"),
    evaluate_eol: Optional[bool] = typer.Option(None, "--evaluate-eol/--no-evaluate-eol"),
    compare_versions: Optional[bool] = typer.Option(None, "--compare-versions/--no-compare-versions"),
    preserve_unknowns: Optional[bool] = typer.Option(None, "--preserve-unknowns/--no-preserve-unknowns"),
    preserve_conflicts: Optional[bool] = typer.Option(None, "--preserve-conflicts/--no-preserve-conflicts"),
    history: Optional[bool] = typer.Option(None, "--history/--no-history"),
    graph: Optional[bool] = typer.Option(None, "--graph/--no-graph"),
    ext_lookup: Optional[bool] = typer.Option(None, "--ext-lookup/--no-ext-lookup"),
    confirm_ext: Optional[bool] = typer.Option(None, "--confirm-ext/--no-confirm-ext"),
    reuse_s40: Optional[bool] = typer.Option(None, "--reuse-s40/--no-reuse-s40"),
    allow_stale: Optional[bool] = typer.Option(None, "--allow-stale/--no-allow-stale"),
    force_refresh: Optional[bool] = typer.Option(None, "--force-refresh/--no-force-refresh"),
    respect_ttl: Optional[bool] = typer.Option(None, "--respect-ttl/--no-respect-ttl"),
    allow_cancel: Optional[bool] = typer.Option(None, "--allow-cancel/--no-allow-cancel"),
    guard_no_vuln: Optional[bool] = typer.Option(None, "--guard-no-vuln/--no-guard-no-vuln"),
    guard_no_fab: Optional[bool] = typer.Option(None, "--guard-no-fab/--no-guard-no-fab"),
    guard_no_guess_eol: Optional[bool] = typer.Option(None, "--guard-no-guess-eol/--no-guard-no-guess-eol"),
    guard_redact: Optional[bool] = typer.Option(None, "--guard-redact/--no-guard-redact"),
    guard_ssrf: Optional[bool] = typer.Option(None, "--guard-ssrf/--no-guard-ssrf"),
    out_json: Optional[bool] = typer.Option(None, "--out-json/--no-out-json"),
    out_md: Optional[bool] = typer.Option(None, "--out-md/--no-out-md"),
    out_html: Optional[bool] = typer.Option(None, "--out-html/--no-out-html"),
    include_provenance: Optional[bool] = typer.Option(None, "--include-provenance/--no-include-provenance"),
    include_conflicts: Optional[bool] = typer.Option(None, "--include-conflicts/--no-include-conflicts"),
    include_unknowns: Optional[bool] = typer.Option(None, "--include-unknowns/--no-include-unknowns"),
    include_timeline: Optional[bool] = typer.Option(None, "--include-timeline/--no-include-timeline"),
    min_conf: Optional[float] = typer.Option(None, "--min-conf"),
    eol_window_days: Optional[int] = typer.Option(None, "--eol-window-days"),
    policy_ttl: Optional[int] = typer.Option(None, "--policy-ttl"),
    release_ttl: Optional[int] = typer.Option(None, "--release-ttl"),
    local_ttl: Optional[int] = typer.Option(None, "--local-ttl"),
    max_tech: Optional[int] = typer.Option(None, "--max-tech"),
    timeout: Optional[float] = typer.Option(None, "--timeout"),
    concurrency: Optional[int] = typer.Option(None, "--concurrency"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    stage38_session: Optional[str] = typer.Option(None, "--stage38-session"),
    stage39_session: Optional[str] = typer.Option(None, "--stage39-session"),
    stage37_session: Optional[str] = typer.Option(None, "--stage37-session"),
    detections_json: Optional[Path] = typer.Option(None, "--detections-json"),
    http_mock_json: Optional[Path] = typer.Option(None, "--http-mock-json"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Evaluate technology versions, release histories & support/EOL status with complete Stage 41 parity."""
    raw_dets = None
    if detections_json is not None:
        if not detections_json.exists():
            console.print(f"[red]Detections file not found: {detections_json}[/red]")
            raise typer.Exit(code=1)
        loaded = json.loads(detections_json.read_text(encoding="utf-8"))
        raw_dets = loaded if isinstance(loaded, list) else loaded.get("detections", [])

    ovr: Dict[str, Any] = {
        "as_of_date": as_of_date,
        "selected_categories": categories,
        "selected_external_sources": sources,
        "refresh_mode": refresh_mode,
        "eol_uncertainty_policy": uncertainty_policy,
        "enable_tech_lifecycle": tech_lifecycle,
        "ingest_stage38_detections": ingest_s38,
        "ingest_stage39_infrastructure": ingest_s39,
        "ingest_stage37_app_comm": ingest_s37,
        "ingest_stage20_versions": ingest_s20,
        "include_web_servers": inc_web_servers,
        "include_frameworks_runtimes": inc_frameworks,
        "include_cms_databases": inc_cms_db,
        "include_edge_cloud": inc_edge_cloud,
        "include_other_technologies": inc_other,
        "enable_version_normalization": normalize_versions,
        "strict_non_fabrication": strict_non_fab,
        "enable_release_history_matching": match_releases,
        "enable_eol_evaluation": evaluate_eol,
        "enable_version_comparison": compare_versions,
        "preserve_unknowns": preserve_unknowns,
        "preserve_conflicts": preserve_conflicts,
        "enable_historical_comparison": history,
        "enable_graph_integration": graph,
        "enable_external_lifecycle_lookup": ext_lookup,
        "confirm_external_tech_disclosure": confirm_ext,
        "reuse_stage40_provider_vault": reuse_s40,
        "allow_stale_lifecycle_data": allow_stale,
        "force_refresh": force_refresh,
        "respect_source_freshness_ttl": respect_ttl,
        "enable_cancellation": allow_cancel,
        "never_infer_vulnerability_from_lifecycle": guard_no_vuln,
        "never_fabricate_version_parts": guard_no_fab,
        "never_infer_eol_from_missing_releases": guard_no_guess_eol,
        "redact_credentials_and_secrets": guard_redact,
        "validate_source_urls_ssrf": guard_ssrf,
        "output_json": out_json,
        "output_markdown": out_md,
        "output_html": out_html,
        "include_provenance": include_provenance,
        "include_conflicts": include_conflicts,
        "include_unknowns": include_unknowns,
        "include_timeline": include_timeline,
        "min_confidence_threshold": min_conf,
        "upcoming_eol_window_days": eol_window_days,
        "freshness_policy_ttl_seconds": policy_ttl,
        "freshness_release_ttl_seconds": release_ttl,
        "freshness_local_ttl_seconds": local_ttl,
        "max_technologies": max_tech,
        "request_timeout_seconds": timeout,
        "max_concurrency": concurrency,
    }
    clean_ovr = {k: v for k, v in ovr.items() if v is not None}
    sess = tech_lifecycle_service.evaluate_target(
        target,
        profile=profile,
        explicit_overrides=clean_ovr,
        stage38_session_id=stage38_session,
        stage39_session_id=stage39_session,
        stage37_session_id=stage37_session,
        raw_detections=raw_dets,
        http_fetcher=_load_mock_fetcher(http_mock_json),
        dry_run=dry_run,
    )
    if json_out:
        _emit_json(sess.model_dump(mode="json"))
        return
    sc = sess.summary_counts
    console.print(
        f"[bold green]Session {sess.session_id}[/bold green] status=[cyan]{sess.status}[/cyan] "
        f"detected={sc['technologies_detected']} supported={sc['current_or_supported']} eol={sc['end_of_life_or_unsupported']} unknown={sc['unknown_lifecycle']} conflicts={sc['conflicting_count']}"
    )


@app.command("sessions")
def cmd_sessions(
    target: Optional[str] = typer.Option(None, "--target", "-t"),
    limit: int = typer.Option(25, "--limit", "-n"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List saved Stage 41 lifecycle evaluation sessions."""
    rows = tech_lifecycle_service.list_sessions(target=target, limit=limit)
    if json_out:
        _emit_json(rows)
        return
    tbl = Table(title="Stage 41 Technology Lifecycle Sessions")
    tbl.add_column("Session ID", style="cyan")
    tbl.add_column("Target")
    tbl.add_column("Profile")
    tbl.add_column("Status")
    tbl.add_column("Detected", justify="right")
    for r in rows:
        tbl.add_row(r["session_id"], r["target"], r["profile"], r["status"], str((r.get("metrics") or {}).get("technologies_detected", 0)))
    console.print(tbl)


@app.command("status")
def cmd_status(
    session_id: str = typer.Argument(...),
    category: Optional[str] = typer.Option(None, "--category"),
    status: Optional[str] = typer.Option(None, "--status"),
    only_unknown: bool = typer.Option(False, "--unknowns"),
    has_conflict: Optional[bool] = typer.Option(None, "--conflicts"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display evaluated technologies, normalized versions & support status for a session."""
    rows = tech_lifecycle_service.query_evaluations(
        session_id,
        category=category,
        status=status,
        has_conflict=has_conflict,
        only_unknown=only_unknown,
    )
    if json_out:
        _emit_json([r.model_dump(mode="json") for r in rows])
        return
    tbl = Table(title=f"Stage 41 Lifecycle Status ({session_id})")
    tbl.add_column("Product", style="cyan")
    tbl.add_column("Version")
    tbl.add_column("Status")
    tbl.add_column("Latest")
    tbl.add_column("EOL")
    tbl.add_column("Vuln")
    for e in rows:
        tbl.add_row(e.product_name, e.normalized_version or "unknown", e.lifecycle_status.value, e.latest_known_release or "-", e.eol_date or "-", e.vulnerability_status)
    console.print(tbl)


@app.command("conflicts")
def cmd_conflicts(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List conflicting version/lifecycle source records for a session."""
    sess = tech_lifecycle_service.get_session(session_id)
    if not sess:
        raise typer.Exit(code=1)
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in sess.conflicts])
        return
    for c in sess.conflicts:
        console.print(f"[{c.conflict_kind.value}] {c.product_id}: {c.source_a} ({c.detail_a}) vs {c.source_b} ({c.detail_b})")


@app.command("unknowns")
def cmd_unknowns(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List unknown versions and uncertain lifecycle records transparently."""
    rows = tech_lifecycle_service.query_evaluations(session_id, only_unknown=True)
    if json_out:
        _emit_json([e.model_dump(mode="json") for e in rows])
        return
    for e in rows:
        console.print(f"{e.product_name} ({e.normalized_version or 'no version'}): unknown_fields={e.unknown_fields}")


@app.command("provenance")
def cmd_provenance(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Inspect traceable evidence sources & date confidence levels."""
    sess = tech_lifecycle_service.get_session(session_id)
    if not sess:
        raise typer.Exit(code=1)
    if json_out:
        _emit_json([p.model_dump(mode="json") for p in sess.provenance])
        return
    for p in sess.provenance:
        console.print(f"{p.source_name} ({p.confidence_level}): {p.raw_excerpt}")


@app.command("diff")
def cmd_diff(baseline_session_id: str, current_session_id: str, json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Compare historical lifecycle states across two Stage 41 sessions."""
    rep = tech_lifecycle_service.diff_sessions(baseline_session_id, current_session_id)
    if json_out:
        _emit_json(rep.model_dump(mode="json"))
        return
    console.print(f"Lifecycle changes: total={rep.total_changes} new={rep.newly_detected_count} not_observed={rep.not_observed_count} ver_chg={rep.version_changed_count} status_chg={rep.status_changed_count}")


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    report_kind: str = typer.Option("all", "--report-kind", help="all | end_of_life | upcoming_deadlines | unknown_and_conflicting | release_comparison"),
    fmt: str = typer.Option("json", "--fmt", "-f"),
    out: Optional[Path] = typer.Option(None, "--out", "-o"),
) -> None:
    """Export secret-free Stage 41 lifecycle intelligence reports safely."""
    rendered = tech_lifecycle_service.export_session(session_id, fmt=fmt, report_kind=report_kind, output_path=out)
    if out is not None:
        console.print(f"[green]Wrote Stage 41 {report_kind} {fmt} export to {out}.[/green]")
    else:
        typer.echo(rendered)


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Mark a Stage 41 lifecycle session cancelled cleanly."""
    ok = tech_lifecycle_service.cancel_session(session_id)
    if json_out:
        _emit_json({"session_id": session_id, "cancelled": ok})
        return
    console.print(f"Session {session_id} cancellation recorded.")
