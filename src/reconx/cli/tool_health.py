"""
ReconX Stage 42 — External Tool Health, Compatibility, Version & Update Intelligence CLI.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.tool_health import (
    STAGE42_PROFILES,
    MultiPathExecutableDiscovery,
    ToolVersionDetector,
    UpdateAndAdvisoryIntelligence,
    get_stage42_parameter_schema,
    tool_health_service,
)
from reconx.core.tool_health.security import redact_secrets_from_text, validate_safe_export_path

app = typer.Typer(help="External Tool Health, Compatibility, Version & Update Intelligence (Stage 42)")
console = Console()


def _emit_json(payload: Any) -> None:
    print(redact_secrets_from_text(json.dumps(payload, indent=2, default=str)))


def _require_session(session_id: str):
    sess = tool_health_service.get_session(session_id)
    if not sess:
        console.print(f"[red]Error:[/red] Tool health session '{session_id}' not found.")
        raise typer.Exit(code=1)
    return sess


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out", help="Emit JSON output only.")) -> None:
    """List Stage 42 diagnostic profiles and 52-parameter summary."""
    schema = get_stage42_parameter_schema()
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in STAGE42_PROFILES.items()},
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
    table = Table(title="Stage 42 Tool Health Profiles")
    table.add_column("Profile", style="cyan")
    table.add_column("Description")
    for k, v in STAGE42_PROFILES.items():
        table.add_row(k, v["description"])
    console.print(table)


@app.command("inventory")
def cmd_inventory(
    category: Optional[str] = typer.Option(None, "--category"),
    tool_type: Optional[str] = typer.Option(None, "--type"),
    search: Optional[str] = typer.Option(None, "--search"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List all tools, utilities & providers known across ReconX."""
    items = tool_health_service.list_catalog(category=category, tool_type=tool_type, search=search)
    if json_out:
        _emit_json([i.model_dump(mode="json") for i in items])
        return
    table = Table(title=f"Unified Stage 42 Tool Inventory ({len(items)})")
    table.add_column("Tool ID", style="cyan")
    table.add_column("Name")
    table.add_column("Category", style="magenta")
    table.add_column("Type")
    table.add_column("Adapter")
    table.add_column("Min Ver")
    for i in items:
        table.add_row(i.tool_id, i.display_name, i.category.value, i.tool_type.value, i.adapter_id or "-", i.min_supported_version or "-")
    console.print(table)


@app.command("discover")
def cmd_discover(
    tool_id: Optional[str] = typer.Argument(None),
    search_paths: Optional[str] = typer.Option(None, "--search-paths"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Discover all installed binary candidates across PATH, venv, Go bin & custom paths."""
    dirs = [x.strip() for x in search_paths.split(",") if x.strip()] if search_paths else None
    targets = [tool_health_service.get_catalog_entry(tool_id)] if tool_id else tool_health_service.list_catalog()
    out: List[Dict[str, Any]] = []
    for e in targets:
        if not e or not e.executable_name:
            continue
        cfg = tool_health_service.get_tool_setting(e.tool_id)
        cands, warns = MultiPathExecutableDiscovery.discover_candidates(
            e, configured_path=cfg.get("selected_executable_path"), custom_search_paths=dirs, find_all=True
        )
        sel = MultiPathExecutableDiscovery.select_candidate(cands)
        out.append({"tool_id": e.tool_id, "selected": sel.model_dump(mode="json") if sel else None, "candidates": [c.model_dump(mode="json") for c in cands], "warnings": warns})
    if json_out:
        _emit_json(out)
        return
    for item in out:
        if item["candidates"]:
            console.print(f"[cyan]{item['tool_id']}[/cyan]: {len(item['candidates'])} candidate(s), selected={item['selected']['resolved_path'] if item['selected'] else '-'}")


@app.command("inspect")
def cmd_inspect(
    tool_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect detailed metadata, candidates, version & compatibility for one tool."""
    entry = tool_health_service.get_catalog_entry(tool_id)
    if not entry:
        console.print(f"[red]Error:[/red] Tool '{tool_id}' not found.")
        raise typer.Exit(code=1)
    sess = tool_health_service.run_health_audit(explicit_overrides={"selected_tool_ids": tool_id})
    summary = sess.tools[0] if sess.tools else None
    payload = {
        "catalog": entry.model_dump(mode="json"),
        "setting": tool_health_service.get_tool_setting(tool_id),
        "summary": summary.model_dump(mode="json") if summary else None,
        "dimensions": [d.model_dump(mode="json") for d in sess.dimensions],
        "candidates": [c.model_dump(mode="json") for c in sess.candidates],
        "compatibility": [r.model_dump(mode="json") for r in sess.compatibility_reports],
        "capabilities": [c.model_dump(mode="json") for c in sess.capabilities],
        "checks": [k.model_dump(mode="json") for k in sess.checks],
        "update_advisory": [u.model_dump(mode="json") for u in sess.updates],
    }
    if json_out:
        _emit_json(payload)
        return
    if summary:
        console.print(f"[bold cyan]{summary.display_name}[/bold cyan] -> health=[bold]{summary.overall_health.value}[/bold], compat={summary.compatibility_state.value}, ver={summary.detected_version or '-'}")
        console.print(f"Explanation: {summary.explanation}")


@app.command("check")
def cmd_check(
    tool_id: Optional[str] = typer.Argument(None),
    profile: str = typer.Option("quick_local_health", "--profile"),
    binary_tools: bool = typer.Option(True, "--inc-binaries/--no-inc-binaries"),
    network_utils: bool = typer.Option(True, "--inc-network/--no-inc-network"),
    supporting_utils: bool = typer.Option(True, "--inc-support/--no-inc-support"),
    external_providers: bool = typer.Option(True, "--inc-providers/--no-inc-providers"),
    retired_tools: bool = typer.Option(True, "--inc-retired/--no-inc-retired"),
    check_updates: bool = typer.Option(False, "--check-updates/--no-check-updates"),
    confirm_release_lookup: bool = typer.Option(False, "--confirm-release-lookup/--no-confirm-release-lookup"),
    probe_live_providers: bool = typer.Option(False, "--probe-live-providers/--no-probe-live-providers"),
    strict_compat: bool = typer.Option(False, "--strict-compat/--no-strict-compat"),
    timeout: float = typer.Option(3.0, "--timeout"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Run comprehensive 12-dimension health audit across one tool or the entire ecosystem."""
    ov: Dict[str, Any] = {
        "include_binary_tools": binary_tools,
        "include_network_utilities": network_utils,
        "include_supporting_utilities": supporting_utils,
        "include_external_providers": external_providers,
        "include_retired_tools": retired_tools,
        "enable_update_intelligence": check_updates,
        "confirm_external_release_lookup": confirm_release_lookup,
        "probe_external_provider_live": probe_live_providers,
        "strict_compatibility_gate": strict_compat,
        "check_timeout_seconds": timeout,
    }
    if tool_id:
        ov["selected_tool_ids"] = tool_id
    sess = tool_health_service.run_health_audit(profile=profile, explicit_overrides=ov, dry_run=dry_run)
    if json_out:
        _emit_json(sess.model_dump(mode="json"))
        return
    m = sess.metrics
    console.print(f"[bold green]Session {sess.session_id}[/bold green] total={m.get('total_tools')} installed={m.get('installed_tools')} healthy={m.get('healthy_tools')} missing={m.get('missing_tools')} incompat={m.get('incompatible_tools')}")


@app.command("check-all")
def cmd_check_all(
    profile: str = typer.Option("deep_diagnostic_audit", "--profile"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Run deep health check across all registered binaries, utilities & providers."""
    sess = tool_health_service.run_health_audit(profile=profile)
    if json_out:
        _emit_json(sess.model_dump(mode="json"))
        return
    console.print(f"Completed audit [cyan]{sess.session_id}[/cyan]: {json.dumps(sess.metrics)}")


@app.command("versions")
def cmd_versions(
    session_id: Optional[str] = typer.Option(None, "--session"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Show detected & normalized versions across tools."""
    if session_id:
        sess = _require_session(session_id)
    else:
        sess = tool_health_service.run_health_audit(profile="quick_local_health")
    if json_out:
        _emit_json([v.model_dump(mode="json") for v in sess.versions])
        return
    table = Table(title=f"Tool Versions ({sess.session_id})")
    table.add_column("Tool ID", style="cyan")
    table.add_column("Normalized")
    table.add_column("Scheme")
    table.add_column("Identity OK")
    table.add_column("Executable")
    for v in sess.versions:
        table.add_row(v.tool_id, v.normalized_version or "-", v.version_scheme, str(v.identity_verified), v.executable_path or "-")
    console.print(table)


@app.command("compatibility")
def cmd_compatibility(
    session_id: Optional[str] = typer.Option(None, "--session"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect tool & adapter compatibility states cleanly."""
    sess = _require_session(session_id) if session_id else tool_health_service.run_health_audit(profile="quick_local_health")
    if json_out:
        _emit_json([r.model_dump(mode="json") for r in sess.compatibility_reports])
        return
    for r in sess.compatibility_reports:
        console.print(f"[cyan]{r.tool_id}[/cyan]: {r.compatibility_state.value} ({r.installed_version or '-'}) -> {r.explanation}")


@app.command("capabilities")
def cmd_capabilities(
    tool_id: Optional[str] = typer.Option(None, "--tool"),
    session_id: Optional[str] = typer.Option(None, "--session"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Show tool-supports vs adapter-implements vs currently-executable capabilities."""
    sess = _require_session(session_id) if session_id else tool_health_service.run_health_audit(profile="quick_local_health")
    caps = [c for c in sess.capabilities if not tool_id or c.tool_id == tool_id]
    if json_out:
        _emit_json([c.model_dump(mode="json") for c in caps])
        return
    for c in caps:
        console.print(f"{c.tool_id}.{c.capability_id}: tool={c.tool_supports} adapter={c.adapter_implements} exec_ready={c.currently_executable}")


@app.command("dependencies")
def cmd_dependencies(
    session_id: Optional[str] = typer.Option(None, "--session"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect runtime, Python package, CA & wordlist dependency health."""
    sess = _require_session(session_id) if session_id else tool_health_service.run_health_audit(profile="quick_local_health")
    if json_out:
        _emit_json([d.model_dump(mode="json") for d in sess.dependencies])
        return
    for d in sess.dependencies:
        console.print(f"{d.dep_id}: {d.compatibility_state} (detected={d.detected_version or '-'}, expected={d.expected_version})")


@app.command("updates")
def cmd_updates(
    confirm_remote: bool = typer.Option(False, "--confirm-remote/--no-confirm-remote"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Check manual update availability & lifecycle status (never auto-updates)."""
    sess = tool_health_service.run_health_audit(
        explicit_overrides={"enable_update_intelligence": confirm_remote, "confirm_external_release_lookup": confirm_remote}
    )
    if json_out:
        _emit_json([u.model_dump(mode="json") for u in sess.updates])
        return
    for u in sess.updates:
        if u.installed_version or u.latest_known_version:
            console.print(f"{u.tool_id}: installed={u.installed_version or '-'} latest={u.latest_known_version or '-'} update={u.update_state.value} lifecycle={u.lifecycle_status}")


@app.command("releases")
def cmd_releases(
    tool_id: str = typer.Argument(...),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect release metadata source mapping and manual guidance for a tool."""
    entry = tool_health_service.get_catalog_entry(tool_id)
    if not entry:
        console.print(f"[red]Error:[/red] Tool '{tool_id}' not found.")
        raise typer.Exit(code=1)
    payload = {
        "tool_id": entry.tool_id,
        "release_source_type": entry.release_source_type,
        "release_identifier": entry.release_identifier,
        "source_repo": entry.source_repo,
        "documentation_url": entry.documentation_url,
        "install_guidance": entry.install_guidance,
    }
    if json_out:
        _emit_json(payload)
        return
    console.print(json.dumps(payload, indent=2))


@app.command("providers")
def cmd_providers(
    probe_live: bool = typer.Option(False, "--probe-live/--no-probe-live"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect Stage 40 external provider health, auth state & quotas."""
    sess = tool_health_service.run_health_audit(
        explicit_overrides={"include_binary_tools": False, "include_supporting_utilities": False, "include_network_utilities": False, "probe_external_provider_live": probe_live}
    )
    if json_out:
        _emit_json([p.model_dump(mode="json") for p in sess.providers])
        return
    for p in sess.providers:
        console.print(f"{p.provider_id}: conn={p.connectivity_state} auth={p.auth_state} rate={p.rate_limit_state}")


@app.command("history")
def cmd_history(
    baseline_session_id: Optional[str] = typer.Option(None, "--baseline"),
    current_session_id: Optional[str] = typer.Option(None, "--current"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """View recent sessions or compare two health sessions cleanly."""
    if baseline_session_id and current_session_id:
        diff = tool_health_service.diff_sessions(baseline_session_id, current_session_id)
        payload = diff.model_dump(mode="json")
    else:
        payload = {"sessions": tool_health_service.list_sessions(limit=20)}
    if json_out:
        _emit_json(payload)
        return
    console.print(json.dumps(payload, indent=2, default=str))


@app.command("unsupported")
def cmd_unsupported(
    session_id: Optional[str] = typer.Option(None, "--session"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List incompatible, unsupported, or policy-retired tools."""
    sess = _require_session(session_id) if session_id else tool_health_service.run_health_audit(profile="quick_local_health")
    items = [t for t in sess.tools if t.overall_health.value in ("incompatible_version", "unsupported_version", "disabled_by_policy")]
    if json_out:
        _emit_json([t.model_dump(mode="json") for t in items])
        return
    for t in items:
        console.print(f"{t.tool_id}: {t.overall_health.value} ({t.compatibility_state.value}) -> {t.explanation}")


@app.command("configure")
def cmd_configure(
    tool_id: str = typer.Argument(...),
    executable_path: Optional[str] = typer.Option(None, "--path"),
    enabled: bool = typer.Option(True, "--enable/--disable"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Persist user executable path selection or enable/disable setting for a tool."""
    res = tool_health_service.configure_tool_setting(
        tool_id, selected_executable_path=executable_path, user_enabled=enabled
    )
    if json_out:
        _emit_json(res)
        return
    console.print(f"Saved Stage 42 setting for [cyan]{tool_id}[/cyan]: {res}")


@app.command("check-params")
def cmd_check_params(
    tool_id: str = typer.Argument(...),
    options_json: str = typer.Option("{}", "--options-json"),
    installed_version: Optional[str] = typer.Option(None, "--version"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Validate parameter options against version-specific tool constraints."""
    opts = json.loads(options_json)
    res = tool_health_service.check_parameter_compatibility(tool_id, options=opts, installed_version=installed_version)
    if json_out:
        _emit_json(res)
        return
    console.print(json.dumps(res, indent=2))


@app.command("export")
def cmd_export(
    session_id: str = typer.Argument(...),
    report_kind: str = typer.Option("inventory", "--report-kind"),
    fmt: str = typer.Option("json", "--fmt"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export redacted Stage 42 health report to JSON, Markdown, HTML or CSV."""
    _require_session(session_id)
    rendered = tool_health_service.export_session(session_id, fmt=fmt, report_kind=report_kind)
    if out:
        safe = validate_safe_export_path(out)
        safe.parent.mkdir(parents=True, exist_ok=True)
        safe.write_text(rendered, encoding="utf-8")
        console.print(f"Exported to [green]{safe}[/green]")
    else:
        print(rendered)


@app.command("cancel")
def cmd_cancel(session_id: str = typer.Argument(...), json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Cancel an active Stage 42 diagnostic session cleanly."""
    ok = tool_health_service.cancel_session(session_id)
    if json_out:
        _emit_json({"session_id": session_id, "cancelled": ok})
        return
    console.print(f"Cancelled {session_id}: {ok}")
