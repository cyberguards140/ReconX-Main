"""
ReconX Stage 41 — Secret-Free Multi-Format Lifecycle Intelligence Exporter (JSON, Markdown, HTML, CSV).

Supports all 9 Section 18 report projections:
inventory, version_inventory, lifecycle_status, end_of_life, upcoming_deadlines,
release_comparison, technology_changes, provenance, unknown_and_conflicting.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, Dict, List, Optional

from reconx.core.tech_lifecycle.models import (
    LifecycleEvaluation,
    LifecycleStatus,
    TechLifecycleSession,
    VersionComparisonOutcome,
)
from reconx.core.tech_lifecycle.security import redact_secrets_from_text, sanitize_csv_cell


def _filter_evaluations(session: TechLifecycleSession, report_kind: str = "all") -> List[LifecycleEvaluation]:
    k = (report_kind or "all").strip().lower()
    evals = session.evaluations
    if k in ("end_of_life", "eol"):
        return [e for e in evals if e.lifecycle_status in (LifecycleStatus.END_OF_LIFE, LifecycleStatus.UNSUPPORTED)]
    if k in ("upcoming_deadlines", "upcoming"):
        return [e for e in evals if e.lifecycle_status in (LifecycleStatus.END_OF_SUPPORT_ANNOUNCED, LifecycleStatus.DEPRECATED) or bool(e.eol_date)]
    if k in ("unknown_and_conflicting", "unknowns"):
        return [e for e in evals if e.lifecycle_status in (LifecycleStatus.UNKNOWN, LifecycleStatus.CONFLICTING_INFORMATION) or e.has_conflict]
    if k in ("release_comparison", "comparison"):
        return [e for e in evals if e.comparison_result != VersionComparisonOutcome.CURRENT]
    return list(evals)


class TechLifecycleExporter:
    """Exports Stage 41 sessions cleanly without secrets, XSS, CSV formula injection, or vuln hallucination."""

    @staticmethod
    def export(session: TechLifecycleSession, fmt: str = "json", *, report_kind: str = "all") -> str:
        f = (fmt or "json").strip().lower()
        if f == "json":
            return TechLifecycleExporter.to_json(session, report_kind=report_kind)
        if f in ("md", "markdown"):
            return TechLifecycleExporter.to_markdown(session, report_kind=report_kind)
        if f == "html":
            return TechLifecycleExporter.to_html(session, report_kind=report_kind)
        if f == "csv":
            return TechLifecycleExporter.to_csv(session, report_kind=report_kind)
        raise ValueError(f"Unsupported format '{fmt}'. Choose from json, markdown, html, csv.")

    @staticmethod
    def to_json(session: TechLifecycleSession, *, report_kind: str = "all") -> str:
        cfg = session.config
        filtered = _filter_evaluations(session, report_kind)
        payload: Dict[str, Any] = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "report_kind": report_kind,
            "as_of_date": session.as_of_date,
            "summary": session.summary_counts,
            "evaluations": [e.model_dump(mode="json") for e in filtered],
            "observations": [o.model_dump(mode="json") for o in session.observations],
            "vulnerability_assessment_disclaimer": "Stage 41 evaluates technology support/lifecycle only; never infers CVE exploitability.",
            "credentials_exported": False,
        }
        if cfg.include_provenance is not False:
            payload["provenance"] = [p.model_dump(mode="json") for p in session.provenance]
        if cfg.include_conflicts is not False:
            payload["conflicts"] = [c.model_dump(mode="json") for c in session.conflicts]
        return redact_secrets_from_text(json.dumps(payload, indent=2, default=str))

    @staticmethod
    def to_markdown(session: TechLifecycleSession, *, report_kind: str = "all") -> str:
        sc = session.summary_counts
        filtered = _filter_evaluations(session, report_kind)
        lines = [
            f"# ReconX Stage 41 Technology Lifecycle Report — `{session.target}` ({report_kind})",
            f"- **Session ID:** `{session.session_id}` | **Profile:** `{session.profile}` | **Evaluated:** `{sc['technologies_detected']}`",
            f"- **Lifecycle Breakdown:** Supported={sc['current_or_supported']}, Maintenance={sc['maintenance_only']}, Deprecated/Announced={sc['deprecated_or_announced']}, EOL/Unsupported={sc['end_of_life_or_unsupported']}, Unknown={sc['unknown_lifecycle']}, Conflicts={sc['conflicting_count']}",
            "- **Disclaimer:** *Lifecycle support states do NOT assert confirmed vulnerabilities or CVEs.*",
            "",
            "| Product | Vendor | Version | Status | Comparison | Latest Known | EOL Date | Confidence | Uncertainty / Notes |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for e in filtered:
            unc = ", ".join(e.unknown_fields) if e.unknown_fields else "-"
            lines.append(
                f"| {e.product_name} | {e.vendor_name} | `{e.normalized_version or 'unknown'}` | {e.lifecycle_status.value} | {e.comparison_result.value} | {e.latest_known_release or '-'} | {e.eol_date or '-'} | {e.lifecycle_data_confidence:.2f} | {unc} |"
            )
        if session.conflicts and session.config.include_conflicts is not False:
            lines += ["", "## Conflicting Lifecycle Observations", ""]
            for c in session.conflicts:
                lines.append(f"- **{c.conflict_kind.value}** (`{c.product_id}`): {c.source_a}: {c.detail_a} vs {c.source_b}: {c.detail_b}")
        return redact_secrets_from_text("\n".join(lines))

    @staticmethod
    def to_html(session: TechLifecycleSession, *, report_kind: str = "all") -> str:
        filtered = _filter_evaluations(session, report_kind)
        rows = []
        for e in filtered:
            rows.append(
                "<tr>"
                f"<td>{html.escape(e.product_name)}</td>"
                f"<td>{html.escape(e.vendor_name)}</td>"
                f"<td><code>{html.escape(e.normalized_version or 'unknown')}</code></td>"
                f"<td>{html.escape(e.lifecycle_status.value)}</td>"
                f"<td>{html.escape(e.comparison_result.value)}</td>"
                f"<td>{html.escape(e.latest_known_release or '-')}</td>"
                f"<td>{html.escape(e.eol_date or '-')}</td>"
                f"<td>{html.escape(e.vulnerability_status)}</td>"
                "</tr>"
            )
        body = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'><title>ReconX Stage 41 Report</title>"
            "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:20px;}"
            "table{border-collapse:collapse;width:100%;font-size:13px;}th,td{border:1px solid #334155;padding:6px 8px;text-align:left;}</style>"
            "</head><body>"
            f"<h2>ReconX Stage 41 Lifecycle Intelligence &mdash; {html.escape(session.target)} ({html.escape(report_kind)})</h2>"
            "<p><em>Pure lifecycle &amp; support analysis. Zero vulnerability inference.</em></p>"
            "<table><thead><tr><th>Product</th><th>Vendor</th><th>Version</th><th>Lifecycle Status</th><th>Comparison</th><th>Latest Known</th><th>EOL Date</th><th>Vulnerability Status</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></body></html>"
        )
        return redact_secrets_from_text(body)

    @staticmethod
    def to_csv(session: TechLifecycleSession, *, report_kind: str = "all") -> str:
        filtered = _filter_evaluations(session, report_kind)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "session_id",
            "application",
            "product_name",
            "vendor_name",
            "category",
            "detected_version_raw",
            "normalized_version",
            "lifecycle_status",
            "comparison_result",
            "latest_known_release",
            "latest_supported_release",
            "eol_date",
            "date_confidence",
            "freshness_state",
            "vulnerability_status",
        ])
        for e in filtered:
            writer.writerow([
                sanitize_csv_cell(session.session_id),
                sanitize_csv_cell(e.application),
                sanitize_csv_cell(e.product_name),
                sanitize_csv_cell(e.vendor_name),
                sanitize_csv_cell(e.category.value),
                sanitize_csv_cell(e.detected_version_raw or ""),
                sanitize_csv_cell(e.normalized_version or ""),
                sanitize_csv_cell(e.lifecycle_status.value),
                sanitize_csv_cell(e.comparison_result.value),
                sanitize_csv_cell(e.latest_known_release or ""),
                sanitize_csv_cell(e.latest_supported_release or ""),
                sanitize_csv_cell(e.eol_date or ""),
                sanitize_csv_cell(e.date_confidence.value),
                sanitize_csv_cell(e.freshness_state),
                sanitize_csv_cell(e.vulnerability_status),
            ])
        return redact_secrets_from_text(buf.getvalue())
