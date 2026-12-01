"""
ReconX Stage 38 — Technology Fingerprinting & Web Application Technology Intelligence CLI (`reconx tech-intel`).

Provides tri-state boolean controls (--flag / --no-flag / inherited default),
passive multi-stage correlation, version & conflict inspection, false-positive override
management, ReDoS-safe local rule testing/importing, Stage 22 graph projection queries,
temporal snapshot diffing, and redacted multi-format exports.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.tech_intel.catalogue import STAGE38_PROFILES, get_stage38_parameter_schema
from reconx.core.tech_intel.models import (
    FalsePositiveAction,
    ImportedRulePolicy,
    RuleValidationMode,
    TechCategory,
)
from reconx.core.tech_intel.security import validate_safe_export_path
from reconx.core.tech_intel.service import tech_intel_service


app = typer.Typer(
    name="tech-intel",
    help="Technology Fingerprinting & Web Application Technology Intelligence (Stage 38).",
    no_args_is_help=True,
)
console = Console()


def _load_source_pairs(specs: Optional[List[str]], default_prefix: str) -> Optional[List[Tuple[str, str]]]:
    if not specs:
        return None
    pairs: List[Tuple[str, str]] = []
    for item in specs:
        if "=" in item and not Path(item).exists():
            url, path_str = item.split("=", 1)
        else:
            path_str = item
            url = f"{default_prefix}/{Path(path_str).name}"
        p = Path(path_str)
        if not p.exists():
            console.print(f"[red]Source file not found: {path_str}[/red]")
            raise typer.Exit(code=1)
        pairs.append((url.strip(), p.read_text(encoding="utf-8", errors="ignore")))
    return pairs


@app.command("scan")
def cmd_scan(
    target: str = typer.Option(..., "--target", "-t", help="Target host, domain, or base URL."),
    profile: str = typer.Option("passive_standard", "--profile", "-p", help="Configuration profile."),
    html_file: Optional[List[str]] = typer.Option(None, "--html-file", help="Local HTML fixture ('url=path' or file path, repeatable)."),
    js_file: Optional[List[str]] = typer.Option(None, "--js-file", help="Local JS asset ('url=path' or file path, repeatable)."),
    css_file: Optional[List[str]] = typer.Option(None, "--css-file", help="Local CSS asset ('url=path' or file path, repeatable)."),
    http_json: Optional[Path] = typer.Option(None, "--http-json", help="JSON file of passive HTTP response dicts."),
    stage30_snapshot: Optional[str] = typer.Option(None, "--stage30-snapshot", help="Specific Stage 30 snapshot ID."),
    stage31_session: Optional[str] = typer.Option(None, "--stage31-session", help="Specific Stage 31 session ID."),
    stage32_session: Optional[str] = typer.Option(None, "--stage32-session", help="Specific Stage 32 session ID."),
    stage33_session: Optional[str] = typer.Option(None, "--stage33-session", help="Specific Stage 33 session ID."),
    stage34_session: Optional[str] = typer.Option(None, "--stage34-session", help="Specific Stage 34 session ID."),
    stage35_session: Optional[str] = typer.Option(None, "--stage35-session", help="Specific Stage 35 session ID."),
    stage36_session: Optional[str] = typer.Option(None, "--stage36-session", help="Specific Stage 36 session ID."),
    stage37_session: Optional[str] = typer.Option(None, "--stage37-session", help="Specific Stage 37 session ID."),
    # Discovery & Category booleans (tri-state)
    enable_tech_fingerprinting: Optional[bool] = typer.Option(None, "--tech-fp/--no-tech-fp"),
    enable_web_server_detection: Optional[bool] = typer.Option(None, "--detect-servers/--no-detect-servers"),
    enable_frontend_framework_detection: Optional[bool] = typer.Option(None, "--detect-frontend/--no-detect-frontend"),
    enable_js_library_detection: Optional[bool] = typer.Option(None, "--detect-js-libs/--no-detect-js-libs"),
    enable_css_framework_detection: Optional[bool] = typer.Option(None, "--detect-css/--no-detect-css"),
    enable_backend_framework_detection: Optional[bool] = typer.Option(None, "--detect-backend/--no-detect-backend"),
    enable_cms_detection: Optional[bool] = typer.Option(None, "--detect-cms/--no-detect-cms"),
    enable_build_tool_detection: Optional[bool] = typer.Option(None, "--detect-bundlers/--no-detect-bundlers"),
    enable_api_tech_detection: Optional[bool] = typer.Option(None, "--detect-api-tech/--no-detect-api-tech"),
    enable_auth_tech_detection: Optional[bool] = typer.Option(None, "--detect-auth/--no-detect-auth"),
    enable_database_signal_detection: Optional[bool] = typer.Option(None, "--detect-databases/--no-detect-databases"),
    enable_cdn_hosting_correlation: Optional[bool] = typer.Option(None, "--detect-cdn/--no-detect-cdn"),
    enable_analytics_integration_detection: Optional[bool] = typer.Option(None, "--detect-analytics/--no-detect-analytics"),
    enable_language_runtime_detection: Optional[bool] = typer.Option(None, "--detect-languages/--no-detect-languages"),
    enable_version_extraction: Optional[bool] = typer.Option(None, "--extract-versions/--no-extract-versions"),
    enable_evidence_correlation: Optional[bool] = typer.Option(None, "--correlate-evidence/--no-correlate-evidence"),
    enable_historical_comparison: Optional[bool] = typer.Option(None, "--history/--no-history"),
    enable_third_party_classification: Optional[bool] = typer.Option(None, "--classify-third-party/--no-classify-third-party"),
    enable_page_level_detection: Optional[bool] = typer.Option(None, "--page-scope/--no-page-scope"),
    enable_asset_level_detection: Optional[bool] = typer.Option(None, "--asset-scope/--no-asset-scope"),
    enable_graph_integration: Optional[bool] = typer.Option(None, "--graph/--no-graph"),
    enable_external_adapter_ingestion: Optional[bool] = typer.Option(None, "--ingest-adapters/--no-ingest-adapters"),
    enable_unknown_retention: Optional[bool] = typer.Option(None, "--retain-unknown/--no-retain-unknown"),
    enable_alias_normalization: Optional[bool] = typer.Option(None, "--normalize-aliases/--no-normalize-aliases"),
    enable_false_positive_filtering: Optional[bool] = typer.Option(None, "--apply-fp/--no-apply-fp"),
    allow_cancellation: Optional[bool] = typer.Option(None, "--allow-cancel/--no-allow-cancel"),
    allow_user_rules: Optional[bool] = typer.Option(None, "--user-rules/--no-user-rules"),
    # Mandatory Privacy Guards (tri-state CLI accepts --no-* and enforces ON with warning)
    redact_sensitive_headers: Optional[bool] = typer.Option(None, "--redact-headers/--no-redact-headers"),
    redact_cookie_values: Optional[bool] = typer.Option(None, "--redact-cookies/--no-redact-cookies"),
    redact_secrets: Optional[bool] = typer.Option(None, "--redact-secrets/--no-redact-secrets"),
    redact_exports: Optional[bool] = typer.Option(None, "--redact-exports/--no-redact-exports"),
    # Output booleans
    output_json: Optional[bool] = typer.Option(None, "--out-json/--no-out-json"),
    output_markdown: Optional[bool] = typer.Option(None, "--out-md/--no-out-md"),
    output_html: Optional[bool] = typer.Option(None, "--out-html/--no-out-html"),
    output_csv: Optional[bool] = typer.Option(None, "--out-csv/--no-out-csv"),
    include_evidence: Optional[bool] = typer.Option(None, "--include-evidence/--no-include-evidence"),
    include_confidence: Optional[bool] = typer.Option(None, "--include-confidence/--no-include-confidence"),
    include_version_candidates: Optional[bool] = typer.Option(None, "--include-versions/--no-include-versions"),
    include_historical_changes: Optional[bool] = typer.Option(None, "--include-history/--no-include-history"),
    include_false_positives: Optional[bool] = typer.Option(None, "--include-fps/--no-include-fps"),
    include_provenance: Optional[bool] = typer.Option(None, "--include-provenance/--no-include-provenance"),
    # Non-boolean controls
    min_confidence_threshold: Optional[float] = typer.Option(None, "--min-confidence"),
    header_evidence_weight: Optional[float] = typer.Option(None, "--weight-header"),
    body_evidence_weight: Optional[float] = typer.Option(None, "--weight-body"),
    asset_evidence_weight: Optional[float] = typer.Option(None, "--weight-asset"),
    duplicate_evidence_policy: Optional[str] = typer.Option(None, "--dup-evidence"),
    conflicting_evidence_policy: Optional[str] = typer.Option(None, "--conflict-policy"),
    version_matching_policy: Optional[str] = typer.Option(None, "--version-policy"),
    max_rules_per_run: Optional[int] = typer.Option(None, "--max-rules"),
    max_evidence_per_tech: Optional[int] = typer.Option(None, "--max-evidence-tech"),
    max_assets_processed: Optional[int] = typer.Option(None, "--max-assets"),
    max_response_metadata_bytes: Optional[int] = typer.Option(None, "--max-body-bytes"),
    max_source_excerpt_length: Optional[int] = typer.Option(None, "--max-excerpt-len"),
    processing_timeout_seconds: Optional[float] = typer.Option(None, "--timeout"),
    max_concurrency: Optional[int] = typer.Option(None, "--concurrency"),
    max_graph_nodes: Optional[int] = typer.Option(None, "--max-graph-nodes"),
    max_graph_edges: Optional[int] = typer.Option(None, "--max-graph-edges"),
    max_traversal_depth: Optional[int] = typer.Option(None, "--max-depth"),
    rule_catalogue_path: Optional[str] = typer.Option(None, "--catalogue-path"),
    user_rule_directory: Optional[str] = typer.Option(None, "--user-rules-dir"),
    rule_validation_mode: Optional[str] = typer.Option(None, "--rule-validation"),
    imported_rule_policy: Optional[str] = typer.Option(None, "--import-policy"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Export inventory to safe path (.json, .md, .html, .csv)."),
    json_out: bool = typer.Option(False, "--json-out", help="Emit structured JSON output to stdout."),
) -> None:
    """Execute Stage 38 passive technology fingerprinting over existing evidence and local inputs."""
    raw_http_responses: Optional[List[Dict[str, Any]]] = None
    if http_json is not None:
        if not http_json.exists():
            console.print(f"[red]HTTP JSON file not found: {http_json}[/red]")
            raise typer.Exit(code=1)
        loaded = json.loads(http_json.read_text(encoding="utf-8", errors="ignore"))
        raw_http_responses = loaded if isinstance(loaded, list) else loaded.get("responses", [])

    raw_html_pages = _load_source_pairs(html_file, f"https://{target}/")
    raw_js_assets = _load_source_pairs(js_file, f"https://{target}/assets/js")
    raw_css_assets = _load_source_pairs(css_file, f"https://{target}/assets/css")

    overrides = {
        "enable_tech_fingerprinting": enable_tech_fingerprinting,
        "enable_web_server_detection": enable_web_server_detection,
        "enable_frontend_framework_detection": enable_frontend_framework_detection,
        "enable_js_library_detection": enable_js_library_detection,
        "enable_css_framework_detection": enable_css_framework_detection,
        "enable_backend_framework_detection": enable_backend_framework_detection,
        "enable_cms_detection": enable_cms_detection,
        "enable_build_tool_detection": enable_build_tool_detection,
        "enable_api_tech_detection": enable_api_tech_detection,
        "enable_auth_tech_detection": enable_auth_tech_detection,
        "enable_database_signal_detection": enable_database_signal_detection,
        "enable_cdn_hosting_correlation": enable_cdn_hosting_correlation,
        "enable_analytics_integration_detection": enable_analytics_integration_detection,
        "enable_language_runtime_detection": enable_language_runtime_detection,
        "enable_version_extraction": enable_version_extraction,
        "enable_evidence_correlation": enable_evidence_correlation,
        "enable_historical_comparison": enable_historical_comparison,
        "enable_third_party_classification": enable_third_party_classification,
        "enable_page_level_detection": enable_page_level_detection,
        "enable_asset_level_detection": enable_asset_level_detection,
        "enable_graph_integration": enable_graph_integration,
        "enable_external_adapter_ingestion": enable_external_adapter_ingestion,
        "enable_unknown_retention": enable_unknown_retention,
        "enable_alias_normalization": enable_alias_normalization,
        "enable_false_positive_filtering": enable_false_positive_filtering,
        "allow_cancellation": allow_cancellation,
        "allow_user_rules": allow_user_rules,
        "redact_sensitive_headers": redact_sensitive_headers,
        "redact_cookie_values": redact_cookie_values,
        "redact_secrets": redact_secrets,
        "redact_exports": redact_exports,
        "output_json": output_json,
        "output_markdown": output_markdown,
        "output_html": output_html,
        "output_csv": output_csv,
        "include_evidence": include_evidence,
        "include_confidence": include_confidence,
        "include_version_candidates": include_version_candidates,
        "include_historical_changes": include_historical_changes,
        "include_false_positives": include_false_positives,
        "include_provenance": include_provenance,
        "min_confidence_threshold": min_confidence_threshold,
        "header_evidence_weight": header_evidence_weight,
        "body_evidence_weight": body_evidence_weight,
        "asset_evidence_weight": asset_evidence_weight,
        "duplicate_evidence_policy": duplicate_evidence_policy,
        "conflicting_evidence_policy": conflicting_evidence_policy,
        "version_matching_policy": version_matching_policy,
        "max_rules_per_run": max_rules_per_run,
        "max_evidence_per_tech": max_evidence_per_tech,
        "max_assets_processed": max_assets_processed,
        "max_response_metadata_bytes": max_response_metadata_bytes,
        "max_source_excerpt_length": max_source_excerpt_length,
        "processing_timeout_seconds": processing_timeout_seconds,
        "max_concurrency": max_concurrency,
        "max_graph_nodes": max_graph_nodes,
        "max_graph_edges": max_graph_edges,
        "max_traversal_depth": max_traversal_depth,
        "rule_catalogue_path": rule_catalogue_path,
        "user_rule_directory": user_rule_directory,
        "rule_validation_mode": rule_validation_mode,
        "imported_rule_policy": imported_rule_policy,
    }
    clean_overrides = {k: v for k, v in overrides.items() if v is not None}

    try:
        sess = tech_intel_service.build_technology_inventory(
            target=target,
            profile=profile,
            explicit_overrides=clean_overrides,
            stage30_snapshot_id=stage30_snapshot,
            stage31_session_id=stage31_session,
            stage32_session_id=stage32_session,
            stage33_session_id=stage33_session,
            stage34_session_id=stage34_session,
            stage35_session_id=stage35_session,
            stage36_session_id=stage36_session,
            stage37_session_id=stage37_session,
            raw_http_responses=raw_http_responses,
            raw_html_pages=raw_html_pages,
            raw_js_assets=raw_js_assets,
            raw_css_assets=raw_css_assets,
        )
    except ValueError as exc:
        console.print(f"[red]Stage 38 scan configuration error: {exc}[/red]")
        raise typer.Exit(code=1)

    if output is not None:
        safe_out = validate_safe_export_path(str(output))
        ext = safe_out.suffix.lower().lstrip(".") or "json"
        fmt = {"md": "markdown"}.get(ext, ext)
        if fmt not in {"json", "markdown", "html", "csv"}:
            fmt = "json"
        safe_out.write_text(tech_intel_service.export_session(sess.session_id, fmt=fmt), encoding="utf-8")

    payload = {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "rule_catalogue_version": sess.rule_catalogue_version,
        **sess.summary_counts,
        "graph_metrics": sess.graph_metrics,
        "snapshots": [s.snapshot_id for s in sess.snapshots],
        "warnings": sess.warnings,
    }
    if json_out:
        typer.echo(json.dumps(payload, indent=2))
        return

    for warn in sess.warnings:
        console.print(f"[yellow]Warning:[/yellow] {warn}")

    console.print(
        f"[bold green]Stage 38 Session {sess.session_id}[/bold green] | "
        f"Target: {sess.target} | Profile: {sess.profile} | Status: {sess.status} | "
        f"Catalogue: v{sess.rule_catalogue_version}"
    )
    tbl = Table(title="Stage 38 Technology Inventory")
    tbl.add_column("Technology", style="cyan")
    tbl.add_column("Category")
    tbl.add_column("Vendor")
    tbl.add_column("Version")
    tbl.add_column("State")
    tbl.add_column("Conf", justify="right")
    tbl.add_column("Evidence", justify="right")
    for d in sess.detections:
        if d.is_false_positive:
            continue
        tbl.add_row(
            d.canonical_name,
            d.category.value,
            d.vendor,
            d.version_summary or "-",
            d.detection_state.value,
            f"{d.confidence:.2f}",
            str(len(d.evidence_records)),
        )
    console.print(tbl)


@app.command("sessions")
def cmd_sessions(
    limit: int = typer.Option(25, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List recorded Stage 38 technology fingerprinting sessions."""
    rows = tech_intel_service.list_sessions(limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps(rows, indent=2, default=str))
        return
    tbl = Table(title="Stage 38 Technology Sessions")
    tbl.add_column("Session ID", style="cyan")
    tbl.add_column("Target")
    tbl.add_column("Profile")
    tbl.add_column("Status")
    tbl.add_column("Techs", justify="right")
    tbl.add_column("Evidence", justify="right")
    for r in rows:
        tbl.add_row(
            str(r.get("session_id")),
            str(r.get("target")),
            str(r.get("profile")),
            str(r.get("status")),
            str(r.get("total_technologies", 0)),
            str(r.get("total_evidence", 0)),
        )
    console.print(tbl)


@app.command("list")
def cmd_list(
    session_id: str = typer.Argument(..., help="Stage 38 session ID."),
    application: Optional[str] = typer.Option(None, "--application"),
    page: Optional[str] = typer.Option(None, "--page"),
    asset: Optional[str] = typer.Option(None, "--asset"),
    endpoint: Optional[str] = typer.Option(None, "--endpoint"),
    category: Optional[str] = typer.Option(None, "--category"),
    vendor: Optional[str] = typer.Option(None, "--vendor"),
    technology: Optional[str] = typer.Option(None, "--technology"),
    version: Optional[str] = typer.Option(None, "--version"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    detection_state: Optional[str] = typer.Option(None, "--state"),
    evidence_source: Optional[str] = typer.Option(None, "--evidence-source"),
    has_conflict: Optional[bool] = typer.Option(None, "--conflict/--no-conflict"),
    third_party_only: Optional[bool] = typer.Option(None, "--third-party/--no-third-party"),
    include_fp: bool = typer.Option(False, "--include-fp"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Filter and inspect correlated technology detections for a session."""
    if not tech_intel_service.get_session(session_id):
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = tech_intel_service.query_detections(
        session_id,
        application=application,
        page=page,
        asset=asset,
        endpoint=endpoint,
        category=category,
        vendor=vendor,
        technology=technology,
        version=version,
        min_confidence=min_confidence,
        detection_state=detection_state,
        evidence_source=evidence_source,
        has_conflict=has_conflict,
        third_party_only=third_party_only,
        include_false_positives=include_fp,
        limit=limit,
    )
    if json_out:
        typer.echo(json.dumps([d.model_dump(mode="json") for d in rows], indent=2))
        return
    tbl = Table(title=f"Detections ({len(rows)})")
    tbl.add_column("ID")
    tbl.add_column("Technology", style="cyan")
    tbl.add_column("Category")
    tbl.add_column("App")
    tbl.add_column("Version")
    tbl.add_column("State")
    tbl.add_column("Conf", justify="right")
    for d in rows:
        tbl.add_row(
            d.detection_id,
            d.canonical_name,
            d.category.value,
            d.application,
            d.version_summary or "-",
            d.detection_state.value,
            f"{d.confidence:.2f}",
        )
    console.print(tbl)


@app.command("detail")
def cmd_detail(
    session_id: str = typer.Argument(...),
    detection_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect complete provenance, evidence, versions & conflicts for a single detection."""
    det = tech_intel_service.get_detection_detail(session_id, detection_id)
    if not det:
        console.print(f"[red]Detection '{detection_id}' not found in session '{session_id}'.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(det.model_dump_json(indent=2))
        return
    console.print(f"[bold cyan]{det.canonical_name}[/bold cyan] ({det.category.value}) | Vendor: {det.vendor}")
    console.print(f"App: {det.application} | State: {det.detection_state.value} | Confidence: {det.confidence:.3f}")
    console.print(f"Explanation: {det.confidence_explanation}")
    console.print(f"Version: {det.version_summary or '-'} | Evidence records: {len(det.evidence_records)} | Conflicts: {len(det.conflicts)}")


@app.command("apps")
def cmd_apps(
    session_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Summarize detected technology stack per application."""
    if not tech_intel_service.get_session(session_id):
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = tech_intel_service.get_applications_summary(session_id)
    if json_out:
        typer.echo(json.dumps(rows, indent=2))
        return
    for r in rows:
        names = ", ".join(t["name"] + (f" ({t['version']})" if t["version"] else "") for t in r["technologies"])
        console.print(f"[cyan]{r['application']}[/cyan] ({r['technology_count']} techs): {names}")


@app.command("versions")
def cmd_versions(
    session_id: str = typer.Argument(...),
    precision: Optional[str] = typer.Option(None, "--precision"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect all extracted technology version candidates with precision tags."""
    if not tech_intel_service.get_session(session_id):
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = tech_intel_service.get_versions(session_id, precision=precision)
    if json_out:
        typer.echo(json.dumps(rows, indent=2, default=str))
        return
    tbl = Table(title=f"Version Candidates ({len(rows)})")
    tbl.add_column("Technology", style="cyan")
    tbl.add_column("Original")
    tbl.add_column("Normalized")
    tbl.add_column("Precision")
    tbl.add_column("Method")
    for v in rows:
        tbl.add_row(
            str(v.get("canonical_name")),
            str(v.get("original_version") or "-"),
            str(v.get("normalized_version") or "-"),
            str(v.get("version_precision")),
            str(v.get("extraction_method")),
        )
    console.print(tbl)


@app.command("evidence")
def cmd_evidence(
    session_id: str = typer.Argument(...),
    detection_id: Optional[str] = typer.Option(None, "--detection-id"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List redacted supporting evidence items for a Stage 38 session."""
    sess = tech_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows: List[Dict[str, Any]] = []
    for d in sess.detections:
        if detection_id and d.detection_id != detection_id:
            continue
        for ev in d.evidence_records:
            rows.append({"technology": d.canonical_name, **ev.model_dump(mode="json")})
    rows = rows[:limit]
    if json_out:
        typer.echo(json.dumps(rows, indent=2))
        return
    tbl = Table(title=f"Technology Evidence ({len(rows)})")
    tbl.add_column("Tech")
    tbl.add_column("Rule ID")
    tbl.add_column("Source")
    tbl.add_column("Location")
    tbl.add_column("Excerpt")
    for r in rows:
        tbl.add_row(
            str(r["technology"]),
            str(r["rule_id"]),
            str(r["evidence_source"]),
            str(r["source_location"])[:55],
            str(r.get("raw_excerpt_redacted") or "")[:65],
        )
    console.print(tbl)


@app.command("conflicts")
def cmd_conflicts(
    session_id: str = typer.Argument(...),
    kind: Optional[str] = typer.Option(None, "--kind"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List conflicting or potentially spoofed technology evidence records."""
    if not tech_intel_service.get_session(session_id):
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = tech_intel_service.get_conflicts(session_id, kind=kind)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in rows], indent=2))
        return
    for c in rows:
        console.print(f"[yellow]{c.conflict_kind.value}[/yellow] {c.tech_id}: {c.detail_a} vs {c.detail_b}")


@app.command("fp-reject")
def cmd_fp_reject(
    session_id: str = typer.Option(..., "--session-id"),
    detection_id: Optional[str] = typer.Option(None, "--detection-id"),
    tech_id: Optional[str] = typer.Option(None, "--tech-id"),
    action: str = typer.Option("reject_detection", "--action"),
    corrected_name: Optional[str] = typer.Option(None, "--corrected-name"),
    corrected_category: Optional[str] = typer.Option(None, "--corrected-category"),
    adjusted_confidence: Optional[float] = typer.Option(None, "--adjusted-confidence"),
    reason: str = typer.Option("Manual researcher override", "--reason"),
    note: Optional[str] = typer.Option(None, "--note"),
) -> None:
    """Apply a false-positive rejection or correction override preserving raw evidence."""
    if not detection_id and not tech_id:
        console.print("[red]Specify at least --detection-id or --tech-id.[/red]")
        raise typer.Exit(code=1)
    cat_enum = TechCategory(corrected_category) if corrected_category else None
    ov = tech_intel_service.add_false_positive_override(
        session_id=session_id,
        detection_id=detection_id,
        tech_id=tech_id,
        action=FalsePositiveAction(action),
        corrected_tech_name=corrected_name,
        corrected_category=cat_enum,
        adjusted_confidence=adjusted_confidence,
        reason=reason,
        reviewer_note=note,
    )
    console.print(f"[green]Recorded override {ov.override_id}[/green] ({ov.override_action.value})")


@app.command("fp-list")
def cmd_fp_list(
    session_id: Optional[str] = typer.Option(None, "--session-id"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List recorded false-positive overrides."""
    items = tech_intel_service.list_false_positives(session_id)
    if json_out:
        typer.echo(json.dumps([x.model_dump(mode="json") for x in items], indent=2))
        return
    for x in items:
        console.print(f"{x.override_id} | {x.override_action.value} | det={x.detection_id or '-'} | {x.reason}")


@app.command("catalogue")
def cmd_catalogue(
    category: Optional[str] = typer.Option(None, "--category"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List canonical Stage 38 technology identities in the rule catalogue."""
    items = tech_intel_service.rules.list_catalogue(category=category, limit=limit)
    if json_out:
        typer.echo(json.dumps([c.model_dump(mode="json") for c in items], indent=2))
        return
    for c in items:
        console.print(f"[cyan]{c.canonical_name}[/cyan] ({c.category.value}) — {c.vendor}")


@app.command("rules")
def cmd_rules(
    category: Optional[str] = typer.Option(None, "--category"),
    enabled_only: bool = typer.Option(False, "--enabled-only"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List Stage 38 technology fingerprint rules."""
    rows = tech_intel_service.rules.list_rules(category=category, enabled_only=enabled_only, limit=limit)
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2))
        return
    tbl = Table(title=f"Fingerprint Rules v{tech_intel_service.rules.version} ({len(rows)})")
    tbl.add_column("Rule ID", style="cyan")
    tbl.add_column("Technology")
    tbl.add_column("Category")
    tbl.add_column("Method")
    tbl.add_column("Weight", justify="right")
    tbl.add_column("Enabled")
    for r in rows:
        tbl.add_row(r.rule_id, r.technology_name, r.category.value, r.matching_method.value, f"{r.confidence_weight:.2f}", str(r.enabled))
    console.print(tbl)


@app.command("rule-enable")
def cmd_rule_enable(rule_id: str = typer.Argument(...)) -> None:
    """Enable a fingerprint rule in the Stage 38 catalogue."""
    if not tech_intel_service.rules.set_rule_enabled(rule_id, True):
        console.print(f"[red]Rule '{rule_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]Enabled rule '{rule_id}'[/green]")


@app.command("rule-disable")
def cmd_rule_disable(rule_id: str = typer.Argument(...)) -> None:
    """Disable a fingerprint rule in the Stage 38 catalogue."""
    if not tech_intel_service.rules.set_rule_enabled(rule_id, False):
        console.print(f"[red]Rule '{rule_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[yellow]Disabled rule '{rule_id}'[/yellow]")


@app.command("rule-import")
def cmd_rule_import(
    file_path: Path = typer.Argument(...),
    policy: str = typer.Option("validate_sandbox_only", "--policy"),
) -> None:
    """Validate and import local JSON technology fingerprint rules (no arbitrary code execution)."""
    if not file_path.exists():
        console.print(f"[red]Rule file not found: {file_path}[/red]")
        raise typer.Exit(code=1)
    imported, errs = tech_intel_service.import_rules(
        file_path.read_text(encoding="utf-8", errors="ignore"),
        policy=ImportedRulePolicy(policy),
    )
    console.print(f"[green]Imported {len(imported)} rule(s)[/green]; Errors: {len(errs)}")
    for e in errs:
        console.print(f"[yellow]- {e}[/yellow]")


@app.command("rule-export")
def cmd_rule_export(
    output: Optional[Path] = typer.Option(None, "--output", "-o"),
    builtin: bool = typer.Option(True, "--builtin/--no-builtin"),
) -> None:
    """Export Stage 38 technology fingerprint rules cleanly as JSON."""
    payload = tech_intel_service.rules.export_rules_json(builtin_included=builtin)
    if output is not None:
        safe_out = validate_safe_export_path(str(output))
        safe_out.write_text(payload, encoding="utf-8")
        console.print(f"[green]Exported rules to {safe_out}[/green]")
        return
    typer.echo(payload)


@app.command("rule-test")
def cmd_rule_test(
    rule_id: str = typer.Argument(...),
    sample: Optional[str] = typer.Option(None, "--sample"),
    file: Optional[Path] = typer.Option(None, "--file"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Test a compiled rule strictly offline against a sample header/body/JS snippet."""
    text = sample or ""
    if file is not None:
        if not file.exists():
            console.print(f"[red]Sample file not found: {file}[/red]")
            raise typer.Exit(code=1)
        text = file.read_text(encoding="utf-8", errors="ignore")
    try:
        res = tech_intel_service.rules.test_rule_against_sample(rule_id, text)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(json.dumps(res, indent=2))
        return
    console.print(res)


@app.command("graph")
def cmd_graph(
    session_id: str = typer.Argument(...),
    seed_id: Optional[str] = typer.Option(None, "--seed-id"),
    max_nodes: Optional[int] = typer.Option(None, "--max-nodes"),
    max_edges: Optional[int] = typer.Option(None, "--max-edges"),
    max_depth: Optional[int] = typer.Option(None, "--max-depth"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Query bounded Stage 22 relationship graph projection for a Stage 38 session."""
    try:
        data = tech_intel_service.get_graph_view(
            session_id,
            seed_id=seed_id,
            max_nodes=max_nodes,
            max_edges=max_edges,
            max_depth=max_depth,
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(json.dumps(data, indent=2))
        return
    console.print(
        f"Graph nodes: {len(data['nodes'])} | Edges: {len(data['edges'])} | "
        f"MaxDepth: {data['max_depth']} | Truncated: {data['truncated']}"
    )


@app.command("diff")
def cmd_diff(
    baseline_id: str = typer.Argument(...),
    current_id: str = typer.Argument(...),
    by_sessions: bool = typer.Option(False, "--by-sessions/--by-snapshots"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Compare two Stage 38 snapshots or sessions and report technology stack changes."""
    try:
        rep = (
            tech_intel_service.compare_sessions(baseline_id, current_id)
            if by_sessions
            else tech_intel_service.compare_snapshots(baseline_id, current_id)
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(rep.model_dump_json(indent=2))
        return
    console.print(
        f"Changes: {rep.total_changes} (added={rep.added_count}, removed={rep.no_longer_observed_count}, "
        f"version={rep.version_changed_count}, conf={rep.confidence_changed_count}, rule_ver_changed={rep.rule_version_changed})"
    )


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    fmt: str = typer.Option("json", "--format", "-f", help="json, markdown, html, or csv"),
    output: Optional[Path] = typer.Option(None, "--output", "-o"),
) -> None:
    """Export a Stage 38 technology inventory with mandatory secret & cookie redaction."""
    try:
        rendered = tech_intel_service.export_session(session_id, fmt=fmt)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if output is not None:
        safe_out = validate_safe_export_path(str(output))
        safe_out.write_text(rendered, encoding="utf-8")
        console.print(f"[green]Exported redacted {fmt} report to {safe_out}[/green]")
        return
    typer.echo(rendered)


@app.command("profiles")
def cmd_profiles(
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display Stage 38 configuration profiles and parameter schema summary."""
    schema = get_stage38_parameter_schema()
    if json_out:
        typer.echo(
            json.dumps(
                {
                    "profiles": STAGE38_PROFILES,
                    "schema_summary": {
                        "tool_id": schema.tool_id,
                        "total_parameters": schema.total_parameters,
                        "boolean_count": schema.boolean_count,
                        "non_boolean_count": schema.non_boolean_count,
                        "groups": schema.groups,
                    },
                },
                indent=2,
            )
        )
        return
    console.print(
        f"[bold cyan]Stage 38 `tech_intel` Parameter Schema[/bold cyan]: "
        f"{schema.total_parameters} total ({schema.boolean_count} booleans, {schema.non_boolean_count} non-booleans)"
    )
    for name, data in STAGE38_PROFILES.items():
        console.print(f"- [green]{name}[/green]: {data.get('description', '')}")


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...)) -> None:
    """Cancel a recorded Stage 38 session."""
    if not tech_intel_service.cancel_session(session_id):
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[yellow]Cancelled Stage 38 session '{session_id}'.[/yellow]")
