"""
ReconX Stage 36 — API Parameter & Query-String Intelligence CLI (`reconx api-parameters`).

Provides tri-state boolean controls (--flag / --no-flag / inherited default),
passive multi-stage ingestion, dedicated query-string & nested body analysis,
correlation/conflict inspection, mandatory non-overridable secret redaction,
deterministic diffing, and multi-format redacted exports.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.api_parameters.catalogue import (
    STAGE36_PROFILES,
    get_stage36_parameter_schema,
)
from reconx.core.api_parameters.security import validate_safe_export_path
from reconx.core.api_parameters.service import api_param_service


app = typer.Typer(
    name="api-parameters",
    help="API Parameter & Query-String Intelligence across endpoints, OpenAPI specs, JS, forms & history (Stage 36).",
    no_args_is_help=True,
)
console = Console()


@app.command("build")
def cmd_build(
    target: str = typer.Option(..., "--target", "-t", help="Target host, domain, or base URL."),
    profile: str = typer.Option("passive_standard", "--profile", "-p", help="Configuration profile."),
    url: Optional[List[str]] = typer.Option(None, "--url", "-u", help="Manual URL/query-string input (repeatable)."),
    js_file: Optional[List[str]] = typer.Option(None, "--js-file", help="Local JavaScript/GraphQL file for static inspection (repeatable)."),
    json_body_file: Optional[List[str]] = typer.Option(None, "--body-file", help="Local JSON body sample file as '/path:METHOD:filepath' or filepath."),
    stage34_session: Optional[str] = typer.Option(None, "--stage34-session", help="Specific Stage 34 endpoint session ID."),
    stage35_session: Optional[str] = typer.Option(None, "--stage35-session", help="Specific Stage 35 schema session ID."),
    stage33_session: Optional[str] = typer.Option(None, "--stage33-session", help="Specific Stage 33 JS session ID."),
    # Discovery booleans (tri-state)
    param_intel: Optional[bool] = typer.Option(None, "--param-intel/--no-param-intel", help="Master switch for Stage 36."),
    query_strings: Optional[bool] = typer.Option(None, "--query-strings/--no-query-strings"),
    js_params: Optional[bool] = typer.Option(None, "--js-params/--no-js-params"),
    spec_params: Optional[bool] = typer.Option(None, "--spec-params/--no-spec-params"),
    form_params: Optional[bool] = typer.Option(None, "--form-params/--no-form-params"),
    http_meta: Optional[bool] = typer.Option(None, "--http-meta/--no-http-meta"),
    graphql_params: Optional[bool] = typer.Option(None, "--graphql-params/--no-graphql-params"),
    historical_params: Optional[bool] = typer.Option(None, "--historical-params/--no-historical-params"),
    # Normalization controls & booleans
    query_decoding: Optional[str] = typer.Option(None, "--query-decoding", help="raw_preserve | strict_single_pass | safe_utf8"),
    unicode_norm: Optional[str] = typer.Option(None, "--unicode-norm", help="NFC | NFKC | none"),
    case_policy: Optional[str] = typer.Option(None, "--case-policy", help="case_sensitive_key | case_insensitive_key"),
    duplicate_policy: Optional[str] = typer.Option(None, "--duplicate-policy", help="preserve_all_occurrences | group_by_key_preserve_values | dedup_identical"),
    array_notation: Optional[bool] = typer.Option(None, "--array-notation/--no-array-notation"),
    nested_notation: Optional[bool] = typer.Option(None, "--nested-notation/--no-nested-notation"),
    max_depth: Optional[int] = typer.Option(None, "--max-depth"),
    max_params_endpoint: Optional[int] = typer.Option(None, "--max-params-endpoint"),
    max_occurrences: Optional[int] = typer.Option(None, "--max-occurrences"),
    # Classification controls & booleans
    classify_sensitivity: Optional[bool] = typer.Option(None, "--classify-sensitivity/--no-classify-sensitivity"),
    normalize_types: Optional[bool] = typer.Option(None, "--normalize-types/--no-normalize-types"),
    infer_required: Optional[bool] = typer.Option(None, "--infer-required/--no-infer-required"),
    retain_unknown: Optional[bool] = typer.Option(None, "--retain-unknown/--no-retain-unknown"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    sensitive_name: Optional[List[str]] = typer.Option(None, "--sensitive-name", help="Custom sensitive parameter name (repeatable)."),
    # Correlation booleans
    match_method: Optional[bool] = typer.Option(None, "--match-method/--no-match-method"),
    match_location: Optional[bool] = typer.Option(None, "--match-location/--no-match-location"),
    match_path: Optional[bool] = typer.Option(None, "--match-path/--no-match-path"),
    detect_conflicts: Optional[bool] = typer.Option(None, "--detect-conflicts/--no-detect-conflicts"),
    preserve_ambiguity: Optional[bool] = typer.Option(None, "--preserve-ambiguity/--no-preserve-ambiguity"),
    # Mandatory Redaction safeguards (CLI parses --no-* cleanly and service forces ON with warning)
    redact_query: Optional[bool] = typer.Option(None, "--redact-query/--no-redact-query"),
    redact_headers: Optional[bool] = typer.Option(None, "--redact-headers/--no-redact-headers"),
    redact_cookies: Optional[bool] = typer.Option(None, "--redact-cookies/--no-redact-cookies"),
    redact_examples: Optional[bool] = typer.Option(None, "--redact-examples/--no-redact-examples"),
    redact_body_examples: Optional[bool] = typer.Option(None, "--redact-body-examples/--no-redact-body-examples"),
    # History & Output booleans
    history: Optional[bool] = typer.Option(None, "--history/--no-history"),
    snapshots: Optional[bool] = typer.Option(None, "--snapshots/--no-snapshots"),
    detect_renames: Optional[bool] = typer.Option(None, "--detect-renames/--no-detect-renames"),
    retention_limit: Optional[int] = typer.Option(None, "--retention-limit"),
    include_provenance: Optional[bool] = typer.Option(None, "--include-provenance/--no-include-provenance"),
    include_sources: Optional[bool] = typer.Option(None, "--include-sources/--no-include-sources"),
    include_confidence: Optional[bool] = typer.Option(None, "--include-confidence/--no-include-confidence"),
    include_history: Optional[bool] = typer.Option(None, "--include-history/--no-include-history"),
    json_out: bool = typer.Option(False, "--json-out", help="Emit structured JSON output."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write formatted export to file."),
):
    """Build or update a Stage 36 API Parameter & Query-String intelligence inventory."""
    explicit = {
        k: v
        for k, v in {
            "enable_parameter_intelligence": param_intel,
            "enable_query_string_extraction": query_strings,
            "enable_js_parameter_extraction": js_params,
            "enable_spec_parameter_extraction": spec_params,
            "enable_html_form_extraction": form_params,
            "enable_http_metadata_correlation": http_meta,
            "enable_graphql_extraction": graphql_params,
            "enable_historical_ingestion": historical_params,
            "query_decoding_policy": query_decoding,
            "unicode_normalization_policy": unicode_norm,
            "case_comparison_policy": case_policy,
            "duplicate_handling_policy": duplicate_policy,
            "enable_array_notation": array_notation,
            "enable_nested_key_notation": nested_notation,
            "max_structural_path_depth": max_depth,
            "max_parameters_per_endpoint": max_params_endpoint,
            "max_occurrences_per_document": max_occurrences,
            "enable_sensitivity_classification": classify_sensitivity,
            "enable_type_normalization": normalize_types,
            "enable_requiredness_inference": infer_required,
            "enable_unknown_classification": retain_unknown,
            "min_confidence_threshold": min_confidence,
            "custom_sensitive_names": sensitive_name or None,
            "enable_method_matching": match_method,
            "enable_location_matching": match_location,
            "enable_structural_path_matching": match_path,
            "enable_type_conflict_detection": detect_conflicts,
            "enable_ambiguity_preservation": preserve_ambiguity,
            "redact_query_values": redact_query,
            "redact_header_values": redact_headers,
            "redact_cookie_values": redact_cookies,
            "redact_example_values": redact_examples,
            "redact_body_examples": redact_body_examples,
            "enable_history_comparison": history,
            "enable_snapshot_creation": snapshots,
            "enable_renamed_candidate_detection": detect_renames,
            "history_retention_limit": retention_limit,
            "include_provenance": include_provenance,
            "include_source_locations": include_sources,
            "include_confidence": include_confidence,
            "include_change_history": include_history,
        }.items()
        if v is not None
    }

    raw_js_sources = []
    for js_path in js_file or []:
        p = Path(js_path)
        if not p.is_file():
            console.print(f"[red]JS file not found:[/red] {js_path}")
            raise typer.Exit(code=1)
        raw_js_sources.append((p.name, p.read_text(encoding="utf-8", errors="replace")))

    raw_json_bodies = []
    for b_spec in json_body_file or []:
        if ":" in b_spec and b_spec.count(":") >= 2:
            ep_part, m_part, fp_part = b_spec.split(":", 2)
        else:
            ep_part, m_part, fp_part = "/", "POST", b_spec
        p = Path(fp_part)
        if not p.is_file():
            console.print(f"[red]Body file not found:[/red] {fp_part}")
            raise typer.Exit(code=1)
        raw_json_bodies.append((ep_part, m_part, p.read_text(encoding="utf-8", errors="replace")))

    try:
        sess = api_param_service.build_inventory(
            target=target,
            profile=profile,
            explicit_overrides=explicit,
            stage34_session_id=stage34_session,
            stage35_session_id=stage35_session,
            stage33_session_id=stage33_session,
            raw_urls=url or None,
            raw_js_sources=raw_js_sources or None,
            raw_json_bodies=raw_json_bodies or None,
        )
    except ValueError as exc:
        console.print(f"[red]Configuration Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if output:
        safe_out = validate_safe_export_path(str(output))
        fmt_val = "json" if safe_out.suffix.lower() == ".json" else (
            "csv" if safe_out.suffix.lower() == ".csv" else (
                "html" if safe_out.suffix.lower() in (".html", ".htm") else "markdown"
            )
        )
        safe_out.write_text(api_param_service.export_session(sess.session_id, fmt=fmt_val), encoding="utf-8")

    if json_out:
        typer.echo(api_param_service.export_session(sess.session_id, fmt="json"))
        return

    c = sess.summary_counts
    table = Table(title=f"Stage 36 API Parameter Intelligence ({sess.session_id})")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="bold")
    table.add_row("Target", sess.target)
    table.add_row("Profile", sess.profile)
    table.add_row("Status", sess.status)
    table.add_row("Canonical Parameters", str(c["total_parameters"]))
    table.add_row("Total Occurrences", str(c["total_occurrences"]))
    table.add_row("Query Structures / Body Props", f"{c['query_string_count']} / {c['body_property_count']}")
    table.add_row("Headers & Cookies / GraphQL", f"{c['header_cookie_count']} / {c['graphql_param_count']}")
    table.add_row("Sensitive Heuristic Candidates", str(c["sensitive_candidates_count"]))
    table.add_row("Conflicts / Shared Groups", f"{c['conflict_count']} / {c['shared_group_count']}")
    console.print(table)
    for w in sess.warnings:
        console.print(f"[yellow]Notice:[/yellow] {w}")


@app.command("list")
def cmd_list(
    session_id: Optional[str] = typer.Option(None, "--session-id", "-s", help="Stage 36 session ID (omit to list sessions)."),
    application: Optional[str] = typer.Option(None, "--app"),
    host: Optional[str] = typer.Option(None, "--host"),
    endpoint: Optional[str] = typer.Option(None, "--endpoint"),
    method: Optional[str] = typer.Option(None, "--method", "-m"),
    location: Optional[str] = typer.Option(None, "--location", "-l"),
    structural_type: Optional[str] = typer.Option(None, "--type"),
    source_stage: Optional[str] = typer.Option(None, "--source"),
    sensitivity: Optional[str] = typer.Option(None, "--sensitivity"),
    requiredness: Optional[str] = typer.Option(None, "--requiredness"),
    semantic: Optional[str] = typer.Option(None, "--semantic"),
    name: Optional[str] = typer.Option(None, "--name"),
    limit: int = typer.Option(50, "--limit", "-n"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List Stage 36 sessions or filtered parameters within a session."""
    if not session_id:
        rows = api_param_service.list_sessions(limit=limit, offset=offset)
        if json_out:
            typer.echo(json.dumps(rows, indent=2, default=str))
            return
        table = Table(title=f"Stage 36 Parameter Intelligence Sessions ({len(rows)})")
        table.add_column("Session ID", style="cyan")
        table.add_column("Target")
        table.add_column("Profile")
        table.add_column("Status")
        table.add_column("Params")
        table.add_column("Conflicts")
        for r in rows:
            table.add_row(r["session_id"], r["target"], r["profile"], r["status"], str(r.get("total_parameters", 0)), str(r.get("conflict_count", 0)))
        console.print(table)
        return

    items = api_param_service.query_parameters(
        session_id,
        application=application,
        host=host,
        endpoint=endpoint,
        method=method,
        location=location,
        structural_type=structural_type,
        source_stage=source_stage,
        sensitivity=sensitivity,
        requiredness=requiredness,
        semantic_category=semantic,
        name_contains=name,
        limit=limit,
        offset=offset,
    )
    if json_out:
        typer.echo(json.dumps([p.model_dump(mode="json") for p in items], indent=2))
        return
    table = Table(title=f"API Parameters ({len(items)})")
    table.add_column("ID", style="cyan")
    table.add_column("Method")
    table.add_column("Endpoint")
    table.add_column("Name")
    table.add_column("Location")
    table.add_column("Type")
    table.add_column("Requiredness")
    table.add_column("Sensitivity")
    for p in items:
        table.add_row(
            p.param_key_id,
            p.http_method,
            p.endpoint_path,
            p.structural_path,
            p.location.value,
            p.structural_type.value,
            p.requiredness.value,
            p.sensitivity_label.value,
        )
    console.print(table)


@app.command("show")
def cmd_show(
    session_id: str = typer.Argument(..., help="Stage 36 session ID."),
    param_key_id: Optional[str] = typer.Option(None, "--param-id", help="Optional parameter ID for full detail."),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Show session summary or detailed single-parameter provenance."""
    sess = api_param_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)

    if param_key_id:
        p = api_param_service.get_parameter_detail(session_id, param_key_id)
        if not p:
            console.print(f"[red]Parameter '{param_key_id}' not found in '{session_id}'.[/red]")
            raise typer.Exit(code=1)
        if json_out:
            typer.echo(p.model_dump_json(indent=2))
            return
        table = Table(title=f"Parameter Detail: {p.structural_path} ({p.param_key_id})")
        table.add_column("Field", style="cyan")
        table.add_column("Value")
        table.add_row("Original / Normalized", f"{p.original_name} / {p.normalized_name}")
        table.add_row("Endpoint", f"{p.http_method} {p.host}{p.endpoint_path}")
        table.add_row("Location / Type", f"{p.location.value} / {p.structural_type.value}")
        table.add_row("Requiredness / Sensitivity", f"{p.requiredness.value} / {p.sensitivity_label.value}")
        table.add_row("Semantic Category", p.semantic_category.value)
        table.add_row("Primary Evidence / Conf", f"{p.primary_evidence.value} ({p.confidence:.2f})")
        table.add_row("Occurrences / Redacted", f"{p.occurrence_count} / {p.is_redacted}")
        console.print(table)
        return

    if json_out:
        typer.echo(api_param_service.export_session(session_id, fmt="json"))
        return

    c = sess.summary_counts
    console.print(
        f"[bold cyan]{sess.session_id}[/bold cyan] target={sess.target} status={sess.status} "
        f"params={c['total_parameters']} occs={c['total_occurrences']} conflicts={c['conflict_count']}"
    )


@app.command("query-strings")
def cmd_query_strings(
    session_id: str = typer.Argument(...),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect ordered query-string occurrences, separators, duplicates, and notation styles."""
    items = api_param_service.get_query_structures(session_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([q.model_dump(mode="json") for q in items], indent=2))
        return
    table = Table(title=f"Query-String Structures ({len(items)})")
    table.add_column("Pos")
    table.add_column("Sep")
    table.add_column("Raw Key", style="cyan")
    table.add_column("Notation")
    table.add_column("Dup Count")
    table.add_column("Empty?")
    table.add_column("Endpoint")
    for q in items:
        table.add_row(str(q.occurrence_position), q.separator_used, q.raw_encoded_key, q.notation_style, str(q.duplicate_count), str(q.has_empty_value), q.endpoint_path)
    console.print(table)


@app.command("body-props")
def cmd_body_props(
    session_id: str = typer.Argument(...),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect nested request/response body schema hierarchy."""
    items = api_param_service.get_body_properties(session_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([b.model_dump(mode="json") for b in items], indent=2))
        return
    table = Table(title=f"Nested Body Properties ({len(items)})")
    table.add_column("Structural Path", style="cyan")
    table.add_column("Type")
    table.add_column("Requiredness")
    table.add_column("Origin")
    table.add_column("Content-Type")
    for b in items:
        table.add_row(b.structural_path, b.declared_type or "-", b.requiredness.value, b.composition_origin, b.content_type)
    console.print(table)


@app.command("headers-cookies")
def cmd_headers_cookies(
    session_id: str = typer.Argument(...),
    kind: Optional[str] = typer.Option(None, "--kind", help="header | cookie"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect header and cookie names separately with mandatory secret redaction."""
    items = api_param_service.get_header_cookies(session_id, kind=kind, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([h.model_dump(mode="json") for h in items], indent=2))
        return
    table = Table(title=f"Headers & Cookies ({len(items)})")
    table.add_column("Kind")
    table.add_column("Name", style="cyan")
    table.add_column("Category")
    table.add_column("Secure/HttpOnly/SameSite")
    table.add_column("Redacted")
    for h in items:
        flags = f"{h.cookie_secure}/{h.cookie_http_only}/{h.cookie_same_site}" if h.kind == "cookie" else "-"
        table.add_row(h.kind, h.original_name, h.category.value, flags, str(h.is_redacted))
    console.print(table)


@app.command("graphql")
def cmd_graphql(
    session_id: str = typer.Argument(...),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect statically extracted GraphQL variables and field arguments."""
    items = api_param_service.get_graphql_params(session_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([g.model_dump(mode="json") for g in items], indent=2))
        return
    table = Table(title=f"GraphQL Parameters ({len(items)})")
    table.add_column("Op Type")
    table.add_column("Operation")
    table.add_column("Kind")
    table.add_column("Name", style="cyan")
    table.add_column("Declared Type")
    table.add_column("Required")
    for g in items:
        table.add_row(g.operation_type, g.operation_name or "-", g.param_kind, g.param_name, g.declared_type or "-", str(g.is_required))
    console.print(table)


@app.command("correlations")
def cmd_correlations(
    session_id: str = typer.Argument(...),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect cross-source parameter correlation verdicts (preserving ambiguity)."""
    items = api_param_service.get_correlations(session_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in items], indent=2))
        return
    table = Table(title=f"Cross-Source Correlations ({len(items)})")
    table.add_column("Method")
    table.add_column("Endpoint")
    table.add_column("Param", style="cyan")
    table.add_column("Classification")
    table.add_column("Conf")
    table.add_column("Stages")
    for c in items:
        table.add_row(c.http_method, c.endpoint_path, c.param_name, c.classification.value, f"{c.confidence:.2f}", ",".join(c.source_stages))
    console.print(table)


@app.command("conflicts")
def cmd_conflicts(
    session_id: str = typer.Argument(...),
    kind: Optional[str] = typer.Option(None, "--kind"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List documented vs observed parameter conflicts (type, location, requiredness)."""
    items = api_param_service.get_conflicts(session_id, kind=kind, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in items], indent=2))
        return
    table = Table(title=f"Parameter Conflicts ({len(items)})")
    table.add_column("Kind", style="yellow")
    table.add_column("Endpoint")
    table.add_column("Param", style="cyan")
    table.add_column("Detail A")
    table.add_column("Detail B")
    for c in items:
        table.add_row(c.conflict_kind.value, f"{c.http_method} {c.endpoint_path}", c.param_name, c.detail_a, c.detail_b)
    console.print(table)


@app.command("shared")
def cmd_shared(
    session_id: str = typer.Argument(...),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List cross-endpoint shared parameter catalogue entries."""
    items = api_param_service.get_shared_groups(session_id, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([g.model_dump(mode="json") for g in items], indent=2))
        return
    table = Table(title=f"Shared Parameter Catalogue ({len(items)})")
    table.add_column("Name", style="cyan")
    table.add_column("Semantic Category")
    table.add_column("Endpoints")
    table.add_column("Locations")
    for g in items:
        table.add_row(g.normalized_name, g.semantic_category.value, str(g.endpoint_count), ",".join(g.locations))
    console.print(table)


@app.command("diff")
def cmd_diff(
    baseline_id: str = typer.Argument(..., help="Baseline snapshot ID (or session ID with --by-sessions)."),
    current_id: str = typer.Argument(..., help="Current snapshot ID (or session ID with --by-sessions)."),
    by_sessions: bool = typer.Option(False, "--by-sessions", help="Compare by Stage 36 session IDs."),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Compare two Stage 36 snapshots and surface newly observed, missing, type & rename changes."""
    try:
        rep = (
            api_param_service.compare_sessions(baseline_id, current_id)
            if by_sessions
            else api_param_service.compare_snapshots(baseline_id, current_id)
        )
    except ValueError as exc:
        console.print(f"[red]Diff Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if json_out:
        typer.echo(rep.model_dump_json(indent=2))
        return
    table = Table(title=f"Parameter Diff ({rep.baseline_snapshot_id} -> {rep.current_snapshot_id})")
    table.add_column("Change Type", style="cyan")
    table.add_column("Identity")
    table.add_column("Field")
    table.add_column("Before -> After")
    for ch in rep.changes:
        table.add_row(ch.change_type.value, ch.param_identity, ch.field_changed, f"{ch.before_summary or '-'} -> {ch.after_summary or '-'}")
    console.print(table)


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    format: str = typer.Option("json", "--format", "-f", help="json | markdown | html | csv"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Safe output file path."),
):
    """Export Stage 36 parameter dossier safely in JSON, Markdown, HTML, or CSV."""
    try:
        rendered = api_param_service.export_session(session_id, fmt=format)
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
    """Display Stage 36 operating profiles and registered parameter catalogue."""
    schema = get_stage36_parameter_schema()
    if json_out:
        typer.echo(json.dumps({"profiles": STAGE36_PROFILES, "parameter_schema": schema.model_dump(mode="json")}, indent=2))
        return
    table = Table(title="Stage 36 Operating Profiles")
    table.add_column("Profile", style="cyan")
    table.add_column("Description")
    table.add_column("Query/Spec/JS")
    table.add_column("Mandatory Redaction")
    for pname, pcfg in STAGE36_PROFILES.items():
        sources = f"{pcfg['enable_query_string_extraction']}/{pcfg['enable_spec_parameter_extraction']}/{pcfg['enable_js_parameter_extraction']}"
        table.add_row(pname, pcfg["description"], sources, "ALWAYS ENFORCED ON")
    console.print(table)
    console.print(f"Registered Parameters: {schema.total_parameters} ({schema.boolean_count} boolean toggles, {schema.non_boolean_count} non-boolean)")


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...)):
    """Cancel an active or recorded Stage 36 parameter session."""
    ok = api_param_service.cancel_session(session_id)
    if not ok:
        console.print(f"[yellow]Session '{session_id}' not active in memory.[/yellow]")
        raise typer.Exit(code=1)
    console.print(f"[green]Cancelled session '{session_id}'.[/green]")
