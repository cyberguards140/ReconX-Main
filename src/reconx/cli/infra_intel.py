"""
ReconX Stage 39 — WAF, CDN, Reverse Proxy & Hosting Infrastructure Intelligence CLI (`reconx infra-intel`).

Supports passive-first correlation across DNS/CNAME chains, Stage 14 ASN/IP/RDAP,
Stage 15 curated cloud/CDN CIDR datasets, Stage 17/21 TLS certificates & ALPN,
Stage 19-20 services/versions, Stage 24 HTTP headers/cookies/cache/WAF indicators,
and Stage 38 technology detections with full 63-parameter CLI parity, analyst
overrides, local ReDoS-safe rule management, Stage 22 graph queries, historical
snapshot diffs, and redacted multi-format exports.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.infra_intel.catalogue import STAGE39_PROFILES, get_stage39_parameter_schema
from reconx.core.infra_intel.models import (
    InfraCategory,
    InfraClassificationRecord,
    OriginEdgeState,
    OverrideAction,
    WafDetectionState,
)
from reconx.core.infra_intel.security import validate_safe_export_path
from reconx.core.infra_intel.service import infra_intel_service


app = typer.Typer(
    name="infra-intel",
    help="WAF, CDN, Reverse Proxy & Hosting Infrastructure Intelligence (Stage 39).",
    no_args_is_help=True,
)
console = Console()


def _load_json_list(path: Optional[Path], key_fallback: str, label: str) -> Optional[List[Dict[str, Any]]]:
    if path is None:
        return None
    if not path.exists():
        console.print(f"[red]{label} JSON file not found: {path}[/red]")
        raise typer.Exit(code=1)
    try:
        loaded = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    except Exception as exc:
        console.print(f"[red]Invalid JSON in {path}: {exc}[/red]")
        raise typer.Exit(code=1)
    if isinstance(loaded, list):
        return [dict(item) for item in loaded if isinstance(item, dict)]
    if isinstance(loaded, dict):
        items = loaded.get(key_fallback, loaded.get("records", loaded.get("items", [])))
        if isinstance(items, list):
            return [dict(item) for item in items if isinstance(item, dict)]
    console.print(f"[red]{label} JSON must be an array or object with '{key_fallback}'.[/red]")
    raise typer.Exit(code=1)


def _render_classification_table(title: str, rows: List[InfraClassificationRecord]) -> None:
    tbl = Table(title=title)
    tbl.add_column("ID", style="dim")
    tbl.add_column("Domain", style="cyan")
    tbl.add_column("Provider", style="green")
    tbl.add_column("Role")
    tbl.add_column("WAF State")
    tbl.add_column("Origin / Edge")
    tbl.add_column("Conf", justify="right")
    tbl.add_column("Band")
    tbl.add_column("Conflict")
    for c in rows:
        tbl.add_row(
            c.classification_id,
            c.domain,
            c.product_name or c.provider_name,
            c.infra_role.value,
            c.waf_state.value,
            c.origin_edge_state.value,
            f"{c.confidence:.2f}",
            c.confidence_band.value,
            "YES" if c.has_conflict else "-",
        )
    console.print(tbl)


@app.command("analyze")
def cmd_analyze(
    target: str = typer.Option(..., "--target", "-t", help="Target domain, host, or scope identifier."),
    profile: str = typer.Option("passive_standard", "--profile", "-p", help="Stage 39 execution profile."),
    dns_json: Optional[Path] = typer.Option(None, "--dns-json", help="JSON file containing DNS/CNAME records."),
    asn_json: Optional[Path] = typer.Option(None, "--asn-json", help="JSON file containing IP/ASN/CIDR/RDAP records."),
    http_json: Optional[Path] = typer.Option(None, "--http-json", help="JSON file containing passive HTTP response dicts."),
    origin_ip: Optional[List[str]] = typer.Option(None, "--origin-ip", help="Explicitly known origin IP (repeatable)."),
    stage38_session: Optional[str] = typer.Option(None, "--stage38-session", help="Specific Stage 38 session ID to reuse."),
    # Classification & feature toggles (17 booleans, tri-state)
    enable_infra_intelligence: Optional[bool] = typer.Option(None, "--infra-intel/--no-infra-intel"),
    enable_cdn_identification: Optional[bool] = typer.Option(None, "--detect-cdn/--no-detect-cdn"),
    enable_waf_identification: Optional[bool] = typer.Option(None, "--detect-waf/--no-detect-waf"),
    enable_reverse_proxy_identification: Optional[bool] = typer.Option(None, "--detect-proxy/--no-detect-proxy"),
    enable_hosting_identification: Optional[bool] = typer.Option(None, "--detect-hosting/--no-detect-hosting"),
    enable_cloud_provider_identification: Optional[bool] = typer.Option(None, "--detect-cloud/--no-detect-cloud"),
    enable_load_balancer_identification: Optional[bool] = typer.Option(None, "--detect-lb/--no-detect-lb"),
    enable_origin_edge_classification: Optional[bool] = typer.Option(None, "--classify-origin-edge/--no-classify-origin-edge"),
    enable_dns_classification: Optional[bool] = typer.Option(None, "--use-dns/--no-use-dns"),
    enable_asn_classification: Optional[bool] = typer.Option(None, "--use-asn/--no-use-asn"),
    enable_http_classification: Optional[bool] = typer.Option(None, "--use-http/--no-use-http"),
    enable_tls_classification: Optional[bool] = typer.Option(None, "--use-tls/--no-use-tls"),
    enable_historical_comparison: Optional[bool] = typer.Option(None, "--history/--no-history"),
    enable_graph_integration: Optional[bool] = typer.Option(None, "--graph/--no-graph"),
    enable_evidence_correlation: Optional[bool] = typer.Option(None, "--correlate-evidence/--no-correlate-evidence"),
    enable_stage38_reuse: Optional[bool] = typer.Option(None, "--reuse-stage38/--no-reuse-stage38"),
    enable_cloud_dataset_matching: Optional[bool] = typer.Option(None, "--cloud-datasets/--no-cloud-datasets"),
    # Opt-in validation, cancellation & custom rules (5 booleans)
    enable_optional_validation: Optional[bool] = typer.Option(None, "--active-validate/--no-active-validate"),
    validation_scope_approved: Optional[bool] = typer.Option(None, "--scope-approved/--no-scope-approved"),
    allow_validation_redirects: Optional[bool] = typer.Option(None, "--val-redirects/--no-val-redirects"),
    allow_cancellation: Optional[bool] = typer.Option(None, "--allow-cancel/--no-allow-cancel"),
    allow_custom_rules: Optional[bool] = typer.Option(None, "--custom-rules/--no-custom-rules"),
    # Mandatory privacy & safety guards (6 booleans; forced ON even if --no-* requested)
    read_only_validation_only: Optional[bool] = typer.Option(None, "--readonly-validation/--no-readonly-validation"),
    redact_sensitive_headers: Optional[bool] = typer.Option(None, "--redact-headers/--no-redact-headers"),
    redact_cookie_values: Optional[bool] = typer.Option(None, "--redact-cookies/--no-redact-cookies"),
    redact_secrets: Optional[bool] = typer.Option(None, "--redact-secrets/--no-redact-secrets"),
    redact_exports: Optional[bool] = typer.Option(None, "--redact-exports/--no-redact-exports"),
    prevent_waf_bypass_probes: Optional[bool] = typer.Option(None, "--prevent-waf-bypass/--no-prevent-waf-bypass"),
    # Output toggles (10 booleans)
    output_json: Optional[bool] = typer.Option(None, "--out-json/--no-out-json"),
    output_markdown: Optional[bool] = typer.Option(None, "--out-md/--no-out-md"),
    output_html: Optional[bool] = typer.Option(None, "--out-html/--no-out-html"),
    output_csv: Optional[bool] = typer.Option(None, "--out-csv/--no-out-csv"),
    include_evidence: Optional[bool] = typer.Option(None, "--include-evidence/--no-include-evidence"),
    include_confidence: Optional[bool] = typer.Option(None, "--include-confidence/--no-include-confidence"),
    include_graph: Optional[bool] = typer.Option(None, "--include-graph/--no-include-graph"),
    include_historical_changes: Optional[bool] = typer.Option(None, "--include-history/--no-include-history"),
    include_conflicts: Optional[bool] = typer.Option(None, "--include-conflicts/--no-include-conflicts"),
    include_provenance: Optional[bool] = typer.Option(None, "--include-provenance/--no-include-provenance"),
    # Non-boolean controls (24 options + profile = 25 total)
    signature_catalogue_path: Optional[str] = typer.Option(None, "--signature-catalogue"),
    min_confidence_threshold: Optional[float] = typer.Option(None, "--min-confidence"),
    dns_evidence_weight: Optional[float] = typer.Option(None, "--weight-dns"),
    asn_evidence_weight: Optional[float] = typer.Option(None, "--weight-asn"),
    http_evidence_weight: Optional[float] = typer.Option(None, "--weight-http"),
    tls_evidence_weight: Optional[float] = typer.Option(None, "--weight-tls"),
    duplicate_evidence_policy: Optional[str] = typer.Option(None, "--dup-policy"),
    conflicting_evidence_policy: Optional[str] = typer.Option(None, "--conflict-policy"),
    classification_policy: Optional[str] = typer.Option(None, "--classification-policy"),
    historical_comparison_window_days: Optional[int] = typer.Option(None, "--history-days"),
    allowed_validation_methods: Optional[str] = typer.Option(None, "--validation-methods"),
    max_validation_requests: Optional[int] = typer.Option(None, "--max-val-reqs"),
    validation_timeout_seconds: Optional[float] = typer.Option(None, "--val-timeout"),
    validation_concurrency: Optional[int] = typer.Option(None, "--val-concurrency"),
    max_validation_response_bytes: Optional[int] = typer.Option(None, "--max-val-bytes"),
    max_domains_processed: Optional[int] = typer.Option(None, "--max-domains"),
    max_dns_records: Optional[int] = typer.Option(None, "--max-dns"),
    max_cname_depth: Optional[int] = typer.Option(None, "--max-cname-depth"),
    max_evidence_records: Optional[int] = typer.Option(None, "--max-evidence"),
    max_graph_nodes: Optional[int] = typer.Option(None, "--max-graph-nodes"),
    max_graph_edges: Optional[int] = typer.Option(None, "--max-graph-edges"),
    max_traversal_depth: Optional[int] = typer.Option(None, "--max-depth"),
    processing_timeout_seconds: Optional[float] = typer.Option(None, "--timeout"),
    max_concurrency: Optional[int] = typer.Option(None, "--concurrency"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Export inventory to safe path (.json, .md, .html, .csv)."),
    json_out: bool = typer.Option(False, "--json-out", help="Emit structured JSON session output to stdout."),
) -> None:
    """Execute Stage 39 passive WAF, CDN, reverse proxy, and hosting infrastructure analysis."""
    raw_dns_records = _load_json_list(dns_json, "records", "DNS")
    raw_ip_asn_records = _load_json_list(asn_json, "records", "ASN/IP")
    raw_http_responses = _load_json_list(http_json, "responses", "HTTP")

    if signature_catalogue_path:
        cat_path = Path(signature_catalogue_path)
        if not cat_path.is_file():
            console.print(f"[red]Signature catalogue file not found: {signature_catalogue_path}[/red]")
            raise typer.Exit(code=1)
        try:
            infra_intel_service.import_rules(cat_path.read_text(encoding="utf-8", errors="ignore"), strict=True)
        except ValueError as exc:
            console.print(f"[red]Invalid signature catalogue '{signature_catalogue_path}': {exc}[/red]")
            raise typer.Exit(code=1)

    overrides: Dict[str, Any] = {
        "enable_infra_intelligence": enable_infra_intelligence,
        "enable_cdn_identification": enable_cdn_identification,
        "enable_waf_identification": enable_waf_identification,
        "enable_reverse_proxy_identification": enable_reverse_proxy_identification,
        "enable_hosting_identification": enable_hosting_identification,
        "enable_cloud_provider_identification": enable_cloud_provider_identification,
        "enable_load_balancer_identification": enable_load_balancer_identification,
        "enable_origin_edge_classification": enable_origin_edge_classification,
        "enable_dns_classification": enable_dns_classification,
        "enable_asn_classification": enable_asn_classification,
        "enable_http_classification": enable_http_classification,
        "enable_tls_classification": enable_tls_classification,
        "enable_historical_comparison": enable_historical_comparison,
        "enable_graph_integration": enable_graph_integration,
        "enable_evidence_correlation": enable_evidence_correlation,
        "enable_stage38_reuse": enable_stage38_reuse,
        "enable_cloud_dataset_matching": enable_cloud_dataset_matching,
        "enable_optional_validation": enable_optional_validation,
        "validation_scope_approved": validation_scope_approved,
        "allow_validation_redirects": allow_validation_redirects,
        "allow_cancellation": allow_cancellation,
        "allow_custom_rules": allow_custom_rules,
        "read_only_validation_only": read_only_validation_only,
        "redact_sensitive_headers": redact_sensitive_headers,
        "redact_cookie_values": redact_cookie_values,
        "redact_secrets": redact_secrets,
        "redact_exports": redact_exports,
        "prevent_waf_bypass_probes": prevent_waf_bypass_probes,
        "output_json": output_json,
        "output_markdown": output_markdown,
        "output_html": output_html,
        "output_csv": output_csv,
        "include_evidence": include_evidence,
        "include_confidence": include_confidence,
        "include_graph": include_graph,
        "include_historical_changes": include_historical_changes,
        "include_conflicts": include_conflicts,
        "include_provenance": include_provenance,
        "signature_catalogue_path": signature_catalogue_path,
        "min_confidence_threshold": min_confidence_threshold,
        "dns_evidence_weight": dns_evidence_weight,
        "asn_evidence_weight": asn_evidence_weight,
        "http_evidence_weight": http_evidence_weight,
        "tls_evidence_weight": tls_evidence_weight,
        "duplicate_evidence_policy": duplicate_evidence_policy,
        "conflicting_evidence_policy": conflicting_evidence_policy,
        "classification_policy": classification_policy,
        "historical_comparison_window_days": historical_comparison_window_days,
        "allowed_validation_methods": allowed_validation_methods,
        "max_validation_requests": max_validation_requests,
        "validation_timeout_seconds": validation_timeout_seconds,
        "validation_concurrency": validation_concurrency,
        "max_validation_response_bytes": max_validation_response_bytes,
        "max_domains_processed": max_domains_processed,
        "max_dns_records": max_dns_records,
        "max_cname_depth": max_cname_depth,
        "max_evidence_records": max_evidence_records,
        "max_graph_nodes": max_graph_nodes,
        "max_graph_edges": max_graph_edges,
        "max_traversal_depth": max_traversal_depth,
        "processing_timeout_seconds": processing_timeout_seconds,
        "max_concurrency": max_concurrency,
    }
    clean_overrides = {k: v for k, v in overrides.items() if v is not None}

    try:
        session = infra_intel_service.analyze_infrastructure(
            target=target,
            profile=profile,
            explicit_overrides=clean_overrides,
            raw_dns_records=raw_dns_records,
            raw_ip_asn_records=raw_ip_asn_records,
            raw_http_responses=raw_http_responses,
            stage38_session_id=stage38_session,
            known_origin_ips=origin_ip,
        )
    except ValueError as exc:
        console.print(f"[red]Analysis error: {exc}[/red]")
        raise typer.Exit(code=1)

    if output is not None:
        try:
            safe_out = validate_safe_export_path(str(output))
        except ValueError as exc:
            console.print(f"[red]Invalid output path: {exc}[/red]")
            raise typer.Exit(code=1)
        ext = safe_out.suffix.lower().lstrip(".") or "json"
        fmt = "markdown" if ext in ("md", "markdown") else ext
        safe_out.write_text(infra_intel_service.export_session(session.session_id, fmt=fmt), encoding="utf-8")
        if not json_out:
            console.print(f"[green]Exported Stage 39 report to {safe_out}[/green]")

    if json_out:
        typer.echo(infra_intel_service.export_session(session.session_id, fmt="json"))
        return

    counts = session.summary_counts
    console.print(
        f"[bold green]Stage 39 Session {session.session_id}[/bold green] | Target: {session.target} | "
        f"Profile: {session.profile} | Status: {session.status} | Ruleset: {session.ruleset_version}"
    )
    console.print(
        f"Classifications: {counts['total_classifications']} (CDN={counts['cdn_count']}, WAF={counts['waf_count']}, "
        f"Proxy={counts['proxy_count']}, Hosting={counts['hosting_count']}, LB={counts['lb_count']}, "
        f"DNS={counts['dns_provider_count']}, Conflicts={counts['conflict_count']})"
    )
    for w in session.warnings:
        console.print(f"[yellow]Warning: {w}[/yellow]")
    if session.classifications:
        _render_classification_table("Stage 39 Infrastructure Classifications", session.classifications)


@app.command("sessions")
def cmd_sessions(
    limit: int = typer.Option(25, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List persisted and in-memory Stage 39 infrastructure intelligence sessions."""
    rows = infra_intel_service.list_sessions(limit=limit, offset=offset)
    if json_out:
        typer.echo(json.dumps(rows, indent=2, default=str))
        return
    tbl = Table(title="Stage 39 Infrastructure Intelligence Sessions")
    tbl.add_column("Session ID", style="cyan")
    tbl.add_column("Target")
    tbl.add_column("Profile")
    tbl.add_column("Status")
    tbl.add_column("Classes", justify="right")
    tbl.add_column("CDNs", justify="right")
    tbl.add_column("WAFs", justify="right")
    tbl.add_column("Hosting", justify="right")
    tbl.add_column("Conflicts", justify="right")
    for r in rows:
        tbl.add_row(
            str(r.get("session_id", "")),
            str(r.get("target", "")),
            str(r.get("profile", "")),
            str(r.get("status", "")),
            str(r.get("total_classifications", 0)),
            str(r.get("cdn_count", 0)),
            str(r.get("waf_count", 0)),
            str(r.get("hosting_count", 0)),
            str(r.get("conflict_count", 0)),
        )
    console.print(tbl)


@app.command("list")
def cmd_list(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    application: Optional[str] = typer.Option(None, "--application"),
    provider: Optional[str] = typer.Option(None, "--provider"),
    category: Optional[str] = typer.Option(None, "--category"),
    waf_state: Optional[str] = typer.Option(None, "--waf-state"),
    origin_edge: Optional[str] = typer.Option(None, "--origin-edge"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    source: Optional[str] = typer.Option(None, "--source"),
    has_conflict: Optional[bool] = typer.Option(None, "--has-conflict/--no-conflict"),
    include_fps: bool = typer.Option(False, "--include-fps/--exclude-fps"),
    limit: int = typer.Option(200, "--limit"),
    offset: int = typer.Option(0, "--offset"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Filter infrastructure classifications for a Stage 39 session."""
    rows = infra_intel_service.query_classifications(
        session_id,
        domain=domain,
        application=application,
        provider=provider,
        category=category,
        waf_state=waf_state,
        origin_edge_state=origin_edge,
        min_confidence=min_confidence,
        evidence_source=source,
        has_conflict=has_conflict,
        include_false_positives=include_fps,
        limit=limit,
        offset=offset,
    )
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2, default=str))
        return
    _render_classification_table(f"Infrastructure Inventory ({session_id})", rows)


def _category_cmd(session_id: str, category: str, title: str, domain: Optional[str], min_conf: Optional[float], limit: int, json_out: bool) -> None:
    rows = infra_intel_service.query_classifications(
        session_id,
        domain=domain,
        category=category,
        min_confidence=min_conf,
        limit=limit,
    )
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2, default=str))
        return
    _render_classification_table(f"{title} ({session_id})", rows)


@app.command("cdns")
def cmd_cdns(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List identified CDN providers and CDN-without-WAF states."""
    _category_cmd(session_id, InfraCategory.CDN.value, "CDN Providers", domain, min_confidence, limit, json_out)


@app.command("wafs")
def cmd_wafs(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List WAF products and CDN edge nodes carrying WAF state classifications."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = [
        c
        for c in sess.classifications
        if not c.is_false_positive
        and (c.infra_role == InfraCategory.WAF or c.waf_state != WafDetectionState.NO_WAF_EVIDENCE)
        and (not domain or domain.lower() in c.domain.lower())
        and (min_confidence is None or c.confidence >= min_confidence)
    ][:limit]
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2, default=str))
        return
    _render_classification_table(f"WAF Products & CDN WAF Posture ({session_id})", rows)


@app.command("hosting")
def cmd_hosting(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List hosting providers, cloud platforms, and managed hosting targets."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    hosting_roles = {InfraCategory.HOSTING_PROVIDER, InfraCategory.CLOUD_PROVIDER, InfraCategory.MANAGED_PLATFORM}
    rows = [
        c
        for c in sess.classifications
        if not c.is_false_positive
        and c.infra_role in hosting_roles
        and (not domain or domain.lower() in c.domain.lower())
        and (min_confidence is None or c.confidence >= min_confidence)
    ][:limit]
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2, default=str))
        return
    _render_classification_table(f"Hosting & Cloud Platforms ({session_id})", rows)


@app.command("proxies")
def cmd_proxies(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List identified reverse proxies and ingress layers."""
    _category_cmd(session_id, InfraCategory.REVERSE_PROXY.value, "Reverse Proxies", domain, min_confidence, limit, json_out)


@app.command("lbs")
def cmd_lbs(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    min_confidence: Optional[float] = typer.Option(None, "--min-confidence"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List load balancer & multi-IP traffic distribution records."""
    _category_cmd(session_id, InfraCategory.LOAD_BALANCER.value, "Load Balancers & Traffic Distribution", domain, min_confidence, limit, json_out)


@app.command("dns-chains")
def cmd_dns_chains(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display CNAME chains, NS/DNS providers, and traffic distribution analysis."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = [d for d in sess.dns_chains if not domain or domain.lower() in d.domain.lower()][:limit]
    if json_out:
        typer.echo(json.dumps([d.model_dump(mode="json") for d in rows], indent=2, default=str))
        return
    tbl = Table(title=f"DNS & CNAME Chains ({session_id})")
    tbl.add_column("Domain", style="cyan")
    tbl.add_column("Final CNAME", style="green")
    tbl.add_column("Hops", justify="right")
    tbl.add_column("DNS Provider")
    tbl.add_column("Distribution")
    tbl.add_column("Loop")
    for d in rows:
        tbl.add_row(d.domain, d.final_target or "-", str(d.hop_count), d.dns_provider or "-", d.traffic_distribution, "LOOP" if d.has_loop else "-")
    console.print(tbl)


@app.command("asn-ips")
def cmd_asn_ips(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    origin_edge: Optional[str] = typer.Option(None, "--origin-edge"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display ASN, CIDR, RDAP & Stage 15 dataset IP associations."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = [
        a
        for a in sess.asn_ip_records
        if (not domain or domain.lower() in a.domain.lower())
        and (not origin_edge or a.origin_edge_state.value.lower() == origin_edge.lower())
    ][:limit]
    if json_out:
        typer.echo(json.dumps([a.model_dump(mode="json") for a in rows], indent=2, default=str))
        return
    tbl = Table(title=f"ASN / IP Ownership ({session_id})")
    tbl.add_column("Domain", style="cyan")
    tbl.add_column("IP")
    tbl.add_column("Scope")
    tbl.add_column("ASN")
    tbl.add_column("AS Org / Dataset")
    tbl.add_column("Origin/Edge")
    tbl.add_column("Anycast")
    for a in rows:
        tbl.add_row(
            a.domain,
            a.ip_address,
            f"v{a.ip_version}/{a.ip_scope}",
            f"AS{a.asn}" if a.asn else "-",
            a.cloud_dataset_provider or a.as_org or a.rdap_org or "-",
            a.origin_edge_state.value,
            "YES" if a.is_anycast else "-",
        )
    console.print(tbl)


@app.command("tls")
def cmd_tls(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display TLS certificate & ALPN correlations against edge providers."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = [t for t in sess.tls_correlations if not domain or domain.lower() in t.domain.lower()][:limit]
    if json_out:
        typer.echo(json.dumps([t.model_dump(mode="json") for t in rows], indent=2, default=str))
        return
    tbl = Table(title=f"TLS Correlations ({session_id})")
    tbl.add_column("Domain", style="cyan")
    tbl.add_column("Issuer")
    tbl.add_column("Subject CN")
    tbl.add_column("SANs", justify="right")
    tbl.add_column("Shared Edge")
    tbl.add_column("Matched Provider")
    tbl.add_column("ALPN")
    for t in rows:
        tbl.add_row(t.domain, t.issuer_org or "-", t.subject_cn or "-", str(t.san_count), "YES" if t.shared_edge_cert else "-", t.matched_provider_id or "-", t.alpn or "-")
    console.print(tbl)


@app.command("origin-edge")
def cmd_origin_edge(
    session_id: str = typer.Argument(...),
    state: Optional[str] = typer.Option(None, "--state"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display conservative origin-versus-edge infrastructure posture."""
    rows = infra_intel_service.query_classifications(session_id, origin_edge_state=state, limit=limit)
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2, default=str))
        return
    _render_classification_table(f"Origin vs Edge Boundary ({session_id})", rows)


@app.command("subdomains")
def cmd_subdomains(
    session_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Compare CDNs, WAFs, reverse proxies & hosting across discovered subdomains."""
    rows = infra_intel_service.get_subdomain_comparison(session_id)
    if json_out:
        typer.echo(json.dumps(rows, indent=2, default=str))
        return
    tbl = Table(title=f"Subdomain Infrastructure Matrix ({session_id})")
    tbl.add_column("Domain", style="cyan")
    tbl.add_column("CDNs", style="green")
    tbl.add_column("WAFs")
    tbl.add_column("Proxies")
    tbl.add_column("Hosting / Cloud")
    tbl.add_column("Origin / Edge")
    for r in rows:
        tbl.add_row(
            r["domain"],
            ", ".join(r["cdns"]) or "-",
            ", ".join(r["wafs"]) or "-",
            ", ".join(r["proxies"]) or "-",
            ", ".join(r["hosting"]) or "-",
            ", ".join(r["origin_edge_states"]) or "-",
        )
    console.print(tbl)


@app.command("evidence")
def cmd_evidence(
    session_id: str = typer.Argument(...),
    classification_id: Optional[str] = typer.Option(None, "--classification-id"),
    source: Optional[str] = typer.Option(None, "--source"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect redacted evidence records for a Stage 39 session."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    evs = []
    for c in sess.classifications:
        if classification_id and c.classification_id != classification_id:
            continue
        for ev in c.evidence_records:
            if source and ev.evidence_source.value.lower() != source.lower():
                continue
            evs.append(ev)
    evs = evs[:limit]
    if json_out:
        typer.echo(json.dumps([e.model_dump(mode="json") for e in evs], indent=2, default=str))
        return
    tbl = Table(title=f"Stage 39 Redacted Evidence ({session_id})")
    tbl.add_column("Rule ID", style="dim")
    tbl.add_column("Source Stage")
    tbl.add_column("Evidence Source")
    tbl.add_column("Location")
    tbl.add_column("Matched Pattern")
    tbl.add_column("Wt", justify="right")
    for e in evs:
        tbl.add_row(e.rule_id, e.source_stage, e.evidence_source.value, e.source_location[:60], e.matched_pattern[:60], f"{e.confidence_contribution:.2f}")
    console.print(tbl)


@app.command("conflicts")
def cmd_conflicts(
    session_id: str = typer.Argument(...),
    domain: Optional[str] = typer.Option(None, "--domain"),
    kind: Optional[str] = typer.Option(None, "--kind"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect preserved infrastructure evidence conflicts."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = [
        cf
        for cf in sess.conflicts
        if (not domain or domain.lower() in cf.domain.lower())
        and (not kind or cf.conflict_kind.value.lower() == kind.lower())
    ][:limit]
    if json_out:
        typer.echo(json.dumps([cf.model_dump(mode="json") for cf in rows], indent=2, default=str))
        return
    tbl = Table(title=f"Infrastructure Evidence Conflicts ({session_id})")
    tbl.add_column("Conflict ID", style="dim")
    tbl.add_column("Domain", style="cyan")
    tbl.add_column("Kind")
    tbl.add_column("Signal A")
    tbl.add_column("Signal B")
    for cf in rows:
        tbl.add_row(cf.conflict_id, cf.domain, cf.conflict_kind.value, cf.detail_a[:50], cf.detail_b[:50])
    console.print(tbl)


@app.command("override")
def cmd_override(
    session_id: str = typer.Argument(...),
    classification_id: Optional[str] = typer.Option(None, "--classification-id"),
    provider_id: Optional[str] = typer.Option(None, "--provider-id"),
    action: str = typer.Option("reject_classification", "--action"),
    corrected_provider: Optional[str] = typer.Option(None, "--corrected-provider"),
    corrected_role: Optional[str] = typer.Option(None, "--corrected-role"),
    confidence: Optional[float] = typer.Option(None, "--confidence"),
    reason: str = typer.Option("Analyst review override", "--reason"),
    note: Optional[str] = typer.Option(None, "--note"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Apply an analyst classification override or false-positive rejection."""
    try:
        act = OverrideAction(action)
        role_enum = InfraCategory(corrected_role) if corrected_role else None
    except ValueError as exc:
        console.print(f"[red]Invalid action or role: {exc}[/red]")
        raise typer.Exit(code=1)
    ov = infra_intel_service.add_override(
        session_id=session_id,
        classification_id=classification_id,
        provider_id=provider_id,
        action=act,
        corrected_provider=corrected_provider,
        corrected_role=role_enum,
        adjusted_confidence=confidence,
        reason=reason,
        reviewer_note=note,
    )
    if json_out:
        typer.echo(ov.model_dump_json(indent=2))
        return
    console.print(f"[green]Recorded override {ov.override_id} ({ov.action.value}) on session {session_id}[/green]")


@app.command("overrides")
def cmd_overrides(
    session_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List recorded analyst overrides for a Stage 39 session."""
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(json.dumps([o.model_dump(mode="json") for o in sess.overrides], indent=2, default=str))
        return
    tbl = Table(title=f"Analyst Overrides ({session_id})")
    tbl.add_column("Override ID", style="dim")
    tbl.add_column("Action")
    tbl.add_column("Classification")
    tbl.add_column("Provider")
    tbl.add_column("Reason")
    for o in sess.overrides:
        tbl.add_row(o.override_id, o.action.value, o.classification_id or "-", o.corrected_provider or o.provider_id or "-", o.reason)
    console.print(tbl)


@app.command("providers")
def cmd_providers(
    category: Optional[str] = typer.Option(None, "--category"),
    limit: int = typer.Option(200, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List canonical Stage 39 CDN, WAF, proxy, LB, cloud & hosting providers."""
    rows = infra_intel_service.rules.list_providers(category=category, limit=limit)
    if json_out:
        typer.echo(json.dumps([p.model_dump(mode="json") for p in rows], indent=2, default=str))
        return
    tbl = Table(title=f"Stage 39 Canonical Provider Catalogue ({len(rows)})")
    tbl.add_column("Provider ID", style="cyan")
    tbl.add_column("Name", style="green")
    tbl.add_column("Category")
    tbl.add_column("ASNs")
    for p in rows:
        tbl.add_row(p.provider_id, p.canonical_name, p.category.value, ", ".join(str(a) for a in p.asns[:5]))
    console.print(tbl)


@app.command("rules")
def cmd_rules(
    category: Optional[str] = typer.Option(None, "--category"),
    enabled_only: bool = typer.Option(False, "--enabled-only"),
    limit: int = typer.Option(500, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List Stage 39 infrastructure detection rules."""
    rows = infra_intel_service.rules.list_rules(category=category, enabled_only=enabled_only, limit=limit)
    if json_out:
        typer.echo(json.dumps([r.model_dump(mode="json") for r in rows], indent=2, default=str))
        return
    tbl = Table(title=f"Stage 39 Detection Rules ({len(rows)} | Ruleset v{infra_intel_service.rules.version})")
    tbl.add_column("Rule ID", style="cyan")
    tbl.add_column("Provider")
    tbl.add_column("Category")
    tbl.add_column("Method")
    tbl.add_column("Enabled")
    tbl.add_column("Wt", justify="right")
    for r in rows:
        tbl.add_row(r.rule_id, r.provider_name, r.category.value, r.matching_method.value, "ON" if r.enabled else "OFF", f"{r.confidence_weight:.2f}")
    console.print(tbl)


@app.command("rule-enable")
def cmd_rule_enable(rule_id: str = typer.Argument(...)) -> None:
    """Enable an infrastructure detection rule in the Stage 39 catalogue."""
    if not infra_intel_service.rules.set_rule_enabled(rule_id, True):
        console.print(f"[red]Rule '{rule_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]Enabled rule '{rule_id}'[/green]")


@app.command("rule-disable")
def cmd_rule_disable(rule_id: str = typer.Argument(...)) -> None:
    """Disable an infrastructure detection rule in the Stage 39 catalogue."""
    if not infra_intel_service.rules.set_rule_enabled(rule_id, False):
        console.print(f"[red]Rule '{rule_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[yellow]Disabled rule '{rule_id}'[/yellow]")


@app.command("rule-import")
def cmd_rule_import(
    file_path: Path = typer.Argument(...),
    strict: bool = typer.Option(True, "--strict/--permissive"),
) -> None:
    """Validate and import local JSON infrastructure rules (ReDoS-safe, declarative only)."""
    if not file_path.exists():
        console.print(f"[red]Rule file not found: {file_path}[/red]")
        raise typer.Exit(code=1)
    try:
        imported, errs = infra_intel_service.import_rules(file_path.read_text(encoding="utf-8", errors="ignore"), strict=strict)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    console.print(f"[green]Imported {len(imported)} rule(s)[/green]; Errors: {len(errs)}")
    for e in errs:
        console.print(f"[yellow]- {e}[/yellow]")


@app.command("rule-test")
def cmd_rule_test(
    rule_id: str = typer.Argument(...),
    sample: Optional[str] = typer.Option(None, "--sample"),
    file: Optional[Path] = typer.Option(None, "--file"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Test a compiled Stage 39 rule locally against a sample header, CNAME, or string."""
    text = sample or ""
    if file is not None:
        if not file.exists():
            console.print(f"[red]Sample file not found: {file}[/red]")
            raise typer.Exit(code=1)
        text = file.read_text(encoding="utf-8", errors="ignore")
    try:
        res = infra_intel_service.rules.test_rule_against_sample(rule_id, text)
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
    """Query bounded Stage 22 relationship graph projection for a Stage 39 session."""
    try:
        data = infra_intel_service.get_graph_view(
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
        typer.echo(json.dumps(data, indent=2, default=str))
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
    """Compare two Stage 39 snapshots or sessions and report infrastructure drift."""
    try:
        rep = (
            infra_intel_service.compare_sessions(baseline_id, current_id)
            if by_sessions
            else infra_intel_service.compare_snapshots(baseline_id, current_id)
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        typer.echo(rep.model_dump_json(indent=2))
        return
    console.print(
        f"Changes: {rep.total_changes} (added={rep.newly_observed_count}, removed={rep.no_longer_observed_count}, "
        f"provider={rep.provider_changed_count}, ip={rep.ip_changed_count}, asn={rep.asn_changed_count}, "
        f"dns_chain={rep.dns_chain_changed_count}, cert={rep.certificate_changed_count})"
    )


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    fmt: str = typer.Option("json", "--format", "-f", help="json, markdown, html, or csv"),
    output: Optional[Path] = typer.Option(None, "--output", "-o"),
) -> None:
    """Export a Stage 39 infrastructure inventory with mandatory header/cookie/secret redaction."""
    try:
        rendered = infra_intel_service.export_session(session_id, fmt=fmt)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if output is not None:
        try:
            safe_out = validate_safe_export_path(str(output))
        except ValueError as exc:
            console.print(f"[red]Invalid output path: {exc}[/red]")
            raise typer.Exit(code=1)
        safe_out.write_text(rendered, encoding="utf-8")
        console.print(f"[green]Exported redacted {fmt} report to {safe_out}[/green]")
        return
    typer.echo(rendered)


@app.command("profiles")
def cmd_profiles(
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display Stage 39 configuration profiles and parameter schema summary."""
    schema = get_stage39_parameter_schema()
    if json_out:
        typer.echo(
            json.dumps(
                {
                    "profiles": STAGE39_PROFILES,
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
        f"[bold cyan]Stage 39 `infra_intel` Parameter Schema[/bold cyan]: "
        f"{schema.total_parameters} total ({schema.boolean_count} booleans, {schema.non_boolean_count} non-booleans)"
    )
    for name, data in STAGE39_PROFILES.items():
        console.print(f"- [green]{name}[/green]: {data.get('description', '')}")


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...)) -> None:
    """Cancel a recorded Stage 39 session."""
    if not infra_intel_service.cancel_session(session_id):
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    console.print(f"[yellow]Cancelled Stage 39 session '{session_id}'.[/yellow]")
