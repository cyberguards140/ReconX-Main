"""
ReconX Stage 48 — Visual Intelligence, Screenshot Analysis, Brand & Content CLI (`reconx visual`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.table import Table
import typer

from reconx.core.repo_intel.security import SecretSafeRedactor
from reconx.core.visual_intel import (
    MANDATORY_VISUAL_GUARDS,
    SUPPORTED_CHROMIUM_FLAGS,
    VISUAL_INTEL_PROFILES,
    VisualArtifact,
    VisualIntelService,
    check_local_ai_availability,
    detect_chromium_binary,
    detect_ocr_binary,
    get_stage48_parameter_schema,
)

app = typer.Typer(help="Visual Intelligence, Screenshot Analysis, Brand & Content Classification (Stage 48)")
console = Console()


def _service() -> VisualIntelService:
    from reconx.core.database.session import sync_engine

    return VisualIntelService(sync_engine)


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
    """List Stage 48 profiles, mandatory safety guards, engine availability & 66-parameter schema."""
    sch = get_stage48_parameter_schema()
    c_bin, c_ver = detect_chromium_binary()
    o_bin, o_ver = detect_ocr_binary()
    ai_st = check_local_ai_availability()
    payload = {
        "profiles": {k: {"description": v["description"]} for k, v in VISUAL_INTEL_PROFILES.items()},
        "mandatory_guards": sorted(MANDATORY_VISUAL_GUARDS),
        "capabilities": {
            "chromium": {"available": bool(c_bin), "path": c_bin, "version": c_ver, "supported_flags": list(SUPPORTED_CHROMIUM_FLAGS)},
            "ocr": {"available": bool(o_bin), "path": o_bin, "version": o_ver},
            "local_ai": ai_st,
        },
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
    t = Table(title="Stage 48 Visual Intelligence Profiles")
    t.add_column("Profile")
    t.add_column("Description")
    for k, v in VISUAL_INTEL_PROFILES.items():
        t.add_row(k, v["description"])
    console.print(t)


@app.command("capture")
def cmd_capture(
    url: List[str] = typer.Option([], "--url", "-u", help="Authorized public target URL(s) to screenshot & analyze"),
    workspace: str = typer.Option("default", "--workspace"),
    target: str = typer.Option("default", "--target"),
    profile: str = typer.Option("safe_headless_baseline", "--profile"),
    snapshot: Optional[str] = typer.Option(None, "--snapshot"),
    set_opt: List[str] = typer.Option([], "--set", help="Explicit KEY=VALUE parameter override"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Capture screenshots cleanly and classify page content, interfaces & brand indicators."""
    overrides = _parse_set_overrides(set_opt)
    if dry_run:
        overrides["dry_run"] = True
    svc = _service()
    res = svc.run_visual_analysis(
        workspace_id=workspace,
        target_scope=target,
        profile=profile,
        overrides=overrides,
        urls=url,
        snapshot_id=snapshot,
        actor="cli",
    )
    if json_out:
        _emit_json(res)
        return
    console.print(f"Stage 48 capture execution {res['execution_id']} (dry_run={res['dry_run']}): {res['counts']}")


@app.command("captures")
def cmd_captures(
    workspace: str = typer.Option("default", "--workspace"),
    status: Optional[str] = typer.Option(None, "--status"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """List captured pages & visual observation statuses in workspace."""
    db = _service()._ensure_store()
    rows = db.list_table("vis_captures", workspace_id=workspace, limit=500)
    if status:
        rows = [r for r in rows if str(r.get("capture_status")).lower() == status.lower()]
    if json_out:
        _emit_json({"captures": rows, "total": len(rows)})
        return
    t = Table(title=f"Visual Captures ({workspace})")
    for col in ("Capture ID", "URL", "Status", "Viewport", "Engine", "Title"):
        t.add_column(col)
    for r in rows:
        t.add_row(str(r.get("capture_id")), str(r.get("url")), str(r.get("capture_status")), f"{r.get('viewport_width')}x{r.get('viewport_height')}", str(r.get("rendering_engine")), str(r.get("page_title") or "-"))
    console.print(t)


@app.command("inspect")
def cmd_inspect(
    capture_id: str = typer.Argument(..., help="Capture ID to inspect"),
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Inspect detailed fingerprint, classification, OCR fallback, brands & correlations for one capture."""
    db = _service()._ensure_store()
    caps = [c for c in db.list_table("vis_captures", workspace_id=workspace, limit=500) if c["capture_id"] == capture_id]
    if not caps:
        console.print(f"[red]Capture '{capture_id}' not found in workspace '{workspace}'.[/red]")
        raise typer.Exit(code=1)
    payload = {
        "capture": caps[0],
        "fingerprints": db.list_table("vis_fingerprints", workspace_id=workspace, capture_id=capture_id),
        "classifications": db.list_table("vis_classifications", workspace_id=workspace, capture_id=capture_id),
        "ocr_results": db.list_table("vis_ocr_results", workspace_id=workspace, capture_id=capture_id),
        "brands": db.list_table("vis_brand_indicators", workspace_id=workspace, capture_id=capture_id),
        "correlations_ai": db.list_table("vis_correlations_ai", workspace_id=workspace, capture_id=capture_id),
    }
    if json_out:
        _emit_json(payload)
        return
    console.print(payload)


@app.command("compare")
def cmd_compare(
    baseline_id: str = typer.Argument(..., help="Baseline capture_id"),
    current_id: str = typer.Argument(..., help="Current capture_id"),
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Compare two captures using perceptual hashes, histogram & pixel diff overlay."""
    res = _service().compare_two_captures(baseline_capture_id=baseline_id, current_capture_id=current_id, workspace_id=workspace)
    payload = res.model_dump(mode="json")
    if json_out:
        _emit_json(payload)
        return
    console.print(f"Comparison {res.cmp_id}: {res.change_classification.value} (sim={res.similarity_score}, diff={res.pixel_diff_ratio})")


@app.command("verify-integrity")
def cmd_verify_integrity(
    workspace: str = typer.Option("default", "--workspace"),
    json_out: bool = typer.Option(False, "--json-out"),
) -> None:
    """Verify SHA-256 and image validity of all stored screenshot artifacts."""
    svc = _service()
    db = svc._ensure_store()
    rows = db.list_table("vis_artifacts", workspace_id=workspace, limit=1000)
    results = []
    for r in rows:
        art = VisualArtifact(
            artifact_id=r["artifact_id"], workspace_id=r["workspace_id"], content_sha256=r["content_sha256"],
            storage_rel_path=r["storage_rel_path"], image_format=r["image_format"],
        )
        results.append({"artifact_id": art.artifact_id, "sha256": art.content_sha256, "status": svc.artifact_store.verify_integrity(art)})
    if json_out:
        _emit_json({"verified": results, "total": len(results)})
        return
    console.print(f"Integrity checked for {len(results)} artifacts in '{workspace}'.")


@app.command("export")
def cmd_export(
    workspace: str = typer.Option("default", "--workspace"),
    fmt: str = typer.Option("json", "--format"),
    out: Optional[Path] = typer.Option(None, "--out"),
) -> None:
    """Export secret-redacted Stage 48 visual report (json/csv/markdown/html)."""
    blob = _service().export_report(workspace_id=workspace, fmt=fmt, actor="cli")
    if out:
        out.write_text(blob, encoding="utf-8")
        console.print(f"Exported safe Stage 48 report to {out}")
    else:
        print(blob)
