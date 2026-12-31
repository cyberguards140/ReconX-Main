"""
ReconX Stage 49 — Unified Cross-Stage Reporting Engine (Report Types A–I, Customization & Safe Formats).

Produces consistent, redacted, evidence-referenced reports in JSON, Markdown, HTML (escaped),
CSV (formula-safe), and Burp Suite XML formats with SHA-256 artifact integrity verification.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
import xml.etree.ElementTree as ET

from reconx.core.unified_workflow.models import (
    IntegrityState,
    ReportCustomizationContract,
    ReportFormat,
    ReportType,
    STAGE49_VERSION,
    SynthesisBundleContract,
    UnifiedReportRecord,
    utc_now,
)
from reconx.core.unified_workflow.persistence import UnifiedWorkflowRepository
from reconx.core.unified_workflow.security import (
    Stage49SecurityError,
    resolve_safe_storage_file,
    safe_html,
    safe_xml,
    sanitize_csv_cell,
    sanitize_workspace_id,
    scrub_sensitive_text,
)


_ALL_SECTIONS_BY_TYPE: Dict[ReportType, List[str]] = {
    ReportType.EXECUTIVE_INTELLIGENCE: ["scope_summary", "collection_summary", "major_assets", "infrastructure", "applications", "technologies", "historical_changes", "relationships", "evidence_coverage", "limitations"],
    ReportType.TECHNICAL_RECONNAISSANCE: ["domains_dns", "ip_asn", "services", "tls", "web_applications", "javascript_assets", "api_inventory", "technologies", "waf_cdn_hosting", "repository_metadata", "visual_intelligence", "historical_comparison"],
    ReportType.INFRASTRUCTURE_INTELLIGENCE: ["domains_dns", "ip_asn", "services", "hosting_cloud", "cdn_proxy", "tls", "graph_relationships", "uncertainty"],
    ReportType.WEB_APPLICATION_INTELLIGENCE: ["applications", "pages", "javascript_assets", "api_endpoints", "parameters", "interface_classification", "screenshots", "visual_changes"],
    ReportType.API_INTELLIGENCE: ["api_groups", "endpoints", "parameters", "schemas", "frontend_backend_links", "historical_changes"],
    ReportType.REPOSITORY_METADATA: ["repo_references", "metadata", "manifests", "lockfiles", "sourcemaps", "exposure_assessments", "limitations"],
    ReportType.HISTORICAL_CHANGE: ["snapshots", "new_assets", "changed_attributes", "lifecycle_changes", "visual_changes", "repository_changes", "limitations"],
    ReportType.EVIDENCE_AUDIT: ["evidence_inventory", "provenance", "integrity_verification", "redaction_status", "transformation_history", "missing_or_corrupted"],
    ReportType.WORKFLOW_EXECUTION: ["workflow_config", "execution_plan", "step_statuses", "resource_usage", "errors", "outputs", "evidence_references"],
}


class UnifiedReportingEngine:
    """Single reusable Stage 49 reporting service backed by actual Stage 7–49 DB records."""

    def __init__(self, repo: UnifiedWorkflowRepository, synthesizer: Any, *, output_dir: Optional[Path] = None) -> None:
        self.repo = repo
        self.synthesizer = synthesizer
        self.output_dir = Path(output_dir or "reports/unified").resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.output_dir, 0o750)
        except OSError:
            pass

    def build_report_payload(self, spec: ReportCustomizationContract, *, synthesis: Optional[SynthesisBundleContract] = None) -> Dict[str, Any]:
        ws = sanitize_workspace_id(spec.workspace_id)
        syn = synthesis or self.synthesizer.synthesize(workspace_id=ws, target_scope=spec.target_scope)
        ev_clauses: List[str] = []
        ev_params: Dict[str, Any] = {}
        if spec.target_scope and spec.target_scope.strip():
            ev_clauses.append("AND LOWER(target_scope)=:ts")
            ev_params["ts"] = spec.target_scope.strip().lower()
        if spec.workflow_execution_id:
            ev_clauses.append("AND execution_id=:eid")
            ev_params["eid"] = spec.workflow_execution_id
        ev_rows = self.repo.list_table(
            "wf49_evidence_index",
            workspace_id=ws,
            limit=spec.budget_items,
            extra_where=" ".join(ev_clauses),
            params=ev_params or None,
        )
        ai_rows = self.repo.list_table("wf49_ai_assessments", workspace_id=ws, limit=50) if spec.include_ai_summaries else []
        wf_runs = self.repo.list_table(
            "wf49_executions",
            workspace_id=ws,
            limit=20,
            extra_where="AND execution_id=:eid" if spec.workflow_execution_id else "",
            params={"eid": spec.workflow_execution_id} if spec.workflow_execution_id else None,
        )
        wf_steps = (
            self.repo.list_table("wf49_steps", workspace_id=ws, limit=200, extra_where="AND execution_id=:eid", params={"eid": spec.workflow_execution_id})
            if spec.workflow_execution_id
            else []
        )

        # Compute explicitly included vs excluded sections transparently
        all_secs = _ALL_SECTIONS_BY_TYPE.get(spec.report_type, ["overview", "evidence_coverage", "limitations"])
        excluded_set = set(spec.exclude_sections)
        if spec.include_sections:
            included = [s for s in all_secs if s in spec.include_sections and s not in excluded_set]
            excluded = [s for s in all_secs if s not in included]
        else:
            included = [s for s in all_secs if s not in excluded_set]
            excluded = [s for s in all_secs if s in excluded_set]

        if not spec.include_screenshots and "screenshots" in included:
            included.remove("screenshots")
            excluded.append("screenshots")
        if not spec.include_ai_summaries and "ai_summaries" not in excluded:
            excluded.append("ai_summaries")

        ev_ids = [r["evidence_id"] for r in ev_rows]
        lim_list = list(syn.limitations)
        if excluded:
            lim_list.append(f"Report explicitly excludes section(s): {', '.join(excluded)} (omission does not imply absence of assets).")

        sections_data: Dict[str, Any] = {
            "scope_summary": {"workspace_id": ws, "target_scope": spec.target_scope, "report_type": spec.report_type.value},
            "collection_summary": syn.evidence_coverage,
            "major_assets": syn.domains_summary,
            "domains_dns": syn.domains_summary,
            "infrastructure": syn.infrastructure_summary,
            "ip_asn": syn.infrastructure_summary,
            "services": {"services_count": syn.infrastructure_summary.get("services", 0)},
            "tls": {"tls_observations": syn.infrastructure_summary.get("tls_observations", 0)},
            "applications": syn.web_apps_summary,
            "web_applications": syn.web_apps_summary,
            "api_inventory": syn.api_summary,
            "api_endpoints": syn.api_summary,
            "technologies": syn.technology_summary,
            "waf_cdn_hosting": syn.hosting_cdn_summary,
            "hosting_cloud": syn.hosting_cdn_summary,
            "repository_metadata": syn.repository_summary,
            "repo_references": syn.repository_summary,
            "visual_intelligence": syn.visual_summary,
            "screenshots": syn.visual_summary if spec.include_screenshots else {"omitted_by_config": True},
            "historical_changes": syn.historical_changes_summary,
            "historical_comparison": syn.historical_changes_summary,
            "relationships": syn.relationship_summary,
            "graph_relationships": syn.relationship_summary,
            "evidence_coverage": syn.evidence_coverage,
            "evidence_inventory": [
                {
                    "evidence_id": e["evidence_id"],
                    "evidence_type": e["evidence_type"],
                    "source_tool": e["source_tool"],
                    "sha256": e["content_sha256"],
                    "integrity_state": e["integrity_state"],
                    "redaction_state": e["redaction_state"],
                    "summary": scrub_sensitive_text(str(e.get("summary_text") or ""), redact_pii=True)[0],
                }
                for e in ev_rows[:100]
            ],
            "workflow_config": wf_runs[0] if wf_runs else {},
            "step_statuses": wf_steps,
            "limitations": lim_list,
        }

        filtered_sections = {k: sections_data[k] for k in included if k in sections_data}
        payload: Dict[str, Any] = {
            "report_version": STAGE49_VERSION,
            "title": spec.title or f"ReconX {spec.report_type.value.replace('_', ' ').title()}",
            "workspace_id": ws,
            "target_scope": spec.target_scope,
            "report_type": spec.report_type.value,
            "generated_at": utc_now().isoformat(),
            "workflow_execution_id": spec.workflow_execution_id,
            "included_sections": included,
            "excluded_sections": excluded,
            "redaction_profile": spec.redaction_profile,
            "sections": filtered_sections,
            "evidence_ids": ev_ids,
            "ai_assessments": [
                {
                    "assessment_id": a["assessment_id"],
                    "task_type": a["task_type"],
                    "model_name": a["model_name"],
                    "ai_generated": bool(a["ai_generated"]),
                    "reviewed_state": a["reviewed_state"],
                    "summary": scrub_sensitive_text(str(a.get("summary") or ""), redact_pii=True)[0],
                }
                for a in ai_rows
            ] if spec.include_ai_summaries else [],
            "limitations": lim_list,
        }
        # Final mandatory secret scrub before rendering any output
        scrubbed_str, _ = scrub_sensitive_text(json.dumps(payload, default=str), redact_pii=True)
        return json.loads(scrubbed_str)

    def render_format(self, payload: Dict[str, Any], fmt: ReportFormat) -> str:
        if fmt == ReportFormat.JSON:
            return json.dumps(payload, indent=2, default=str)

        if fmt == ReportFormat.MARKDOWN:
            lines = [
                f"# {payload.get('title')}",
                "",
                f"- **Workspace:** `{payload.get('workspace_id')}`",
                f"- **Target Scope:** `{payload.get('target_scope')}`",
                f"- **Report Type:** `{payload.get('report_type')}`",
                f"- **Generated At:** `{payload.get('generated_at')}`",
                f"- **Included Sections:** {', '.join(payload.get('included_sections', []))}",
                f"- **Excluded Sections:** {', '.join(payload.get('excluded_sections', [])) or 'None'}",
                f"- **Indexed Evidence Count:** {len(payload.get('evidence_ids', []))}",
                "",
                "## Section Data",
            ]
            for sec, val in (payload.get("sections") or {}).items():
                lines.append(f"### {sec.replace('_', ' ').title()}")
                lines.append("```json")
                lines.append(json.dumps(val, indent=2, default=str)[:3000])
                lines.append("```")
                lines.append("")
            lines.append("## Limitations & Uncertainties")
            for lim in (payload.get("limitations") or []):
                lines.append(f"- {lim}")
            return "\n".join(lines)

        if fmt == ReportFormat.HTML:
            sec_blocks = "".join(
                f"<section><h2>{safe_html(sec)}</h2><pre>{safe_html(json.dumps(val, indent=2, default=str)[:3000])}</pre></section>"
                for sec, val in (payload.get("sections") or {}).items()
            )
            excl = ", ".join(safe_html(x) for x in (payload.get("excluded_sections") or [])) or "None"
            return (
                "<!DOCTYPE html><html><head><meta charset='utf-8'>"
                f"<title>{safe_html(payload.get('title'))}</title></head><body>"
                f"<h1>{safe_html(payload.get('title'))}</h1>"
                f"<p>Scope: <code>{safe_html(payload.get('target_scope'))}</code> | Excluded: {excl} | Evidence IDs: {len(payload.get('evidence_ids', []))}</p>"
                f"{sec_blocks}</body></html>"
            )

        if fmt == ReportFormat.CSV:
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["section_or_evidence_id", "kind", "source_tool_or_scope", "integrity_or_count", "summary_redacted"])
            for sec, val in (payload.get("sections") or {}).items():
                w.writerow([sanitize_csv_cell(sec), "section", sanitize_csv_cell(payload.get("target_scope")), "included", sanitize_csv_cell(json.dumps(val, default=str)[:400])])
            ev_list = (payload.get("sections") or {}).get("evidence_inventory") or []
            for e in ev_list:
                w.writerow([
                    sanitize_csv_cell(e.get("evidence_id")),
                    sanitize_csv_cell(e.get("evidence_type")),
                    sanitize_csv_cell(e.get("source_tool")),
                    sanitize_csv_cell(e.get("integrity_state")),
                    sanitize_csv_cell(e.get("summary")),
                ])
            return buf.getvalue()

        if fmt == ReportFormat.BURP_XML:
            from urllib.parse import urlsplit

            root = ET.Element("items", attrib={"burpVersion": "2024.1", "exportTime": str(payload.get("generated_at", "")), "reconxVersion": STAGE49_VERSION})
            target_scope = str(payload.get("target_scope", "unknown")).strip()
            scope_host = (urlsplit(target_scope).hostname if "://" in target_scope else target_scope.split("/")[0].split(":")[0]).strip().lower()
            raw_urls = self.repo.safe_rows("SELECT normalized_url FROM web_endpoints LIMIT 500")
            urls: List[tuple[str, str]] = []
            for row in raw_urls:
                u = str(row.get("normalized_url") or "").strip()
                if not u:
                    continue
                u_host = (urlsplit(u).hostname or "").strip().lower()
                if scope_host and u_host and (u_host == scope_host or u_host.endswith("." + scope_host)):
                    urls.append((u, u_host))
                if len(urls) >= 100:
                    break
            if not urls and target_scope and target_scope != "unknown":
                fallback_u = target_scope if "://" in target_scope else f"https://{target_scope}/"
                urls = [(fallback_u, scope_host or target_scope)]
            for idx, (u, u_host) in enumerate(urls[:100], 1):
                item = ET.SubElement(root, "item")
                ET.SubElement(item, "time").text = safe_xml(payload.get("generated_at"))
                ET.SubElement(item, "url").text = safe_xml(u)
                ET.SubElement(item, "host").text = safe_xml(u_host)
                ET.SubElement(item, "comment").text = safe_xml(f"ReconX Stage49 {payload.get('report_type')} item #{idx}")
            return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")

        raise ValueError(f"Unsupported report format '{fmt}'.")

    def generate_and_persist(self, spec: ReportCustomizationContract, *, synthesis: Optional[SynthesisBundleContract] = None) -> tuple[UnifiedReportRecord, str]:
        ws = sanitize_workspace_id(spec.workspace_id)
        payload = self.build_report_payload(spec, synthesis=synthesis)
        rendered = self.render_format(payload, spec.output_format)
        ext = {"json": "json", "markdown": "md", "html": "html", "csv": "csv", "burp_xml": "burp.xml"}[spec.output_format.value]
        rec_id = f"rep49_{hashlib.sha256(f'{ws}:{spec.report_type.value}:{utc_now().isoformat()}'.encode()).hexdigest()[:12]}"
        rel_path = f"{ws}/{rec_id}_{spec.report_type.value}.{ext}"
        full_path = resolve_safe_storage_file(self.output_dir, rel_path)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        raw_bytes = rendered.encode("utf-8")
        if len(raw_bytes) > spec.max_artifact_bytes:
            raise ValueError(f"Generated report exceeds max_artifact_bytes ({len(raw_bytes)} > {spec.max_artifact_bytes}).")
        full_path.write_bytes(raw_bytes)
        sha = hashlib.sha256(raw_bytes).hexdigest()

        ev_ids = payload.get("evidence_ids", [])
        cov = 100.0 if ev_ids else 0.0
        rec = UnifiedReportRecord(
            report_id=rec_id,
            workspace_id=ws,
            target_scope=spec.target_scope,
            report_type=spec.report_type,
            output_format=spec.output_format,
            workflow_execution_id=spec.workflow_execution_id,
            file_rel_path=rel_path,
            content_sha256=sha,
            size_bytes=len(raw_bytes),
            included_sections=payload.get("included_sections", []),
            excluded_sections=payload.get("excluded_sections", []),
            evidence_ids=ev_ids,
            evidence_coverage_pct=cov,
            redacted=True,
            integrity_status=IntegrityState.VERIFIED,
            limitations=payload.get("limitations", []),
        )
        self.repo.save_report(rec)
        return rec, rendered

    def verify_report_integrity(self, report_id: str, *, workspace_id: str = "default") -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        rows = self.repo.safe_rows("SELECT * FROM wf49_reports WHERE report_id=:id AND workspace_id=:ws", {"id": report_id, "ws": ws})
        if not rows:
            return {"report_id": report_id, "status": IntegrityState.MISSING.value, "detail": "Report record not found."}
        row = rows[0]
        try:
            full = resolve_safe_storage_file(self.output_dir, row["file_rel_path"])
        except Stage49SecurityError as exc:
            return {"report_id": report_id, "status": IntegrityState.UNREADABLE.value, "detail": str(exc)}
        if not full.exists():
            return {"report_id": report_id, "status": IntegrityState.MISSING.value, "detail": "Report artifact missing on disk."}
        actual_sha = hashlib.sha256(full.read_bytes()).hexdigest()
        status = IntegrityState.VERIFIED if actual_sha == row["content_sha256"] else IntegrityState.HASH_MISMATCH
        return {"report_id": report_id, "status": status.value, "expected_sha256": row["content_sha256"], "actual_sha256": actual_sha}
