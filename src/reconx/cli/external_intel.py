"""
ReconX Stage 40 — External Intelligence Provider Integration & Enrichment CLI (`reconx external-intel`).

Aliases: `ext-intel`, `ext`.
Never prints plaintext secrets or exports credentials; `--json-out` emits clean parseable JSON only.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.external_intel.catalogue import STAGE40_PROFILES, get_stage40_parameter_schema
from reconx.core.external_intel.models import QueryType
from reconx.core.external_intel.providers.base import ProviderHttpRequest
from reconx.core.external_intel.security import redact_secrets_from_text
from reconx.core.external_intel.service import external_intel_service


app = typer.Typer(
    name="external-intel",
    help="External Intelligence Provider Integration & Unified Enrichment (Stage 40).",
    no_args_is_help=True,
)
console = Console()


def _emit_json(payload: Any) -> None:
    typer.echo(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


def _load_mock_fetcher(mock_json_path: Optional[Path]):
    if mock_json_path is None:
        return None
    if not mock_json_path.exists():
        console.print(f"[red]Mock HTTP fixture not found: {mock_json_path}[/red]")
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
    """List built-in Stage 40 profiles and full parameter schema summary."""
    schema = get_stage40_parameter_schema()
    data = {
        "profiles": STAGE40_PROFILES,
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
    tbl = Table(title=f"Stage 40 Profiles ({schema.total_parameters} parameters)")
    tbl.add_column("Profile", style="cyan")
    tbl.add_column("Default Query Type")
    tbl.add_column("Disclose?")
    tbl.add_column("Reputation?")
    tbl.add_column("Concurrency")
    for name, cfg in STAGE40_PROFILES.items():
        tbl.add_row(
            name,
            str(cfg.get("query_type", "domain_info")),
            str(cfg.get("enable_external_disclosure", True)),
            str(cfg.get("enable_reputation_providers", False)),
            str(cfg.get("max_concurrency", 4)),
        )
    console.print(tbl)


@app.command("providers")
def cmd_providers(
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Filter by category."),
    query_type: Optional[str] = typer.Option(None, "--query-type", "-q", help="Filter by supported query type."),
    enabled_only: bool = typer.Option(False, "--enabled-only", help="Only enabled providers."),
    operational_only: bool = typer.Option(False, "--operational-only", help="Exclude reference-only profiles."),
    json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only."),
) -> None:
    """List registered external intelligence providers without exposing secrets."""
    profs = external_intel_service.list_providers(
        category=category,
        query_type=query_type,
        enabled_only=enabled_only,
        operational_only=operational_only,
    )
    if json_out:
        _emit_json([p.model_dump(mode="json") for p in profs])
        return
    tbl = Table(title=f"External Intelligence Providers ({len(profs)})")
    tbl.add_column("ID", style="cyan")
    tbl.add_column("Name", style="green")
    tbl.add_column("Category")
    tbl.add_column("Auth")
    tbl.add_column("Suitability")
    tbl.add_column("Enabled")
    tbl.add_column("Health")
    for p in profs:
        tbl.add_row(
            p.provider_id,
            p.display_name,
            p.primary_category.value,
            "KEY_REQ" if p.requires_credentials else "KEYLESS",
            p.suitability.value,
            "yes" if p.enabled else "no",
            p.health_status.value,
        )
    console.print(tbl)


@app.command("provider-info")
def cmd_provider_info(
    provider_id: str = typer.Argument(..., help="Provider identifier."),
    json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only."),
) -> None:
    """Show full capability & policy metadata for one provider."""
    prof = external_intel_service.get_provider(provider_id)
    if not prof:
        console.print(f"[red]Unknown external provider '{provider_id}'[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(prof.model_dump(mode="json"))
        return
    console.print(f"[bold cyan]{prof.display_name}[/bold cyan] ({prof.provider_id}) v{prof.api_version}")
    console.print(f"Base URL: {prof.base_url} | Docs: {prof.documentation_url}")
    console.print(f"Category: {prof.primary_category.value} | Auth: {prof.auth_scheme.value} | Credential required: {prof.requires_credentials}")
    console.print(f"Rate limit: {prof.rate_limit_notes} | Free tier: {prof.free_tier_notes}")
    console.print(f"Terms/Limitations: {prof.terms_notes} | {prof.limitations}")


@app.command("provider-capabilities")
def cmd_provider_capabilities(json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only.")) -> None:
    """List capability specs across all registered external providers."""
    profs = external_intel_service.list_providers()
    rows = [
        {
            "provider_id": p.provider_id,
            "display_name": p.display_name,
            "supported_query_types": [q.value for q in p.supported_query_types],
            "capabilities": [c.model_dump(mode="json") for c in p.capabilities],
        }
        for p in profs
    ]
    if json_out:
        _emit_json(rows)
        return
    tbl = Table(title="External Provider Capabilities Matrix")
    tbl.add_column("Provider", style="cyan")
    tbl.add_column("Supported Query Types")
    tbl.add_column("Pagination")
    for p in profs:
        tbl.add_row(
            p.provider_id,
            ", ".join(q.value for q in p.supported_query_types) or "reference_only",
            "yes" if any(c.supports_pagination for c in p.capabilities) else "no",
        )
    console.print(tbl)


@app.command("provider-enable")
def cmd_provider_enable(
    provider_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Enable an external intelligence provider."""
    try:
        p = external_intel_service.toggle_provider(provider_id, True)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    out = {"provider_id": p.provider_id, "enabled": p.enabled, "health_status": p.health_status.value}
    if json_out:
        _emit_json(out)
        return
    console.print(f"[green]Enabled external provider '{p.provider_id}'.[/green]")


@app.command("provider-disable")
def cmd_provider_disable(
    provider_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Disable an external intelligence provider while preserving historical data."""
    try:
        p = external_intel_service.toggle_provider(provider_id, False)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    out = {"provider_id": p.provider_id, "enabled": p.enabled, "health_status": p.health_status.value}
    if json_out:
        _emit_json(out)
        return
    console.print(f"[yellow]Disabled external provider '{p.provider_id}' (historical evidence preserved).[/yellow]")


@app.command("provider-configure")
def cmd_provider_configure(
    provider_id: str = typer.Argument(...),
    config_json: Optional[str] = typer.Option(None, "--config-json", help="Non-secret JSON configuration overrides."),
    api_version: Optional[str] = typer.Option(None, "--api-version", help="Override API version."),
    cache_ttl: Optional[int] = typer.Option(None, "--cache-ttl", help="Override default cache TTL seconds."),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Configure non-secret provider overrides."""
    overrides: Dict[str, Any] = {}
    if config_json:
        overrides.update(json.loads(config_json))
    if api_version:
        overrides["api_version"] = api_version
    if cache_ttl is not None:
        overrides["default_cache_ttl_seconds"] = cache_ttl
    try:
        prof = external_intel_service.configure_provider(provider_id, overrides)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    out = {"provider_id": prof.provider_id, "config_version": prof.config_version, "config_overrides": prof.config_overrides}
    if json_out:
        _emit_json(out)
        return
    console.print(f"[green]Updated non-secret configuration for '{prof.provider_id}' (v{prof.config_version}).[/green]")


@app.command("cred-set")
def cmd_cred_set(
    provider_id: str = typer.Argument(...),
    value: Optional[str] = typer.Option(None, "--value", help="Primary API key or token (avoid shell history if sensitive; omit to prompt)."),
    secret_id: Optional[str] = typer.Option(None, "--secret-id", help="Secondary ID field (e.g. Censys API ID)."),
    secret_key: Optional[str] = typer.Option(None, "--secret-key", help="Secondary secret field (e.g. Censys API Secret)."),
    label: str = typer.Option("default", "--label", help="Credential label."),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Encrypt & store a provider credential in the AES-256-GCM local vault (never prints plaintext)."""
    fields: Dict[str, str] = {}
    if secret_id and secret_key:
        fields["api_id"] = secret_id
        fields["api_secret"] = secret_key
    elif value:
        fields["api_key"] = value
    else:
        entered = typer.prompt(f"Enter API key/token for '{provider_id}'", hide_input=True)
        fields["api_key"] = entered
    try:
        ref = external_intel_service.set_credential(provider_id, fields, label=label)
    except Exception as exc:
        console.print(f"[red]{redact_secrets_from_text(str(exc))}[/red]")
        raise typer.Exit(code=1)
    out = {
        "provider_id": ref.provider_id,
        "cred_ref_id": ref.cred_ref_id,
        "masked_preview": ref.masked_preview,
        "source_kind": ref.source_kind,
        "key_version": ref.key_version,
        "configured": True,
    }
    if json_out:
        _emit_json(out)
        return
    console.print(f"[green]Stored encrypted credential for '{ref.provider_id}' ({ref.masked_preview}).[/green]")


@app.command("cred-status")
def cmd_cred_status(
    provider: Optional[str] = typer.Option(None, "--provider", "-p"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Display masked credential configuration statuses (never returns secrets)."""
    items = external_intel_service.list_credential_statuses()
    if provider:
        items = [x for x in items if x["provider_id"] == provider]
    if json_out:
        _emit_json(items)
        return
    tbl = Table(title="External Credential Vault Status (Masked)")
    tbl.add_column("Provider", style="cyan")
    tbl.add_column("Requires Key")
    tbl.add_column("Configured")
    tbl.add_column("Source")
    tbl.add_column("Masked Preview")
    for it in items:
        tbl.add_row(
            it["provider_id"],
            "yes" if it["requires_credentials"] else "no",
            "yes" if it["configured"] else "no",
            str(it["source_kind"] or "-"),
            it["masked_preview"],
        )
    console.print(tbl)


@app.command("cred-validate")
def cmd_cred_validate(
    provider_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Validate local decryptability and credential formatting."""
    res = external_intel_service.validate_credential(provider_id)
    if json_out:
        _emit_json(res)
        return
    console.print(res)


@app.command("cred-delete")
def cmd_cred_delete(
    provider_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Remove stored encrypted credential for a provider."""
    removed = external_intel_service.delete_credential(provider_id)
    if json_out:
        _emit_json({"provider_id": provider_id, "deleted": removed})
        return
    console.print(f"Credential removal for '{provider_id}': {'deleted' if removed else 'none stored'}.")


@app.command("health")
def cmd_health(
    provider_id: Optional[str] = typer.Argument(None),
    probe_target: Optional[str] = typer.Option(None, "--probe-target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Check readiness/health of one or all external providers."""
    pids = [provider_id] if provider_id else [p.provider_id for p in external_intel_service.list_providers(operational_only=True)]
    results = []
    for pid in pids:
        results.append(asyncio.run(external_intel_service.health_check_provider_async(pid, probe_target=probe_target)))
    if json_out:
        _emit_json(results)
        return
    for r in results:
        console.print(f"{r['provider_id']}: {r['health_status']} ({r.get('detail') or r.get('last_error') or 'ok'})")


@app.command("plan")
def cmd_plan(
    target: str = typer.Option(..., "--target", "-t"),
    query_type: str = typer.Option("domain_info", "--query-type", "-q"),
    profile: str = typer.Option("passive_keyless_public", "--profile", "-p"),
    providers: Optional[str] = typer.Option(None, "--providers"),
    categories: Optional[str] = typer.Option(None, "--categories"),
    force_refresh: bool = typer.Option(False, "--force-refresh"),
    allow_disclosure: Optional[bool] = typer.Option(None, "--allow-disclosure/--no-allow-disclosure"),
    allow_public_submit: Optional[bool] = typer.Option(None, "--allow-public-submit/--no-allow-public-submit"),
    confirm_public_submit: Optional[bool] = typer.Option(None, "--confirm-public-submit/--no-confirm-public-submit"),
    exclude_sensitive_domains: Optional[bool] = typer.Option(None, "--exclude-sensitive-doms/--no-exclude-sensitive-doms"),
    exclude_sensitive: Optional[str] = typer.Option(None, "--exclude-sensitive"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Preview an external intelligence query plan cleanly (`dry_run`, zero outbound requests)."""
    ovr: Dict[str, Any] = {
        "selected_providers": providers,
        "selected_categories": categories,
        "force_refresh": force_refresh,
        "enable_external_disclosure": allow_disclosure,
        "enable_public_submissions": allow_public_submit,
        "public_submission_confirmed": confirm_public_submit,
        "exclude_sensitive_domains": exclude_sensitive_domains,
        "sensitive_domain_patterns": exclude_sensitive,
    }
    clean_ovr = {k: v for k, v in ovr.items() if v is not None}
    plan, disclosures, norm, warn = external_intel_service.plan_query(
        target,
        query_type=QueryType(query_type),
        profile=profile,
        explicit_overrides=clean_ovr,
    )
    payload = {
        "normalized_identifier": norm,
        "plan": plan.model_dump(mode="json"),
        "disclosures": [d.model_dump(mode="json") for d in disclosures],
        "warnings": warn,
    }
    if json_out:
        _emit_json(payload)
        return
    tbl = Table(title=f"Dry-Run Query Plan: {norm} ({plan.query_type.value})")
    tbl.add_column("Provider", style="cyan")
    tbl.add_column("Selected")
    tbl.add_column("Cache Hit")
    tbl.add_column("Est Calls")
    tbl.add_column("Reason / Disclosure")
    for it in plan.items:
        tbl.add_row(
            it.provider_id,
            "YES" if it.selected else "no",
            "yes" if it.will_hit_cache else "no",
            str(it.expected_requests),
            it.skip_reason or it.disclosure_note or "-",
        )
    console.print(tbl)


@app.command("enrich")
def cmd_enrich(
    target: str = typer.Option(..., "--target", "-t", help="Target domain, subdomain, IP, ASN, cert hash, or URL."),
    profile: str = typer.Option("passive_keyless_public", "--profile", "-p"),
    query_type: Optional[str] = typer.Option(None, "--query-type", "-q"),
    providers: Optional[str] = typer.Option(None, "--providers"),
    categories: Optional[str] = typer.Option(None, "--categories"),
    api_version: Optional[str] = typer.Option(None, "--api-version"),
    region: Optional[str] = typer.Option(None, "--region"),
    exclude_sensitive: Optional[str] = typer.Option(None, "--exclude-sensitive"),
    stale_policy: Optional[str] = typer.Option(None, "--stale-policy"),
    ext_intel: Optional[bool] = typer.Option(None, "--ext-intel/--no-ext-intel"),
    domain_providers: Optional[bool] = typer.Option(None, "--domain-providers/--no-domain-providers"),
    dns_providers: Optional[bool] = typer.Option(None, "--dns-providers/--no-dns-providers"),
    ip_asn_providers: Optional[bool] = typer.Option(None, "--ip-asn-providers/--no-ip-asn-providers"),
    ct_providers: Optional[bool] = typer.Option(None, "--ct-providers/--no-ct-providers"),
    asset_providers: Optional[bool] = typer.Option(None, "--asset-providers/--no-asset-providers"),
    url_providers: Optional[bool] = typer.Option(None, "--url-providers/--no-url-providers"),
    rep_providers: Optional[bool] = typer.Option(None, "--rep-providers/--no-rep-providers"),
    tech_infra_providers: Optional[bool] = typer.Option(None, "--tech-infra-providers/--no-tech-infra-providers"),
    dedup_queries: Optional[bool] = typer.Option(None, "--dedup-queries/--no-dedup-queries"),
    batch_queries: Optional[bool] = typer.Option(None, "--batch-queries/--no-batch-queries"),
    paginate: Optional[bool] = typer.Option(None, "--paginate/--no-paginate"),
    dry_run: Optional[bool] = typer.Option(None, "--dry-run/--no-dry-run"),
    normalize: Optional[bool] = typer.Option(None, "--normalize/--no-normalize"),
    correlate: Optional[bool] = typer.Option(None, "--correlate/--no-correlate"),
    detect_conflicts: Optional[bool] = typer.Option(None, "--detect-conflicts/--no-detect-conflicts"),
    history: Optional[bool] = typer.Option(None, "--history/--no-history"),
    graph: Optional[bool] = typer.Option(None, "--graph/--no-graph"),
    reuse_existing: Optional[bool] = typer.Option(None, "--reuse-existing/--no-reuse-existing"),
    allow_disclosure: Optional[bool] = typer.Option(None, "--allow-disclosure/--no-allow-disclosure"),
    allow_public_submit: Optional[bool] = typer.Option(None, "--allow-public-submit/--no-allow-public-submit"),
    confirm_public_submit: Optional[bool] = typer.Option(None, "--confirm-public-submit/--no-confirm-public-submit"),
    allow_reputation: Optional[bool] = typer.Option(None, "--allow-reputation/--no-allow-reputation"),
    exclude_sensitive_doms: Optional[bool] = typer.Option(None, "--exclude-sensitive-doms/--no-exclude-sensitive-doms"),
    exclude_private: Optional[bool] = typer.Option(None, "--exclude-private/--no-exclude-private"),
    exclude_internal_ips: Optional[bool] = typer.Option(None, "--exclude-internal-ips/--no-exclude-internal-ips"),
    exclude_auth_urls: Optional[bool] = typer.Option(None, "--exclude-auth-urls/--no-exclude-auth-urls"),
    block_cred_leak: Optional[bool] = typer.Option(None, "--block-cred-leak/--no-block-cred-leak"),
    redact_exports: Optional[bool] = typer.Option(None, "--redact-exports/--no-redact-exports"),
    redact_logs: Optional[bool] = typer.Option(None, "--redact-logs/--no-redact-logs"),
    ssrf_guard: Optional[bool] = typer.Option(None, "--ssrf-guard/--no-ssrf-guard"),
    no_cost_retries: Optional[bool] = typer.Option(None, "--no-cost-retries/--no-no-cost-retries"),
    respect_retention: Optional[bool] = typer.Option(None, "--respect-retention/--no-respect-retention"),
    cache: Optional[bool] = typer.Option(None, "--cache/--no-cache"),
    force_refresh: Optional[bool] = typer.Option(None, "--force-refresh/--no-force-refresh"),
    retain_stale: Optional[bool] = typer.Option(None, "--retain-stale/--no-retain-stale"),
    store_raw: Optional[bool] = typer.Option(None, "--store-raw/--no-store-raw"),
    retain_normalized: Optional[bool] = typer.Option(None, "--retain-normalized/--no-retain-normalized"),
    retries: Optional[bool] = typer.Option(None, "--retries/--no-retries"),
    circuit_breaker: Optional[bool] = typer.Option(None, "--circuit-breaker/--no-circuit-breaker"),
    respect_quotas: Optional[bool] = typer.Option(None, "--respect-quotas/--no-respect-quotas"),
    allow_cancel: Optional[bool] = typer.Option(None, "--allow-cancel/--no-allow-cancel"),
    out_json: Optional[bool] = typer.Option(None, "--out-json/--no-out-json"),
    out_md: Optional[bool] = typer.Option(None, "--out-md/--no-out-md"),
    out_html: Optional[bool] = typer.Option(None, "--out-html/--no-out-html"),
    out_csv: Optional[bool] = typer.Option(None, "--out-csv/--no-out-csv"),
    include_provider_meta: Optional[bool] = typer.Option(None, "--include-provider-meta/--no-include-provider-meta"),
    include_provenance: Optional[bool] = typer.Option(None, "--include-provenance/--no-include-provenance"),
    include_confidence: Optional[bool] = typer.Option(None, "--include-confidence/--no-include-confidence"),
    include_quota: Optional[bool] = typer.Option(None, "--include-quota/--no-include-quota"),
    include_errors: Optional[bool] = typer.Option(None, "--include-errors/--no-include-errors"),
    include_cache_status: Optional[bool] = typer.Option(None, "--include-cache-status/--no-include-cache-status"),
    include_conflicts: Optional[bool] = typer.Option(None, "--include-conflicts/--no-include-conflicts"),
    max_results: Optional[int] = typer.Option(None, "--max-results"),
    page_size: Optional[int] = typer.Option(None, "--page-size"),
    max_pages: Optional[int] = typer.Option(None, "--max-pages"),
    timeout: Optional[float] = typer.Option(None, "--timeout"),
    max_retries: Optional[int] = typer.Option(None, "--max-retries"),
    backoff: Optional[float] = typer.Option(None, "--backoff"),
    concurrency: Optional[int] = typer.Option(None, "--concurrency"),
    provider_budget: Optional[int] = typer.Option(None, "--provider-budget"),
    run_budget: Optional[int] = typer.Option(None, "--run-budget"),
    query_budget: Optional[int] = typer.Option(None, "--query-budget"),
    cache_ttl: Optional[int] = typer.Option(None, "--cache-ttl"),
    quota_warn_pct: Optional[int] = typer.Option(None, "--quota-warn-pct"),
    cooldown: Optional[int] = typer.Option(None, "--cooldown"),
    max_resp_bytes: Optional[int] = typer.Option(None, "--max-resp-bytes"),
    http_mock_json: Optional[Path] = typer.Option(None, "--http-mock-json", help="Offline fixture map for provider responses."),
    json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only."),
) -> None:
    """Run external intelligence enrichment with complete Stage 40 parameter & privacy control."""
    ovr: Dict[str, Any] = {
        "selected_providers": providers,
        "selected_categories": categories,
        "query_type": query_type,
        "api_version_override": api_version,
        "region_override": region,
        "sensitive_domain_patterns": exclude_sensitive,
        "stale_result_policy": stale_policy,
        "enable_external_intelligence": ext_intel,
        "enable_domain_providers": domain_providers,
        "enable_dns_providers": dns_providers,
        "enable_ip_asn_providers": ip_asn_providers,
        "enable_ct_providers": ct_providers,
        "enable_asset_providers": asset_providers,
        "enable_url_history_providers": url_providers,
        "enable_reputation_providers": rep_providers,
        "enable_tech_infra_providers": tech_infra_providers,
        "enable_query_deduplication": dedup_queries,
        "enable_query_batching": batch_queries,
        "enable_pagination": paginate,
        "dry_run": dry_run,
        "enable_response_normalization": normalize,
        "enable_correlation": correlate,
        "enable_conflict_detection": detect_conflicts,
        "enable_historical_comparison": history,
        "enable_graph_integration": graph,
        "reuse_existing_adapters": reuse_existing,
        "enable_external_disclosure": allow_disclosure,
        "enable_public_submissions": allow_public_submit,
        "public_submission_confirmed": confirm_public_submit,
        "enable_reputation_queries": allow_reputation,
        "exclude_sensitive_domains": exclude_sensitive_doms,
        "exclude_private_assets": exclude_private,
        "exclude_internal_ips": exclude_internal_ips,
        "exclude_authenticated_urls": exclude_auth_urls,
        "block_credential_leakage": block_cred_leak,
        "redact_exports": redact_exports,
        "redact_logs_and_errors": redact_logs,
        "validate_provider_endpoints_ssrf": ssrf_guard,
        "no_cost_retries_only": no_cost_retries,
        "respect_provider_retention_limits": respect_retention,
        "enable_cache": cache,
        "force_refresh": force_refresh,
        "retain_stale_on_failure": retain_stale,
        "store_raw_response_where_permitted": store_raw,
        "retain_normalized_evidence": retain_normalized,
        "enable_retries": retries,
        "enable_circuit_breaker": circuit_breaker,
        "respect_provider_rate_limits": respect_quotas,
        "allow_cancellation": allow_cancel,
        "output_json": out_json,
        "output_markdown": out_md,
        "output_html": out_html,
        "output_csv": out_csv,
        "include_provider_metadata": include_provider_meta,
        "include_provenance": include_provenance,
        "include_confidence": include_confidence,
        "include_quota_usage": include_quota,
        "include_errors": include_errors,
        "include_cache_status": include_cache_status,
        "include_conflicts": include_conflicts,
        "max_results_per_provider": max_results,
        "page_size": page_size,
        "max_pages": max_pages,
        "request_timeout_seconds": timeout,
        "max_retries": max_retries,
        "backoff_base_seconds": backoff,
        "max_concurrency": concurrency,
        "provider_request_budget": provider_budget,
        "per_run_request_budget": run_budget,
        "per_query_budget": query_budget,
        "cache_duration_seconds": cache_ttl,
        "quota_warning_threshold_pct": quota_warn_pct,
        "cooldown_seconds": cooldown,
        "max_response_bytes": max_resp_bytes,
    }
    clean_ovr = {k: v for k, v in ovr.items() if v is not None}
    qt_enum = QueryType(query_type) if query_type else None
    sess = external_intel_service.enrich_target(
        target,
        query_type=qt_enum,
        profile=profile,
        explicit_overrides=clean_ovr,
        http_fetcher=_load_mock_fetcher(http_mock_json),
    )
    if json_out:
        _emit_json(sess.model_dump(mode="json"))
        return
    sc = sess.summary_counts
    console.print(
        f"[bold green]Session {sess.session_id}[/bold green] status=[cyan]{sess.status}[/cyan] "
        f"results={sc['total_results']} cache_hits={sc['cache_hits']} correlations={sc['correlations_count']} conflicts={sc['conflicts_count']}"
    )
    for w in sess.warnings:
        console.print(f"[yellow]! {redact_secrets_from_text(w)}[/yellow]")


@app.command("sessions")
def cmd_sessions(
    target: Optional[str] = typer.Option(None, "--target", "-t"),
    limit: int = typer.Option(25, "--limit", "-n"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List saved Stage 40 external intelligence enrichment sessions."""
    rows = external_intel_service.list_sessions(target=target, limit=limit)
    if json_out:
        _emit_json(rows)
        return
    tbl = Table(title="Stage 40 External Intelligence Sessions")
    tbl.add_column("Session ID", style="cyan")
    tbl.add_column("Target")
    tbl.add_column("Profile")
    tbl.add_column("Status")
    tbl.add_column("Results", justify="right")
    for r in rows:
        tbl.add_row(r["session_id"], r["target"], r["profile"], r["status"], str((r.get("metrics") or {}).get("total_results", 0)))
    console.print(tbl)


@app.command("results")
def cmd_results(
    session_id: str = typer.Argument(...),
    provider: Optional[str] = typer.Option(None, "--provider"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Show normalized results for a Stage 40 session."""
    sess = external_intel_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Session '{session_id}' not found.[/red]")
        raise typer.Exit(code=1)
    rows = [r for r in sess.results if not provider or r.provider_id == provider]
    if json_out:
        _emit_json([r.model_dump(mode="json") for r in rows])
        return
    tbl = Table(title=f"External Intel Results ({session_id})")
    tbl.add_column("Provider", style="cyan")
    tbl.add_column("Category")
    tbl.add_column("Entity")
    tbl.add_column("Cache")
    tbl.add_column("Confidence")
    for r in rows:
        tbl.add_row(r.provider_id, r.data_category.value, r.normalized_entity, r.cache_status, r.provider_confidence_raw or "-")
    console.print(tbl)


@app.command("correlations")
def cmd_correlations(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List native Stages 9-39 <-> external correlations for a session."""
    sess = external_intel_service.get_session(session_id)
    if not sess:
        raise typer.Exit(code=1)
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in sess.correlations])
        return
    for c in sess.correlations:
        console.print(f"[{c.agreement_state}] {c.correlation_domain}: {c.entity_value} <- {c.external_provider_id} ({c.native_stage or 'new'})")


@app.command("conflicts")
def cmd_conflicts(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List disagreements and stale/incomplete conflicts preserved for a session."""
    sess = external_intel_service.get_session(session_id)
    if not sess:
        raise typer.Exit(code=1)
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in sess.conflicts])
        return
    for cf in sess.conflicts:
        console.print(f"[yellow]{cf.conflict_kind.value}[/yellow] {cf.entity_key}: {cf.detail_a} vs {cf.detail_b}")


@app.command("disclosures")
def cmd_disclosures(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """List outbound target disclosure audit records for a session."""
    sess = external_intel_service.get_session(session_id)
    if not sess:
        raise typer.Exit(code=1)
    if json_out:
        _emit_json([d.model_dump(mode="json") for d in sess.disclosures])
        return
    for d in sess.disclosures:
        console.print(f"{d.provider_id} <- {d.submitted_identifier} (blocked={d.blocked}, confirmed={d.confirmed_by_operator})")


@app.command("quotas")
def cmd_quotas(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Show provider rate-limit, quota usage, and circuit breaker states."""
    qs = external_intel_service.list_quotas()
    if json_out:
        _emit_json([q.model_dump(mode="json") for q in qs])
        return
    tbl = Table(title="External Provider Quotas & Circuit Breakers")
    tbl.add_column("Provider", style="cyan")
    tbl.add_column("Day Used / Limit")
    tbl.add_column("Circuit")
    tbl.add_column("Paused")
    for q in qs:
        tbl.add_row(q.provider_id, f"{q.requests_made_day}/{q.daily_limit or '∞'}", q.circuit_state.value, str(q.manual_paused))
    console.print(tbl)


@app.command("cache-list")
def cmd_cache_list(
    provider: Optional[str] = typer.Option(None, "--provider"),
    limit: int = typer.Option(100, "--limit"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect cached external intelligence entries."""
    entries = external_intel_service.list_cache(provider_id=provider, limit=limit)
    if json_out:
        _emit_json([e.model_dump(mode="json") for e in entries])
        return
    for e in entries:
        console.print(f"{e.cache_key} | {e.provider_id} | {e.query_type.value}:{e.normalized_query} | stale={e.is_stale} | hits={e.hit_count}")


@app.command("cache-invalidate")
def cmd_cache_invalidate(
    provider: Optional[str] = typer.Option(None, "--provider"),
    query: Optional[str] = typer.Option(None, "--query"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Invalidate matching cached responses."""
    cnt = external_intel_service.invalidate_cache(provider_id=provider, normalized_query=query)
    if json_out:
        _emit_json({"invalidated": cnt})
        return
    console.print(f"Invalidated {cnt} cache entries.")


@app.command("cache-purge")
def cmd_cache_purge(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Purge expired retention cache entries while keeping durable native history."""
    cnt = external_intel_service.purge_cache()
    if json_out:
        _emit_json({"purged": cnt})
        return
    console.print(f"Purged {cnt} expired cache entries.")


@app.command("diff")
def cmd_diff(
    baseline_session_id: str = typer.Argument(...),
    current_session_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Compare historical Stage 40 external intelligence across two sessions."""
    try:
        rep = external_intel_service.diff_sessions(baseline_session_id, current_session_id)
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json(rep.model_dump(mode="json"))
        return
    console.print(f"Changes: total={rep.total_changes} new={rep.newly_observed_count} removed={rep.no_longer_observed_count}")


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    fmt: str = typer.Option("json", "--fmt", "-f"),
    out: Optional[Path] = typer.Option(None, "--out", "-o"),
) -> None:
    """Export secret-free Stage 40 results cleanly in json, markdown, html, or csv."""
    rendered = external_intel_service.export_session(session_id, fmt=fmt, output_path=out)
    if out is not None:
        console.print(f"[green]Wrote secret-free {fmt} export to {out}.[/green]")
    else:
        typer.echo(rendered)


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Mark an external intelligence session cancelled cleanly."""
    ok = external_intel_service.cancel_session(session_id)
    if json_out:
        _emit_json({"session_id": session_id, "cancelled": ok})
        return
    console.print(f"Session {session_id} cancellation recorded.")
