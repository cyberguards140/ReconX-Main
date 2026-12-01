"""
ReconX Stage 38 — Redacted, Escaped Multi-Format Technology Inventory Exporter.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, List

from reconx.core.tech_intel.models import TechIntelSession
from reconx.core.tech_intel.security import redact_excerpt, sanitize_csv_cell, sanitize_source_location


class TechnologyExporter:
    """Exports Stage 38 technology inventory in JSON, Markdown, HTML (escaped), and CSV (formula-safe)."""

    @staticmethod
    def enabled_formats(session: TechIntelSession) -> List[str]:
        cfg = session.config
        fmts: List[str] = []
        if cfg.output_json is not False:
            fmts.append("json")
        if cfg.output_markdown is not False:
            fmts.append("markdown")
        if cfg.output_html is not False:
            fmts.append("html")
        if cfg.output_csv is not False:
            fmts.append("csv")
        return fmts

    @staticmethod
    def export(session: TechIntelSession, fmt: str = "json") -> str:
        f = (fmt or "json").strip().lower()
        if f == "json":
            return TechnologyExporter.to_json(session)
        if f in ("md", "markdown"):
            return TechnologyExporter.to_markdown(session)
        if f == "html":
            return TechnologyExporter.to_html(session)
        if f == "csv":
            return TechnologyExporter.to_csv(session)
        raise ValueError(f"Unsupported export format '{fmt}'. Choose from: json, markdown, html, csv.")

    @staticmethod
    def to_json(session: TechIntelSession) -> str:
        cfg = session.config
        inc_ev = cfg.include_evidence is not False
        inc_conf = cfg.include_confidence is not False
        inc_ver = cfg.include_version_candidates is not False
        inc_fp = cfg.include_false_positives is not False
        inc_prov = cfg.include_provenance is not False

        dets_out: List[dict[str, Any]] = []
        for d in session.detections:
            if d.is_false_positive and not inc_fp:
                continue
            item: dict[str, Any] = {
                "detection_id": d.detection_id,
                "tech_id": d.tech_id,
                "canonical_name": d.canonical_name,
                "vendor": d.vendor,
                "category": d.category.value,
                "application": sanitize_source_location(d.application),
                "scope_level": d.scope_level.value,
                "detection_state": d.detection_state.value,
                "version_summary": d.version_summary,
                "has_conflict": d.has_conflict,
                "is_false_positive": d.is_false_positive,
                "is_third_party": d.is_third_party,
                "page_associations": [sanitize_source_location(p) for p in d.page_associations],
                "asset_associations": [sanitize_source_location(a) for a in d.asset_associations],
                "endpoint_associations": [sanitize_source_location(e) for e in d.endpoint_associations],
                "is_redacted": True,
            }
            if inc_conf:
                item["confidence"] = d.confidence
                item["confidence_explanation"] = d.confidence_explanation
            if inc_ver:
                item["version_candidates"] = [v.model_dump(mode="json") for v in d.version_candidates]
            if inc_prov:
                item["evidence_sources"] = list(d.evidence_sources)
                item["matching_rules"] = list(d.matching_rules)
                item["rule_version"] = d.rule_version
            if inc_ev:
                item["evidence_records"] = [
                    {
                        **e.model_dump(mode="json"),
                        "source_location": sanitize_source_location(e.source_location),
                        "matched_pattern": redact_excerpt(e.matched_pattern),
                        "raw_excerpt_redacted": redact_excerpt(e.raw_excerpt_redacted) if e.raw_excerpt_redacted else None,
                    }
                    for e in d.evidence_records
                ]
            dets_out.append(item)

        payload: dict[str, Any] = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "status": session.status,
            "rule_catalogue_version": session.rule_catalogue_version,
            "summary": session.summary_counts,
            "detections": dets_out,
            "conflicts": [c.model_dump(mode="json") for c in session.conflicts],
            "graph_metrics": session.graph_metrics,
            "warnings": session.warnings,
            "created_at": session.created_at.isoformat(),
        }
        if inc_fp:
            payload["false_positives"] = [fp.model_dump(mode="json") for fp in session.false_positives]
        if cfg.include_historical_changes is not False:
            payload["snapshots"] = [s.model_dump(mode="json") for s in session.snapshots]
        return json.dumps(payload, indent=2, default=str)

    @staticmethod
    def to_csv(session: TechIntelSession) -> str:
        cfg = session.config
        inc_conf = cfg.include_confidence is not False
        buf = io.StringIO()
        writer = csv.writer(buf)
        headers = [
            "detection_id",
            "tech_id",
            "canonical_name",
            "vendor",
            "category",
            "application",
            "scope_level",
            "version_summary",
            "detection_state",
            "is_third_party",
            "has_conflict",
            "is_false_positive",
            "evidence_sources",
        ]
        if inc_conf:
            headers.append("confidence")
        writer.writerow(headers)

        for d in session.detections:
            row: List[Any] = [
                sanitize_csv_cell(d.detection_id),
                sanitize_csv_cell(d.tech_id),
                sanitize_csv_cell(d.canonical_name),
                sanitize_csv_cell(d.vendor),
                sanitize_csv_cell(d.category.value),
                sanitize_csv_cell(sanitize_source_location(d.application)),
                sanitize_csv_cell(d.scope_level.value),
                sanitize_csv_cell(d.version_summary or ""),
                sanitize_csv_cell(d.detection_state.value),
                str(bool(d.is_third_party)).lower(),
                str(bool(d.has_conflict)).lower(),
                str(bool(d.is_false_positive)).lower(),
                sanitize_csv_cell("; ".join(d.evidence_sources)),
            ]
            if inc_conf:
                row.append(d.confidence)
            writer.writerow(row)
        return buf.getvalue()

    @staticmethod
    def to_markdown(session: TechIntelSession) -> str:
        c = session.summary_counts
        cfg = session.config
        inc_conf = cfg.include_confidence is not False
        lines = [
            f"# ReconX Stage 38 — Technology Fingerprinting Report ({session.target})",
            "",
            f"- **Session ID**: `{session.session_id}` | **Rule Version**: `{session.rule_catalogue_version}`",
            f"- **Profile**: `{session.profile}` | **Status**: `{session.status}`",
            f"- **Detected Technologies / Evidence / Versions**: {c['total_technologies']} / {c['total_evidence']} / {c['total_versions']}",
            f"- **Conflicts / Third-Party / False Positives / Unknown**: {c['conflicting_count']} / {c['third_party_count']} / {c['false_positive_count']} / {c['unknown_count']}",
            "",
            "## Technology Inventory",
            "",
            "| Technology | Vendor | Category | Version | State | Sources | Scope | Conf |",
            "|---|---|---|---|---|---|---|---:|",
        ]
        for d in session.detections[:500]:
            cf = f"{d.confidence:.2f}" if inc_conf else "-"
            lines.append(
                f"| `{d.canonical_name}` | `{d.vendor}` | `{d.category.value}` | `{d.version_summary or 'unknown'}` | "
                f"`{d.detection_state.value}` | `{', '.join(d.evidence_sources)}` | `{d.scope_level.value}` | {cf} |"
            )
        if session.conflicts:
            lines.extend(["", "## Conflicts & Ambiguities", "", "| Tech ID | Kind | Detail A | Detail B |", "|---|---|---|---|"])
            for cf in session.conflicts[:200]:
                lines.append(f"| `{cf.tech_id}` | `{cf.conflict_kind.value}` | {cf.detail_a} | {cf.detail_b} |")
        return "\n".join(lines) + "\n"

    @staticmethod
    def to_html(session: TechIntelSession) -> str:
        e = html.escape
        c = session.summary_counts
        rows: List[str] = []
        for d in session.detections[:500]:
            rows.append(
                "<tr>"
                f"<td><strong>{e(d.canonical_name)}</strong></td>"
                f"<td>{e(d.vendor)}</td>"
                f"<td>{e(d.category.value)}</td>"
                f"<td><code>{e(d.version_summary or 'unknown')}</code></td>"
                f"<td>{e(d.detection_state.value)}</td>"
                f"<td>{e(', '.join(d.evidence_sources))}</td>"
                f"<td>{e(sanitize_source_location(d.application))}</td>"
                f"<td>{d.confidence:.2f}</td>"
                "</tr>"
            )
        conf_rows: List[str] = []
        for cf in session.conflicts[:200]:
            conf_rows.append(
                "<tr>"
                f"<td><code>{e(cf.tech_id)}</code></td>"
                f"<td>{e(cf.conflict_kind.value)}</td>"
                f"<td>{e(cf.detail_a)}</td>"
                f"<td>{e(cf.detail_b)}</td>"
                "</tr>"
            )
        return (
            "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
            f"<title>ReconX Stage 38 Report - {e(session.target)}</title>"
            "<style>body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px;}"
            "table{width:100%;border-collapse:collapse;margin:16px 0;}th,td{border:1px solid #334155;padding:7px;text-align:left;font-size:13px;}"
            "th{background:#1e293b;color:#38bdf8;}code{color:#a5f3fc;}</style></head><body>"
            f"<h1>ReconX Technology Intelligence: {e(session.target)}</h1>"
            f"<p>Session: <code>{e(session.session_id)}</code> | Technologies: {c['total_technologies']} | "
            f"Evidence: {c['total_evidence']} | Versions: {c['total_versions']} | Conflicts: {c['conflicting_count']} | "
            f"False Positives: {c['false_positive_count']}</p>"
            "<h2>Detected Technologies (Evidence-Backed)</h2><table><thead><tr>"
            "<th>Technology</th><th>Vendor</th><th>Category</th><th>Version</th><th>State</th>"
            "<th>Sources</th><th>Application</th><th>Conf</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table><h2>Conflicting Signals</h2><table><thead><tr>"
            "<th>Tech ID</th><th>Kind</th><th>Detail A</th><th>Detail B</th></tr></thead><tbody>"
            + "".join(conf_rows)
            + "</tbody></table></body></html>"
        )
