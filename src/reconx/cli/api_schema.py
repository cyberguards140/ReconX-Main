"""
ReconX Stage 35 — OpenAPI / Swagger / API Schema Discovery & Intelligence CLI (`reconx api-schema`).

Provides tri-state boolean controls (--flag / --no-flag / inherited default),
passive-first discovery, bounded local import, cross-stage correlation, historical diffing,
filtering/pagination, cancellation, and structured multi-format export.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.api_schema.catalogue import (
    STAGE35_PROFILES,
    get_stage35_parameter_schema,
)
from reconx.core.api_schema.security import BoundedParseError
from reconx.core.api_schema.service import api_schema_service


app = typer.Typer(
    name="api-schema",
    help="OpenAPI / Swagger / JSON Schema discovery, parsing, validation, correlation & diffing (Stage 35).",
    no_args_is_help=True,
)
console = Console()


@app.command("discover")
def cmd_discover(
    target: str = typer.Option(..., "--target", "-t", help="Target domain, host, or base URL."),
    profile: str = typer.Option("passive_local", "--profile", "-p", help="Configuration profile."),
    url: Optional[List[str]] = typer.Option(None, "--url", "-u", help="Explicit authorized specification URL (repeatable)."),
    file: Optional[List[str]] = typer.Option(None, "--file", "-F", help="Local JSON/YAML specification file to import (repeatable)."),
    stage34_session: Optional[str] = typer.Option(None, "--stage34-session", help="Specific Stage 34 session ID to correlate against."),
    retrieve: Optional[bool] = typer.Option(None, "--retrieve/--no-retrieve", help="Authorize HTTP GET retrieval (OFF by default in passive profiles)."),
    probe_candidates: Optional[bool] = typer.Option(None, "--probe-candidates/--no-probe-candidates", help="Allow opt-in GET probing of well-known spec paths."),
    local_import: Optional[bool] = typer.Option(None, "--local-import/--no-local-import", help="Enable/disable local file imports."),
    yaml_parsing: Optional[bool] = typer.Option(None, "--yaml/--no-yaml", help="Enable/disable SafeLoader YAML parsing."),
    swagger2: Optional[bool] = typer.Option(None, "--swagger2/--no-swagger2", help="Enable/disable Swagger 2.0 normalization."),
    openapi31: Optional[bool] = typer.Option(None, "--openapi31/--no-openapi31", help="Enable/disable OpenAPI 3.1.x support."),
    openapi32: Optional[bool] = typer.Option(None, "--openapi32/--no-openapi32", help="Enable/disable OpenAPI 3.2.x support."),
    json_schema: Optional[bool] = typer.Option(None, "--json-schema/--no-json-schema", help="Enable/disable standalone JSON Schema parsing."),
    resolve_internal_refs: Optional[bool] = typer.Option(None, "--resolve-internal-refs/--no-resolve-internal-refs", help="Resolve internal #/... $ref pointers."),
    validate: Optional[bool] = typer.Option(None, "--validate/--no-validate", help="Validate specification structure."),
    correlate_stage34: Optional[bool] = typer.Option(None, "--correlate-stage34/--no-correlate-stage34", help="Correlate operations against Stage 34 endpoints."),
    link_js_assets: Optional[bool] = typer.Option(None, "--link-js-assets/--no-link-js-assets", help="Associate frontend assets with documented operations."),
    graph: Optional[bool] = typer.Option(None, "--graph/--no-graph", help="Project schema entities into Stage 22 topology graph."),
    snapshot: Optional[bool] = typer.Option(None, "--snapshot/--no-snapshot", help="Persist immutable SHA-256 spec snapshots."),
    redact_secrets: Optional[bool] = typer.Option(None, "--redact-secrets/--no-redact-secrets", help="Redact embedded secret examples & URL userinfo."),
    allow_private: Optional[bool] = typer.Option(None, "--allow-private/--no-allow-private", help="Authorize private/lab network targets (metadata always blocked)."),
    follow_redirects: Optional[bool] = typer.Option(None, "--follow-redirects/--no-follow-redirects", help="Follow same-scope HTTP redirects."),
    max_bytes: Optional[int] = typer.Option(None, "--max-bytes", help="Maximum specification payload size in bytes."),
    timeout: Optional[float] = typer.Option(None, "--timeout", help="HTTP request timeout in seconds."),
    base_dir: Optional[str] = typer.Option(None, "--base-dir", help="Confining directory for local file imports."),
    allowed_domain: Optional[List[str]] = typer.Option(None, "--allowed-domain", help="Authorized scope domain allowlist."),
    json_out: bool = typer.Option(False, "--json-out", help="Emit structured JSON output."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional output file path."),
):
    """Run Stage 35 API schema discovery, parsing, validation, and correlation."""
    explicit = {
        k: v
        for k, v in {
            "enable_retrieval": retrieve,
            "enable_candidate_probing": probe_candidates,
            "enable_local_import": local_import,
            "enable_yaml_parsing": yaml_parsing,
            "enable_swagger2": swagger2,
            "enable_openapi31": openapi31,
            "enable_openapi32": openapi32,
            "enable_json_schema": json_schema,
            "enable_internal_ref_resolution": resolve_internal_refs,
            "enable_validation": validate,
            "enable_stage34_correlation": correlate_stage34,
            "enable_stage33_asset_linking": link_js_assets,
            "enable_graph_projection": graph,
            "enable_snapshot_history": snapshot,
            "enable_secret_redaction": redact_secrets,
            "allow_private_network": allow_private,
            "follow_redirects": follow_redirects,
            "max_spec_size_bytes": max_bytes,
            "request_timeout_seconds": timeout,
            "base_import_dir": base_dir,
            "allowed_domains": allowed_domain or None,
        }.items()
        if v is not None
    }

    try:
        sess = asyncio.run(
            api_schema_service.discover_and_analyze(
                target=target,
                local_files=file or [],
                spec_urls=url or [],
                profile=profile,
                explicit_overrides=explicit,
                stage34_session_id=stage34_session,
            )
        )
    except ValueError as exc:
        console.print(f"[red]Configuration Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if output:
        fmt_val = "json" if output.suffix.lower() == ".json" else "markdown"
        output.write_text(api_schema_service.export_session(sess.session_id, fmt=fmt_val), encoding="utf-8")

    if json_out:
        typer.echo(api_schema_service.export_session(sess.session_id, fmt="json"))
        return

    c = sess.summary_counts
    table = Table(title=f"Stage 35 API Schema Intelligence ({sess.session_id})")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="bold")
    table.add_row("Target", sess.target)
    table.add_row("Profile", sess.profile)
    table.add_row("Status", sess.status)
    table.add_row("Specs Discovered / Valid", f"{c['specs_discovered']} / {c['specs_valid']}")
    table.add_row("Documented Operations", str(c["total_operations"]))
    table.add_row("Parameters / Components / Sec Schemes", f"{c['total_parameters']} / {c['total_components']} / {c['total_security_schemes']}")
    table.add_row("Refs Total / Unresolved", f"{c['total_references']} / {c['unresolved_references']}")
    table.add_row("Correlated / Doc-Only / Undocumented", f"{sess.coverage.documented_and_observed_count} / {sess.coverage.documented_only_count} / {sess.coverage.undocumented_observed_count}")
    table.add_row("Coverage Ratio", f"{sess.coverage.coverage_ratio:.1%}")
    console.print(table)


@app.command("import-file")
def cmd_import_file(
    file_path: str = typer.Argument(..., help="Local OpenAPI / Swagger / JSON Schema file path."),
    target: str = typer.Option("local", "--target", "-t", help="Associated target identifier."),
    profile: str = typer.Option("passive_local", "--profile", "-p", help="Configuration profile."),
    base_dir: Optional[str] = typer.Option(None, "--base-dir", help="Confining directory blocking path traversal."),
    validate: Optional[bool] = typer.Option(None, "--validate/--no-validate"),
    resolve_internal_refs: Optional[bool] = typer.Option(None, "--resolve-internal-refs/--no-resolve-internal-refs"),
    redact_secrets: Optional[bool] = typer.Option(None, "--redact-secrets/--no-redact-secrets"),
    correlate_stage34: Optional[bool] = typer.Option(None, "--correlate-stage34/--no-correlate-stage34"),
    stage34_session: Optional[str] = typer.Option(None, "--stage34-session"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Safely import and analyze a local JSON/YAML API specification offline."""
    explicit = {
        k: v
        for k, v in {
            "base_import_dir": base_dir,
            "enable_validation": validate,
            "enable_internal_ref_resolution": resolve_internal_refs,
            "enable_secret_redaction": redact_secrets,
            "enable_stage34_correlation": correlate_stage34,
        }.items()
        if v is not None
    }
    try:
        sess = api_schema_service.import_local_file(
            file_path,
            target=target,
            profile=profile,
            explicit_overrides=explicit,
            stage34_session_id=stage34_session,
        )
    except PermissionError as exc:
        console.print(f"[red]Security / Path Traversal Blocked:[/red] {exc}")
        raise typer.Exit(code=2)
    except (FileNotFoundError, BoundedParseError, ValueError) as exc:
        console.print(f"[red]Import Failed:[/red] {exc}")
        raise typer.Exit(code=1)

    if json_out:
        typer.echo(api_schema_service.export_session(sess.session_id, fmt="json"))
        return

    c = sess.summary_counts
    console.print(
        f"[green]Imported[/green] session={sess.session_id} specs={c['specs_discovered']} "
        f"ops={c['total_operations']} valid={c['specs_valid']} redactions={sum(s.redacted_secrets_count for s in sess.specs)}"
    )


@app.command("sessions")
def cmd_sessions(
    limit: int = typer.Option(25, "--limit", "-n"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List Stage 35 API schema intelligence sessions."""
    rows = api_schema_service.list_sessions(limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps(rows, indent=2, default=str))
        return
    table = Table(title="Stage 35 API Schema Sessions")
    table.add_column("Session ID", style="cyan")
    table.add_column("Target")
    table.add_column("Profile")
    table.add_column("Status")
    table.add_column("Specs")
    table.add_column("Operations")
    for r in rows:
        table.add_row(r["session_id"], r["target"], r["profile"], r["status"], str(r.get("specs_discovered", 0)), str(r.get("total_operations", 0)))
    console.print(table)


@app.command("show")
def cmd_show(
    session_id: str = typer.Argument(..., help="Stage 35 session ID."),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect specifications, validation findings, security schemes, and coverage in a session."""
    sess = api_schema_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(api_schema_service.export_session(session_id, fmt="json"))
        return

    table = Table(title=f"API Schema Dossier: {session_id} ({sess.target})")
    table.add_column("Spec ID", style="cyan")
    table.add_column("Title")
    table.add_column("Format")
    table.add_column("Version")
    table.add_column("Status")
    table.add_column("Ops")
    table.add_column("Unresolved $ref")
    for s in sess.specs:
        table.add_row(
            s.spec_id,
            s.title or "-",
            s.detected_format.value,
            s.declared_version or "-",
            s.validation_status.value,
            str(len(s.operations)),
            str(s.unresolved_ref_count),
        )
    console.print(table)
    console.print(
        f"Coverage Ratio: {sess.coverage.coverage_ratio:.1%} | "
        f"Corroborated: {sess.coverage.documented_and_observed_count} | "
        f"Doc-Only: {sess.coverage.documented_only_count} | "
        f"Undocumented Observed: {sess.coverage.undocumented_observed_count}"
    )


@app.command("operations")
def cmd_operations(
    session_id: str = typer.Argument(...),
    method: Optional[str] = typer.Option(None, "--method", "-m"),
    path: Optional[str] = typer.Option(None, "--path"),
    tag: Optional[str] = typer.Option(None, "--tag"),
    deprecated: Optional[bool] = typer.Option(None, "--deprecated/--no-deprecated"),
    correlation_status: Optional[str] = typer.Option(None, "--correlation-status"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List and filter documented API operations."""
    ops = api_schema_service.get_operations(
        session_id,
        method=method,
        path_contains=path,
        tag=tag,
        deprecated=deprecated,
        correlation_status=correlation_status,
        limit=limit,
        offset=offset,
    )
    if json_out:
        typer.echo(json.dumps([o.model_dump(mode="json") for o in ops], indent=2))
        return
    table = Table(title=f"Documented Operations ({len(ops)})")
    table.add_column("Method", style="cyan")
    table.add_column("Normalized Path")
    table.add_column("Operation ID")
    table.add_column("Params")
    table.add_column("Auth")
    table.add_column("Correlation")
    for op in ops:
        auth = ",".join(s.scheme_name for s in op.security_requirements) or "none"
        table.add_row(op.http_method, op.normalized_path, op.operation_id or "-", str(len(op.parameters)), auth, op.correlation_status)
    console.print(table)


@app.command("components")
def cmd_components(
    session_id: str = typer.Argument(...),
    kind: Optional[str] = typer.Option(None, "--kind"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List normalized schema components & definitions."""
    comps = api_schema_service.get_components(session_id, kind=kind, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in comps], indent=2))
        return
    table = Table(title=f"Schema Components ({len(comps)})")
    table.add_column("Kind")
    table.add_column("Name", style="cyan")
    table.add_column("Type")
    table.add_column("Required")
    table.add_column("Refs")
    for c in comps:
        table.add_row(c.component_kind, c.name, c.schema_type or "-", str(len(c.required_fields)), str(c.referenced_count))
    console.print(table)


@app.command("security-schemes")
def cmd_security_schemes(
    session_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """List declared API authentication & security schemes."""
    schemes = api_schema_service.get_security_schemes(session_id)
    if json_out:
        typer.echo(json.dumps([s.model_dump(mode="json") for s in schemes], indent=2))
        return
    table = Table(title=f"Security Schemes ({len(schemes)})")
    table.add_column("Name", style="cyan")
    table.add_column("Type")
    table.add_column("Scheme / In")
    table.add_column("Global")
    table.add_column("Scopes")
    for s in schemes:
        detail = s.http_scheme or (f"{s.api_key_in}:{s.api_key_name}" if s.api_key_name else "-")
        table.add_row(s.scheme_name, s.scheme_type, detail, str(s.is_global), ", ".join(s.scopes[:5]))
    console.print(table)


@app.command("refs")
def cmd_refs(
    session_id: str = typer.Argument(...),
    unresolved_only: bool = typer.Option(False, "--unresolved-only"),
    limit: int = typer.Option(100, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Inspect internal and external $ref pointers and resolution statuses."""
    refs = api_schema_service.get_references(session_id, unresolved_only=unresolved_only, limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in refs], indent=2))
        return
    table = Table(title=f"Schema References ({len(refs)})")
    table.add_column("Source Pointer")
    table.add_column("$ref")
    table.add_column("Kind")
    table.add_column("Status")
    for r in refs:
        table.add_row(r.source_pointer, r.raw_ref, r.ref_kind.value, r.resolution_status.value)
    console.print(table)


@app.command("diff")
def cmd_diff(
    baseline_id: str = typer.Argument(..., help="Baseline snapshot ID (or session ID with --by-sessions)."),
    current_id: str = typer.Argument(..., help="Current snapshot ID (or session ID with --by-sessions)."),
    by_sessions: bool = typer.Option(False, "--by-sessions", help="Interpret IDs as Stage 35 session IDs rather than snapshot IDs."),
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Compare two specification snapshots and highlight breaking vs non-breaking changes."""
    try:
        report = (
            api_schema_service.compare_sessions(baseline_id, current_id)
            if by_sessions
            else api_schema_service.compare_snapshots(baseline_id, current_id)
        )
    except ValueError as exc:
        console.print(f"[red]Diff Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if json_out:
        typer.echo(report.model_dump_json(indent=2))
        return

    table = Table(title=f"Schema Diff: {report.baseline_snapshot_id} -> {report.current_snapshot_id}")
    table.add_column("Category")
    table.add_column("Type")
    table.add_column("Impact")
    table.add_column("Subject", style="cyan")
    table.add_column("Before -> After")
    for ch in report.changes:
        table.add_row(
            ch.category.value,
            ch.change_type.value,
            ch.impact.value,
            ch.subject_path,
            f"{ch.before_summary or '-'} -> {ch.after_summary or '-'}",
        )
    console.print(table)


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    format: str = typer.Option("json", "--format", "-f", help="Export format: json, markdown, html, csv"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Optional output file path."),
):
    """Export Stage 35 schema session as JSON, Markdown, HTML, or CSV."""
    try:
        rendered = api_schema_service.export_session(session_id, fmt=format)
    except ValueError as exc:
        console.print(f"[red]Export Error:[/red] {exc}")
        raise typer.Exit(code=1)

    if output:
        output.write_text(rendered, encoding="utf-8")
        console.print(f"[green]Exported[/green] to {output}")
    else:
        typer.echo(rendered)


@app.command("profiles")
def cmd_profiles(
    json_out: bool = typer.Option(False, "--json-out"),
):
    """Display Stage 35 configuration profiles and registered parameter catalogue."""
    schema = get_stage35_parameter_schema()
    if json_out:
        typer.echo(json.dumps({"profiles": STAGE35_PROFILES, "parameter_schema": schema.model_dump(mode="json")}, indent=2))
        return
    table = Table(title="Stage 35 Profiles")
    table.add_column("Profile", style="cyan")
    table.add_column("Description")
    table.add_column("Retrieval")
    table.add_column("Candidate Probe")
    for pname, pcfg in STAGE35_PROFILES.items():
        table.add_row(pname, pcfg["description"], str(pcfg["enable_retrieval"]), str(pcfg["enable_candidate_probing"]))
    console.print(table)
    console.print(f"Registered Parameters: {schema.total_parameters} ({schema.boolean_count} boolean toggles)")


@app.command("cancel")
def cmd_cancel(
    session_id: str = typer.Argument(...),
):
    """Cancel an active or recorded Stage 35 session."""
    ok = api_schema_service.cancel_session(session_id)
    if not ok:
        console.print(f"[yellow]Session '{session_id}' not active in memory.[/yellow]")
        raise typer.Exit(code=1)
    console.print(f"[green]Cancelled session '{session_id}'.[/green]")
