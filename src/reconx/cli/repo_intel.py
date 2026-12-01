"""
ReconX Stage 47 — Repository Intelligence & Exposed Metadata CLI (`reconx repo`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.repo_intel import (
    MANDATORY_REPO_GUARDS,
    REPO_INTEL_PROFILES,
    RepoIntelService,
    SecretSafeRedactor,
    ensure_stage47_providers_registered,
    get_stage47_parameter_schema,
    normalize_repository_reference,
    parse_manifest_content,
)

app = typer.Typer(help="Repository Intelligence, Exposed Metadata & Package Dependency Analysis (Stage 47)")
console = Console()


def _service() -> RepoIntelService:
    from reconx.core.database.session import sync_engine

    return RepoIntelService(sync_engine)


def _emit_json(payload: Any) -> None:
    print(SecretSafeRedactor.redact_text(json.dumps(payload, indent=2, default=str)))


def _parse_set_overrides(pairs: List[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for item in pairs:
        if "=" not in item:
            raise typer.BadParameter(f"Invalid --set override '{item}'; expected KEY=VALUE.")
        k, v = item.split("=", 1)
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
        out[k.strip()] = parsed
    return out


@app.command("profiles")
def cmd_profiles(json_out: bool = typer.Option(False, "--json-out")) -> None:
    """Show Stage 47 repository intelligence profiles, mandatory safety guards & schema counts."""
    sch = get_stage47_parameter_schema()
    provs = ensure_stage47_providers_registered(register_globally=False)
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in REPO_INTEL_PROFILES.items()},
        "mandatory_guards": sorted(MANDATORY_REPO_GUARDS),
        "providers": sorted(provs.keys()),
        "schema_summary": {
            "tool_id": sch.tool_id,
            "version": sch.version,
            "total_parameters": sch.total_parameters,
            "boolean_count": sch.boolean_count,
            "non_boolean_count": sch.non_boolean_count,
            "groups": sch.groups,
        },
    }
    if json_out:
        _emit_json(payload)
        return
    t = Table(title="Stage 47 Repository Intelligence Profiles")
    t.add_column("Profile")
    t.add_column("Description")
    for k, v in REPO_INTEL_PROFILES.items():
        t.add_row(k, v["description"])
    console.print(t)


@app.command("normalize")
def cmd_normalize(
    reference: str = typer.Argument(..., help="Repository URL or Git reference string to normalize"),
    custom_hosts: str = typer.Option("", "--custom-hosts", help="Comma-separated self-hosted git domains"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Normalize a repository URL cleanly while preserving branch/tag/commit/subpath distinctions."""
    hosts = [h.strip() for h in custom_hosts.split(",") if h.strip()]
    res = normalize_repository_reference(reference, custom_git_hosts=hosts)
    if res is None:
        if json_out:
            _emit_json({"recognized": False, "original_reference": reference})
        else:
            console.print(f"[yellow]Not recognized as a repository reference:[/yellow] {reference}")
        raise typer.Exit(code=1)
    if json_out:
        _emit_json({"recognized": True, **res.model_dump(mode="json")})
        return
    console.print(f"Platform: [bold]{res.platform.value}[/bold] | Canonical: {res.canonical_url} | Type: {res.reference_type.value}")


@app.command("parse-manifest")
def cmd_parse_manifest(
    file_path: Path = typer.Argument(..., exists=True, readable=True, help="Local manifest or lockfile to parse"),
    manifest_format: Optional[str] = typer.Option(None, "--format", help="Explicit format override"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Parse any of the 18 supported manifest/lockfile formats safely without executing code."""
    content = file_path.read_text(encoding="utf-8", errors="replace")
    parsed = parse_manifest_content(source_url=f"file://{file_path.name}", content=content, manifest_format=manifest_format)
    if parsed is None:
        console.print(f"[red]Unsupported manifest format for file '{file_path.name}'.[/red]")
        raise typer.Exit(code=2)
    payload = SecretSafeRedactor.scrub_dict(parsed.model_dump(mode="json"))
    if json_out:
        _emit_json(payload)
        return
    console.print(f"{parsed.manifest_format} ({parsed.ecosystem.value}): {len(parsed.dependencies)} deps (declared={parsed.declared_count}, locked={parsed.locked_count})")


@app.command("analyze")
def cmd_analyze(
    workspace: str = typer.Option("default", "--workspace"),
    target: str = typer.Option("default", "--target"),
    profile: str = typer.Option("passive_safe_baseline", "--profile"),
    text_file: List[Path] = typer.Option([], "--text-file", help="Passive text/HTML/JS/config file to inspect"),
    manifest_file: List[Path] = typer.Option([], "--manifest-file", help="Manifest/lockfile to inspect"),
    set_opt: List[str] = typer.Option([], "--set", help="Explicit parameter override KEY=VALUE"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Run passive Stage 47 repository, manifest, build-artifact, and metadata analysis."""
    overrides = _parse_set_overrides(set_opt)
    if dry_run:
        overrides["dry_run"] = True
    texts = [
        {"source_url": f"file://{p.name}", "content": p.read_text(encoding="utf-8", errors="replace"), "discovery_method": "passive_file"}
        for p in text_file
        if p.exists()
    ]
    manifests = [
        {"source_url": f"file://{p.name}", "content": p.read_text(encoding="utf-8", errors="replace")}
        for p in manifest_file
        if p.exists()
    ]
    svc = _service()
    res = svc.run_analysis(
        workspace_id=workspace,
        target_scope=target,
        profile=profile,
        overrides=overrides,
        texts=texts,
        manifests=manifests,
        actor="cli",
    )
    if json_out:
        _emit_json(res)
        return
    console.print(f"Stage 47 completed (job={res['job_id']}, dry_run={res['dry_run']}): {res['counts']}")


@app.command("repos")
def cmd_repos(
    workspace: str = typer.Option("default", "--workspace"),
    platform: Optional[str] = typer.Option(None, "--platform"),
    visibility: Optional[str] = typer.Option(None, "--visibility"),
    target: Optional[str] = typer.Option(None, "--target"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List normalized repositories persisted in workspace."""
    svc = _service()
    rows = svc._ensure_store().list_repositories(workspace_id=workspace, platform=platform, visibility=visibility, target_scope=target)
    if json_out:
        _emit_json({"repositories": rows, "total": len(rows)})
        return
    t = Table(title=f"Repositories ({workspace})")
    for col in ("Platform", "Canonical URL", "Visibility", "Branch", "License"):
        t.add_column(col)
    for r in rows:
        t.add_row(str(r.get("platform")), str(r.get("canonical_url")), str(r.get("visibility")), str(r.get("default_branch") or "-"), str(r.get("license_spdx") or "-"))
    console.print(t)


@app.command("dependencies")
def cmd_dependencies(
    workspace: str = typer.Option("default", "--workspace"),
    ecosystem: Optional[str] = typer.Option(None, "--ecosystem"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List extracted dependencies distinguishing declared vs locked vs bundled."""
    svc = _service()
    rows = svc._ensure_store().list_table("repo_dependencies", workspace_id=workspace)
    if ecosystem:
        rows = [r for r in rows if str(r.get("ecosystem")).lower() == ecosystem.lower()]
    if json_out:
        _emit_json({"dependencies": rows, "total": len(rows)})
        return
    console.print(f"Dependencies in workspace '{workspace}': {len(rows)}")


@app.command("exposures")
def cmd_exposures(
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List secret-redacted metadata exposure assessments."""
    svc = _service()
    rows = svc._ensure_store().list_table("repo_exposure_assessments", workspace_id=workspace)
    if json_out:
        _emit_json({"exposures": rows, "total": len(rows)})
        return
    console.print(f"Redacted exposure assessments in '{workspace}': {len(rows)}")


@app.command("export")
def cmd_export(
    workspace: str = typer.Option("default", "--workspace"),
    fmt: str = typer.Option("json", "--format"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export secret-redacted repository intelligence report (json/csv/markdown/html)."""
    svc = _service()
    blob = svc.export_workspace_report(workspace_id=workspace, fmt=fmt, actor="cli")
    if out:
        out.write_text(blob, encoding="utf-8")
        console.print(f"Exported safe redacted Stage 47 report to {out}")
    else:
        print(blob)
