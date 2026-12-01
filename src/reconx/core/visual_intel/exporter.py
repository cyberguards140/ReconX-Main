"""
ReconX Stage 48 — Secret-Redacted Multi-Format Visual Intelligence Exporter.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict

from reconx.core.repo_intel.security import SecretSafeRedactor
from reconx.core.visual_intel.security import safe_html, sanitize_csv_cell


class VisualIntelExporter:
    """Exports secret-redacted visual captures, classifications, comparisons & indicators."""

    @staticmethod
    def to_json(report: Dict[str, Any]) -> str:
        return json.dumps(SecretSafeRedactor.scrub_dict(report), indent=2, default=str)

    @staticmethod
    def to_csv(report: Dict[str, Any]) -> str:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["capture_id", "url", "status", "category", "interface_subtype", "confidence", "brands", "title_redacted"])
        cls_by_cap = {c.get("capture_id"): c for c in (report.get("classifications") or [])}
        brands_by_cap: Dict[str, list[str]] = {}
        for b in (report.get("brands") or []):
            brands_by_cap.setdefault(str(b.get("capture_id")), []).append(str(b.get("brand_name")))
        for cap in (report.get("captures") or []):
            cid = str(cap.get("capture_id"))
            cl = cls_by_cap.get(cid, {})
            w.writerow([
                sanitize_csv_cell(cid),
                sanitize_csv_cell(cap.get("url")),
                sanitize_csv_cell(cap.get("capture_status")),
                sanitize_csv_cell(cl.get("primary_category", "unknown")),
                sanitize_csv_cell(cl.get("interface_subtype", "none")),
                sanitize_csv_cell(cl.get("confidence_score", "")),
                sanitize_csv_cell(", ".join(brands_by_cap.get(cid, []))),
                sanitize_csv_cell(cap.get("page_title") or ""),
            ])
        return buf.getvalue()

    @staticmethod
    def to_markdown(report: Dict[str, Any]) -> str:
        scrub = SecretSafeRedactor.scrub_dict(report)
        cls_by_cap = {c.get("capture_id"): c for c in (scrub.get("classifications") or [])}
        lines = [
            "# ReconX Stage 48 Visual & Content Intelligence Report",
            "",
            f"- **Workspace:** `{scrub.get('workspace_id', 'default')}`",
            f"- **Captures:** {len(scrub.get('captures', []))}",
            f"- **Similarity Clusters:** {len(scrub.get('clusters', []))}",
            f"- **Historical Visual Comparisons:** {len(scrub.get('comparisons', []))}",
            "",
            "## Captured Pages & Classifications",
            "| Capture ID | URL | Status | Category | Confidence | Engine |",
            "|---|---|---|---|---:|---|",
        ]
        for cap in (scrub.get("captures") or []):
            cid = cap.get("capture_id")
            cl = cls_by_cap.get(cid, {})
            lines.append(
                f"| `{cid}` | `{cap.get('url')}` | {cap.get('capture_status')} | "
                f"{cl.get('primary_category', 'unknown')} | {cl.get('confidence_score', '-')} | {cap.get('rendering_engine')} |"
            )
        return "\n".join(lines)

    @staticmethod
    def to_html(report: Dict[str, Any]) -> str:
        scrub = SecretSafeRedactor.scrub_dict(report)
        cls_by_cap = {c.get("capture_id"): c for c in (scrub.get("classifications") or [])}
        rows = "".join(
            f"<tr><td>{safe_html(cap.get('capture_id'))}</td><td>{safe_html(cap.get('url'))}</td>"
            f"<td>{safe_html(cap.get('capture_status'))}</td>"
            f"<td>{safe_html(cls_by_cap.get(cap.get('capture_id'), {}).get('primary_category', 'unknown'))}</td></tr>"
            for cap in (scrub.get("captures") or [])
        )
        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'><title>ReconX Stage 48 Visual Report</title></head><body>"
            f"<h1>ReconX Visual &amp; Content Intelligence ({safe_html(scrub.get('target_scope', 'default'))})</h1>"
            "<table border='1'><tr><th>Capture ID</th><th>URL</th><th>Status</th><th>Category</th></tr>"
            f"{rows}</table></body></html>"
        )
