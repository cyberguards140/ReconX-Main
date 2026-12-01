"""
ReconX Stage 37 — Frontend <-> Backend Application Communication CLI (`reconx app-communication`).

Provides tri-state boolean controls (--flag / --no-flag / inherited default),
passive multi-stage correlation, frontend-to-backend matrices, parameter flow tracing,
unmatched/orphan audits, bounded graph summaries, deterministic diffing, and redacted exports.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.app_communication.catalogue import (
    STAGE37_PROFILES,
    get_stage37_parameter_schema,
)
from reconx.core.app_communication.models import UnmatchedKind
from reconx.core.app_communication.security import validate_safe_export_path
from reconx.core.app_communication.service import app_comm_service


app = typer.Typer(
    name="app-communication",
    help="Frontend <-> Backend API Relationship Mapping & Application Communication Intelligence (Stage 37).",
    no_args_is_help=True,
)
console = Console()


@app.command("build")
def cmd_build(
    target: str = typer.Option(..., "--target", "-t", help="Target host, domain, or base URL."),
    profile: str = typer.Option("passive_standard", "--profile", "-p", help="Configuration profile."),
    js_file: Optional[List[str]] = typer.Option(None, "--js-file", help="Local JS file path or 'url=path' (repeatable)."),
    page_url: Optional[List[str]] = typer.Option(None, "--page-url", help="Manual page URL (repeatable)."),
    stage30_snapshot: Optional[str] = typer.Option(None, "--stage30-snapshot", help="Specific Stage 30 snapshot ID."),
    stage31_session: Optional[str] = typer.Option(None, "--stage31-session", help="Specific Stage 31 session ID."),
    stage32_session: Optional[str] = typer.Option(None, "--stage32-session", help="Specific Stage 32 session ID."),
    stage33_session: Optional[str] = typer.Option(None, "--stage33-session", help="Specific Stage 33 session ID."),
    stage34_session: Optional[str] = typer.Option(None, "--stage34-session", help="Specific Stage 34 session ID."),
    stage35_session: Optional[str] = typer.Option(None, "--stage35-session", help="Specific Stage 35 session ID."),
    stage36_session: Optional[str] = typer.Option(None, "--stage36-session", help="Specific Stage 36 session ID."),
    # Discovery booleans (tri-state)
    comm_map: Optional[bool] = typer.Option(None, "--comm-map/--no-comm-map"),
    static_refs: Optional[bool] = typer.Option(None, "--static-refs/--no-static-refs"),
    client_config: Optional[bool] = typer.Option(None, "--client-config/--no-client-config"),
    resolve_relative: Optional[bool] = typer.Option(None, "--resolve-relative/--no-resolve-relative"),
    dynamic_refs: Optional[bool] = typer.Option(None, "--dynamic-refs/--no-dynamic-refs"),
    app_grouping: Optional[bool] = typer.Option(None, "--app-grouping/--no-app-grouping"),
    classify_third_party: Optional[bool] = typer.Option(None, "--classify-third-party/--no-classify-third-party"),
    correlate_http: Optional[bool] = typer.Option(None, "--correlate-http/--no-correlate-http"),
    correlate_specs: Optional[bool] = typer.Option(None, "--correlate-specs/--no-correlate-specs"),
    history: Optional[bool] = typer.Option(None, "--history/--no-history"),
    # Matching controls & booleans
    match_policy: Optional[str] = typer.Option(None, "--match-policy"),
    match_host: Optional[bool] = typer.Option(None, "--match-host/--no-match-host"),
    match_origin: Optional[bool] = typer.Option(None, "--match-origin/--no-match-origin"),
    match_base_url: Optional[bool] = typer.Option(None, "--match-base-url/--no-match-base-url"),
    match_path_templates: Optional[bool] = typer.Option(None, "--match-path-templates/--no-match-path-templates"),
    match_method: Optional[bool] = typer.Option(None, "--match-method/--no-match-method"),
    match_api_group: Optional[bool] = typer.Option(None, "--match-api-group/--no-match-api-group"),
    match_spec_op: Optional[bool] = typer.Option(None, "--match-spec-op/--no-match-spec-op"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    ambiguous_policy: Optional[str] = typer.Option(None, "--ambiguous-policy"),
    duplicate_policy: Optional[str] = typer.Option(None, "--duplicate-policy"),
    # Dynamic reference & runtime bounds
    max_expr_depth: Optional[int] = typer.Option(None, "--max-expr-depth"),
    max_fragments: Optional[int] = typer.Option(None, "--max-fragments"),
    max_source_refs: Optional[int] = typer.Option(None, "--max-source-refs"),
    max_call_sites: Optional[int] = typer.Option(None, "--max-call-sites"),
    max_rels_app: Optional[int] = typer.Option(None, "--max-rels-app"),
    max_graph_expansion: Optional[int] = typer.Option(None, "--max-graph-expansion"),
    timeout: Optional[float] = typer.Option(None, "--timeout"),
    allow_cancel: Optional[bool] = typer.Option(None, "--allow-cancel/--no-allow-cancel"),
    # Graph bounds & booleans
    max_graph_nodes: Optional[int] = typer.Option(None, "--max-graph-nodes"),
    max_graph_edges: Optional[int] = typer.Option(None, "--max-graph-edges"),
    max_depth: Optional[int] = typer.Option(None, "--max-depth"),
    graph_historical: Optional[bool] = typer.Option(None, "--graph-historical/--no-graph-historical"),
    graph_inferred: Optional[bool] = typer.Option(None, "--graph-inferred/--no-graph-inferred"),
    graph_third_party: Optional[bool] = typer.Option(None, "--graph-third-party/--no-graph-third-party"),
    graph_min_conf: Optional[float] = typer.Option(None, "--graph-min-conf"),
    # Mandatory Privacy guards & custom catalogues (tri-state --no-* caught & enforced ON)
    redact_secrets: Optional[bool] = typer.Option(None, "--redact-secrets/--no-redact-secrets"),
    sensitive_header: Optional[List[str]] = typer.Option(None, "--sensitive-header"),
    sensitive_param: Optional[List[str]] = typer.Option(None, "--sensitive-param"),
    redact_dashboard: Optional[bool] = typer.Option(None, "--redact-dashboard/--no-redact-dashboard"),
    redact_exports: Optional[bool] = typer.Option(None, "--redact-exports/--no-redact-exports"),
    safe_excerpts: Optional[bool] = typer.Option(None, "--safe-excerpts/--no-safe-excerpts"),
    max_excerpt_len: Optional[int] = typer.Option(None, "--max-excerpt-len"),
    # Output toggles
    out_json: Optional[bool] = typer.Option(None, "--out-json/--no-out-json"),
    out_md: Optional[bool] = typer.Option(None, "--out-md/--no-out-md"),
    out_html: Optional[bool] = typer.Option(None, "--out-html/--no-out-html"),
    out_csv: Optional[bool] = typer.Option(None, "--out-csv/--no-out-csv"),
    include_provenance: Optional[bool] = typer.Option(None, "--include-provenance/--no-include-provenance"),
    include_confidence: Optional[bool] = typer.Option(None, "--include-confidence/--no-include-confidence"),
    include_sources: Optional[bool] = typer.Option(None, "--include-sources/--no-include-sources"),
    include_history: Optional[bool] = typer.Option(None, "--include-history/--no-include-history"),
    include_graph: Optional[bool] = typer.Option(None, "--include-graph/--no-include-graph"),
    json_out: bool = typer.Option(False, "--json-out", help="Emit structured JSON output."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write redacted report to safe path."),
):
    """Build or update a Stage 37 Frontend <-> Backend Application Communication Map."""
    explicit = {
        k: v
        for k, v in {
            "enable_relationship_mapping": comm_map,
            "enable_static_ref_ingestion": static_refs,
            "enable_client_config_analysis": client_config,
            "enable_relative_url_resolution": resolve_relative,
            "enable_dynamic_ref_analysis": dynamic_refs,
            "enable_application_grouping": app_grouping,
            "enable_third_party_classification": classify_third_party,
            "enable_http_observation_correlation": correlate_http,
            "enable_spec_correlation": correlate_specs,
            "enable_historical_comparison": history,
            "endpoint_matching_policy": match_policy,
            "enable_host_matching": match_host,
            "enable_origin_matching": match_origin,
            "enable_base_url_resolution": match_base_url,
            "enable_path_template_matching": match_path_templates,
            "enable_method_matching": match_method,
            "enable_api_group_matching": match_api_group,
            "enable_spec_operation_matching": match_spec_op,
            "min_confidence_threshold": min_confidence,
            "ambiguous_match_handling": ambiguous_policy,
            "duplicate_relationship_handling": duplicate_policy,
            "max_expression_depth": max_expr_depth,
            "max_resolved_fragments": max_fragments,
            "max_source_references": max_source_refs,
            "max_call_sites_per_asset": max_call_sites,
            "max_relationships_per_app": max_rels_app,
            "max_graph_expansion": max_graph_expansion,
            "processing_timeout_seconds": timeout,
            "allow_cancellation": allow_cancel,
            "max_graph_nodes": max_graph_nodes,
            "max_graph_edges": max_graph_edges,
            "max_traversal_depth": max_depth,
            "include_historical_edges": graph_historical,
            "include_inferred_edges": graph_inferred,
            "include_third_party_relationships": graph_third_party,
            "graph_min_confidence": graph_min_conf,
            "redact_secrets": redact_secrets,
            "sensitive_header_names": sensitive_header or None,
            "sensitive_parameter_names": sensitive_param or None,
            "redact_dashboard_previews": redact_dashboard,
            "redact_exports": redact_exports,
            "safe_source_excerpts": safe_excerpts,
            "max_evidence_excerpt_length": max_excerpt_len,
            "output_json": out_json,
            "output_markdown": out_md,
            "output_html": out_html,
            "output_csv": out_csv,
            "include_provenance": include_provenance,
            "include_confidence": include_confidence,
            "include_source_locations": include_sources,
            "include_historical_changes": include_history,
            "include_graph_relationships": include_graph,
        }.items()
        if v is not None
    }

    raw_js_sources = []
    for spec in js_file or []:
        if "=" in spec:
            url_part, file_part = spec.split("=", 1)
        else:
            p_only = Path(spec)
            url_part, file_part = f"https://{target.split('://')[-1].split('/')[0]}/{p_only.name}", spec
        p = Path(file_part)
        if not p.is_file():
            console.print(f"[red]JS file not found:[/red] {file_part}")
            raise typer.Exit(code=1)
        raw_js_sources.append((url_part, p.read_text(encoding="utf-8", errors="replace")))

    raw_pages = [{"url": u} for u in (page_url or [])]

    try:
        sess = app_comm_service.build_communication_map(
            target=target,
            profile=profile,
            explicit_overrides=explicit,
            stage30_snapshot_id=stage30_snapshot,
            stage31_session_id=stage31_session,
            stage32_session_id=stage32_session,
            stage33_session_id=stage33_session,
            stage34_session_id=stage34_session,
            stage35_session_id=stage35_session,
            stage36_session_id=stage36_session,
            raw_js_sources=raw_js_sources or None,
            raw_pages=raw_pages or None,
        )
    except ValueError as exc:
        console.print(f"[red]Configuration Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if output:
        safe_out = validate_safe_export_path(str(output))
        suf = safe_out.suffix.lower()
        fmt_val = "json" if suf == ".json" else ("csv" if suf == ".csv" else ("html" if suf in (".html", ".htm") else "markdown"))
        safe_out.write_text(app_comm_service.export_session(sess.session_id, fmt=fmt_val), encoding="utf-8")

    if json_out:
        typer.echo(app_comm_service.export_session(sess.session_id, fmt="json"))
        return

    c = sess.summary_counts
    table = Table(title=f"Stage 37 Application Communication Map ({sess.session_id})")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="bold")
    table.add_row("Target", sess.target)
    table.add_row("Profile / Status", f"{sess.profile} / {sess.status}")
    table.add_row("Apps / Pages / Assets", f"{c['total_applications']} / {c['total_pages']} / {c['total_assets']}")
    table.add_row("Clients / Call Sites", f"{c['total_clients']} / {c['total_call_sites']}")
    table.add_row("Mapped Relationships", str(c["total_relationships"]))
    table.add_row("Third-Party / Param Flows", f"{c['third_party_count']} / {c['parameter_flow_count']}")
    table.add_row("Unmatched Refs / Orphan Endpoints", f"{c['unmatched_count']} / {c['orphaned_count']}")
    console.print(table)
    for w in sess.warnings:
        console.print(f"[yellow]Notice:[/yellow] {w}")


@app.command("sessions")
def cmd_sessions(
    limit: int = typer.Option(50, "--limit", "-n"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List recorded Stage 37 communication mapping sessions."""
    rows = app_comm_service.list_sessions(limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps(rows, indent=2, default=str))
        return
    table = Table(title=f"Stage 37 Communication Sessions ({len(rows)})")
    table.add_column("Session ID", style="cyan")
    table.add_column("Target")
    table.add_column("Profile")
    table.add_column("Status")
    table.add_column("Apps")
    table.add_column("Relationships")
    for r in rows:
        table.add_row(r["session_id"], r["target"], r["profile"], r["status"], str(r.get("total_applications", 0)), str(r.get("total_relationships", 0)))
    console.print(table)


@app.command("apps")
def cmd_apps(
    session_id: Optional[str] = typer.Argument(None, help="Stage 37 session ID (omit to list sessions)."),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List frontend application identities discovered in a Stage 37 session."""
    if not session_id:
        cmd_sessions(limit=limit, offset=offset, json_out=json_out)
        return
    items = app_comm_service.get_applications(session_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([a.model_dump(mode="json") for a in items], indent=2))
        return
    table = Table(title=f"Applications ({len(items)})")
    table.add_column("App ID", style="cyan")
    table.add_column("Name")
    table.add_column("Origin")
    table.add_column("Host")
    table.add_column("Port")
    for a in items:
        table.add_row(a.app_id, a.name, a.origin, a.host, str(a.port or "-"))
    console.print(table)


@app.command("pages")
def cmd_pages(
    session_id: str = typer.Argument(...),
    app_id: Optional[str] = typer.Option(None, "--app"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List normalized application pages linked into Stage 37."""
    items = app_comm_service.get_pages(session_id, app_id=app_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([p.model_dump(mode="json") for p in items], indent=2))
        return
    table = Table(title=f"Pages ({len(items)})")
    table.add_column("Page ID", style="cyan")
    table.add_column("App ID")
    table.add_column("Path")
    table.add_column("Classification")
    for p in items:
        table.add_row(p.page_id, p.app_id, p.page_path, p.classification)
    console.print(table)


@app.command("assets")
def cmd_assets(
    session_id: str = typer.Argument(...),
    app_id: Optional[str] = typer.Option(None, "--app"),
    third_party_only: Optional[bool] = typer.Option(None, "--third-party/--first-party"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List frontend JavaScript assets & chunks mapped in Stage 37."""
    items = app_comm_service.get_assets(session_id, app_id=app_id, third_party_only=third_party_only, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([a.model_dump(mode="json") for a in items], indent=2))
        return
    table = Table(title=f"Frontend Assets ({len(items)})")
    table.add_column("Asset ID", style="cyan")
    table.add_column("URL")
    table.add_column("Type")
    table.add_column("Hosting")
    for a in items:
        table.add_row(a.asset_id, a.normalized_url, a.asset_type, a.hosting_classification)
    console.print(table)


@app.command("clients")
def cmd_clients(
    session_id: str = typer.Argument(...),
    app_id: Optional[str] = typer.Option(None, "--app"),
    library: Optional[str] = typer.Option(None, "--library"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect discovered frontend API client instances & configured baseURLs."""
    items = app_comm_service.get_clients(session_id, app_id=app_id, library=library, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in items], indent=2))
        return
    table = Table(title=f"Frontend API Clients ({len(items)})")
    table.add_column("Client ID", style="cyan")
    table.add_column("Library")
    table.add_column("Name")
    table.add_column("Base URL")
    table.add_column("Header Names")
    for c in items:
        table.add_row(c.client_id, c.library, c.client_name, c.configured_base_url or "-", ", ".join(c.default_header_names))
    console.print(table)


@app.command("call-sites")
def cmd_call_sites(
    session_id: str = typer.Argument(...),
    app_id: Optional[str] = typer.Option(None, "--app"),
    asset_id: Optional[str] = typer.Option(None, "--asset"),
    library: Optional[str] = typer.Option(None, "--library"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect static API call sites & dynamic construction classifications."""
    items = app_comm_service.get_call_sites(session_id, app_id=app_id, asset_id=asset_id, library=library, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([cs.model_dump(mode="json") for cs in items], indent=2))
        return
    table = Table(title=f"API Call Sites ({len(items)})")
    table.add_column("Call Site ID", style="cyan")
    table.add_column("Library")
    table.add_column("Method")
    table.add_column("Endpoint Ref")
    table.add_column("Resolution")
    for cs in items:
        table.add_row(cs.call_site_id, cs.library, cs.http_method or "-", cs.referenced_endpoint, cs.resolution_classification.value)
    console.print(table)


@app.command("relationships")
def cmd_relationships(
    session_id: str = typer.Argument(...),
    app_filter: Optional[str] = typer.Option(None, "--app"),
    page: Optional[str] = typer.Option(None, "--page"),
    asset: Optional[str] = typer.Option(None, "--asset"),
    host: Optional[str] = typer.Option(None, "--host"),
    api_group: Optional[str] = typer.Option(None, "--group"),
    endpoint: Optional[str] = typer.Option(None, "--endpoint"),
    method: Optional[str] = typer.Option(None, "--method"),
    library: Optional[str] = typer.Option(None, "--library"),
    protocol: Optional[str] = typer.Option(None, "--protocol"),
    classification: Optional[str] = typer.Option(None, "--classification"),
    category: Optional[str] = typer.Option(None, "--category"),
    evidence: Optional[str] = typer.Option(None, "--evidence"),
    state: Optional[str] = typer.Option(None, "--state"),
    min_conf: Optional[float] = typer.Option(None, "--min-confidence"),
    third_party: Optional[bool] = typer.Option(None, "--third-party/--first-party"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Query frontend <-> backend communication relationships across faceted filters."""
    items = app_comm_service.query_relationships(
        session_id,
        app=app_filter,
        page=page,
        asset=asset,
        endpoint_host=host,
        api_group=api_group,
        endpoint=endpoint,
        method=method,
        library=library,
        protocol=protocol,
        classification=classification,
        service_category=category,
        evidence_state=evidence,
        relationship_state=state,
        min_confidence=min_conf,
        is_third_party=third_party,
        limit=limit,
        offset=offset,
    )
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in items], indent=2))
        return
    table = Table(title=f"Communication Relationships ({len(items)})")
    table.add_column("ID", style="cyan")
    table.add_column("Method")
    table.add_column("Endpoint")
    table.add_column("Classification")
    table.add_column("Category")
    table.add_column("Provenance")
    table.add_column("Conf")
    for r in items:
        table.add_row(r.relationship_id, r.http_method, f"{r.endpoint_host}{r.endpoint_path}", r.classification.value, r.service_category.value, r.evidence_state.value, f"{r.confidence:.2f}")
    console.print(table)


@app.command("endpoint-apps")
def cmd_endpoint_apps(
    session_id: str = typer.Argument(...),
    endpoint_key: str = typer.Argument(..., help="Backend endpoint ID or path fragment."),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Reverse lookup: find all applications, assets, and call sites reaching a backend endpoint."""
    items = app_comm_service.get_relationships_for_endpoint(session_id, endpoint_key, limit=limit)
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in items], indent=2))
        return
    table = Table(title=f"Applications Calling '{endpoint_key}' ({len(items)})")
    table.add_column("App ID", style="cyan")
    table.add_column("Asset ID")
    table.add_column("Method")
    table.add_column("Endpoint Path")
    table.add_column("Classification")
    for r in items:
        table.add_row(r.app_id, r.asset_id or "-", r.http_method, r.endpoint_path, r.classification.value)
    console.print(table)


@app.command("groups")
def cmd_groups(
    session_id: str = typer.Argument(...),
    app_id: Optional[str] = typer.Option(None, "--app"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List Application -> API Group service dependency associations."""
    items = app_comm_service.get_group_associations(session_id, app_id=app_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([g.model_dump(mode="json") for g in items], indent=2))
        return
    table = Table(title=f"API Group Associations ({len(items)})")
    table.add_column("App ID", style="cyan")
    table.add_column("API Group")
    table.add_column("Backend Host")
    table.add_column("Service Category")
    table.add_column("Endpoints")
    table.add_column("Links")
    for g in items:
        table.add_row(g.app_id, g.api_group_name, g.backend_host, g.service_category.value, str(g.endpoint_count), str(g.relationship_count))
    console.print(table)


@app.command("third-party")
def cmd_third_party(
    session_id: str = typer.Argument(...),
    category: Optional[str] = typer.Option(None, "--category"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List external/third-party service communications discovered in frontend assets."""
    items = app_comm_service.get_third_party_relationships(session_id, service_category=category, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in items], indent=2))
        return
    table = Table(title=f"Third-Party Communications ({len(items)})")
    table.add_column("Host", style="cyan")
    table.add_column("Category")
    table.add_column("Method")
    table.add_column("Endpoint Path")
    table.add_column("Provenance")
    for r in items:
        table.add_row(r.endpoint_host, r.service_category.value, r.http_method, r.endpoint_path, r.evidence_state.value)
    console.print(table)


@app.command("unmatched")
def cmd_unmatched(
    session_id: str = typer.Argument(...),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List unmatched frontend API references with non-speculative possible explanations."""
    items = app_comm_service.get_unmatched_orphans(session_id, kind=UnmatchedKind.UNMATCHED_FRONTEND_REF.value, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([u.model_dump(mode="json") for u in items], indent=2))
        return
    table = Table(title=f"Unmatched Frontend References ({len(items)})")
    table.add_column("ID", style="cyan")
    table.add_column("Subject")
    table.add_column("Possible Explanation")
    table.add_column("Evidence State")
    for u in items:
        table.add_row(u.item_id, u.subject, u.possible_explanation.value, u.evidence_state.value)
    console.print(table)


@app.command("orphans")
def cmd_orphans(
    session_id: str = typer.Argument(...),
    kind: Optional[str] = typer.Option(None, "--kind", help="orphaned_backend_endpoint | unreferenced_spec_operation | asset_without_api_refs"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List orphaned backend endpoints, unreferenced spec ops, or assets without refs."""
    target_kind = kind or UnmatchedKind.ORPHANED_BACKEND_ENDPOINT.value
    items = app_comm_service.get_unmatched_orphans(session_id, kind=target_kind, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([u.model_dump(mode="json") for u in items], indent=2))
        return
    table = Table(title=f"Orphaned / Unreferenced Items ({len(items)})")
    table.add_column("Kind", style="cyan")
    table.add_column("Subject")
    table.add_column("Possible Explanation")
    for u in items:
        table.add_row(u.kind.value, u.subject, u.possible_explanation.value)
    console.print(table)


@app.command("flows")
def cmd_flows(
    session_id: str = typer.Argument(...),
    app_id: Optional[str] = typer.Option(None, "--app"),
    endpoint: Optional[str] = typer.Option(None, "--endpoint"),
    param_name: Optional[str] = typer.Option(None, "--param"),
    location: Optional[str] = typer.Option(None, "--location"),
    sensitivity: Optional[str] = typer.Option(None, "--sensitivity"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List frontend -> parameter flows bridging Stage 33/36 into Stage 37."""
    items = app_comm_service.get_parameter_flows(
        session_id,
        app_id=app_id,
        endpoint=endpoint,
        param_name=param_name,
        location=location,
        sensitivity=sensitivity,
        limit=limit,
        offset=offset,
    )
    if json_out:
        typer.echo(json.dumps([f.model_dump(mode="json") for f in items], indent=2))
        return
    table = Table(title=f"Frontend -> Endpoint Parameter Flows ({len(items)})")
    table.add_column("Endpoint", style="cyan")
    table.add_column("Param Name")
    table.add_column("Location")
    table.add_column("Sensitivity")
    table.add_column("Evidence")
    for f in items:
        table.add_row(f.endpoint_path, f.structural_path, f.location, f.sensitivity_label, f.source_evidence)
    console.print(table)


@app.command("diff")
def cmd_diff(
    baseline_id: str = typer.Argument(..., help="Baseline snapshot ID (or session ID with --by-sessions)."),
    current_id: str = typer.Argument(..., help="Current snapshot ID (or session ID with --by-sessions)."),
    by_sessions: bool = typer.Option(False, "--by-sessions"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Compare two Stage 37 communication snapshots or sessions."""
    try:
        rep = (
            app_comm_service.compare_sessions(baseline_id, current_id)
            if by_sessions
            else app_comm_service.compare_snapshots(baseline_id, current_id)
        )
    except ValueError as exc:
        console.print(f"[red]Diff Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if json_out:
        typer.echo(rep.model_dump_json(indent=2))
        return
    table = Table(title=f"Communication Diff ({rep.baseline_snapshot_id} -> {rep.current_snapshot_id})")
    table.add_column("Change Type", style="cyan")
    table.add_column("Subject Identity")
    table.add_column("Field")
    table.add_column("Before -> After")
    for ch in rep.changes:
        table.add_row(ch.change_type.value, ch.subject_identity, ch.field_changed, f"{ch.before_summary or '-'} -> {ch.after_summary or '-'}")
    console.print(table)


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    format: str = typer.Option("json", "--format", "-f", help="json | markdown | html | csv"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Safe output file path."),
):
    """Export Stage 37 communication dossier safely in JSON, Markdown, HTML, or CSV."""
    try:
        rendered = app_comm_service.export_session(session_id, fmt=format)
    except ValueError as exc:
        console.print(f"[red]Export Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if output:
        safe_out = validate_safe_export_path(str(output))
        safe_out.write_text(rendered, encoding="utf-8")
        console.print(f"[green]Exported[/green] {session_id} to {safe_out}")
    else:
        typer.echo(rendered)


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out")):
    """Display Stage 37 operating profiles and registered parameter schema."""
    schema = get_stage37_parameter_schema()
    if json_out:
        typer.echo(json.dumps({"profiles": STAGE37_PROFILES, "parameter_schema": schema.model_dump(mode="json")}, indent=2))
        return
    table = Table(title="Stage 37 Operating Profiles")
    table.add_column("Profile", style="cyan")
    table.add_column("Description")
    table.add_column("Policy")
    table.add_column("Mandatory Privacy Guards")
    for pname, pcfg in STAGE37_PROFILES.items():
        table.add_row(pname, pcfg["description"], pcfg.get("endpoint_matching_policy", "normalized_path_template"), "ALWAYS ENFORCED ON")
    console.print(table)
    console.print(f"Registered Parameters: {schema.total_parameters} ({schema.boolean_count} boolean toggles, {schema.non_boolean_count} non-boolean)")


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...)):
    """Cancel an active or recorded Stage 37 communication mapping session."""
    ok = app_comm_service.cancel_session(session_id)
    if not ok:
        console.print(f"[yellow]Session '{session_id}' not active in memory.[/yellow]")
        raise typer.Exit(code=1)
    console.print(f"[green]Cancelled session '{session_id}'.[/green]")
