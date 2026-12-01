"""
ReconX Stage 36 — Privacy-Preserving, Escaped Multi-Format Parameter Exporter.

Generates JSON, Markdown, HTML (strictly escaped against XSS), and CSV
(formula-injection-neutralized) reports without ever exporting sensitive values.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any

from reconx.core.api_parameters.models import ParameterSession
from reconx.core.api_parameters.security import sanitize_csv_cell


class ParameterExporter:
    """Exports Stage 36 parameter intelligence in JSON, Markdown, HTML, and CSV."""

    @staticmethod
    def export(session: ParameterSession, fmt: str = "json") -> str:
        f = (fmt or "json").strip().lower()
        if f == "json":
            return ParameterExporter.to_json(session)
        if f in ("md", "markdown"):
            return ParameterExporter.to_markdown(session)
        if f == "html":
            return ParameterExporter.to_html(session)
        if f == "csv":
            return ParameterExporter.to_csv(session)
        raise ValueError(f"Unsupported export format '{fmt}'. Choose from: json, markdown, html, csv.")

    @staticmethod
    def to_json(session: ParameterSession) -> str:
        cfg = session.config
        inc_prov = cfg.include_provenance is not False
        inc_src = cfg.include_source_locations is not False
        inc_conf = cfg.include_confidence is not False

        params_out = []
        for p in session.parameters:
            item: dict[str, Any] = {
                "param_key_id": p.param_key_id,
                "application": p.application,
                "host": p.host,
                "endpoint_path": p.endpoint_path,
                "http_method": p.http_method,
                "original_name": p.original_name,
                "normalized_name": p.normalized_name,
                "structural_path": p.structural_path,
                "location": p.location.value,
                "structural_type": p.structural_type.value,
                "declared_type": p.declared_type,
                "requiredness": p.requiredness.value,
                "sensitivity_label": p.sensitivity_label.value,
                "semantic_category": p.semantic_category.value,
                "occurrence_count": p.occurrence_count,
                "default_value_redacted": p.default_value_redacted,
                "is_redacted": True,
            }
            if inc_prov:
                item["evidence_types"] = [e.value for e in p.evidence_types]
                item["primary_evidence"] = p.primary_evidence.value
            if inc_conf:
                item["confidence"] = p.confidence
            if inc_src:
                item["occurrences"] = [o.model_dump(mode="json") for o in p.occurrences]
            params_out.append(item)

        payload = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "status": session.status,
            "summary": session.summary_counts,
            "parameters": params_out,
            "query_structures": [q.model_dump(mode="json") for q in session.query_structures],
            "body_properties": [b.model_dump(mode="json") for b in session.body_properties],
            "header_cookies": [h.model_dump(mode="json") for h in session.header_cookies],
            "graphql_params": [g.model_dump(mode="json") for g in session.graphql_params],
            "correlations": [c.model_dump(mode="json") for c in session.correlations],
            "conflicts": [c.model_dump(mode="json") for c in session.conflicts],
            "shared_groups": [g.model_dump(mode="json") for g in session.shared_groups],
            "warnings": session.warnings,
            "created_at": session.created_at.isoformat(),
        }
        return json.dumps(payload, indent=2, default=str)

    @staticmethod
    def to_csv(session: ParameterSession) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "param_key_id",
            "application",
            "host",
            "method",
            "endpoint_path",
            "original_name",
            "normalized_name",
            "structural_path",
            "location",
            "structural_type",
            "requiredness",
            "primary_evidence",
            "sensitivity_label",
            "semantic_category",
            "occurrence_count",
            "confidence",
        ])
        for p in session.parameters:
            writer.writerow([
                sanitize_csv_cell(p.param_key_id),
                sanitize_csv_cell(p.application),
                sanitize_csv_cell(p.host),
                sanitize_csv_cell(p.http_method),
                sanitize_csv_cell(p.endpoint_path),
                sanitize_csv_cell(p.original_name),
                sanitize_csv_cell(p.normalized_name),
                sanitize_csv_cell(p.structural_path),
                sanitize_csv_cell(p.location.value),
                sanitize_csv_cell(p.structural_type.value),
                sanitize_csv_cell(p.requiredness.value),
                sanitize_csv_cell(p.primary_evidence.value),
                sanitize_csv_cell(p.sensitivity_label.value),
                sanitize_csv_cell(p.semantic_category.value),
                p.occurrence_count,
                p.confidence,
            ])
        return buf.getvalue()

    @staticmethod
    def to_markdown(session: ParameterSession) -> str:
        c = session.summary_counts
        lines = [
            f"# ReconX Stage 36 — API Parameter Intelligence Report ({session.target})",
            "",
            f"- **Session ID**: `{session.session_id}`",
            f"- **Profile**: `{session.profile}` | **Status**: `{session.status}`",
            f"- **Distinct Parameters / Occurrences**: {c['total_parameters']} / {c['total_occurrences']}",
            f"- **Query-String / Body Properties / Headers+Cookies / GraphQL**: {c['query_string_count']} / {c['body_property_count']} / {c['header_cookie_count']} / {c['graphql_param_count']}",
            f"- **Sensitive Candidates / Conflicts / Shared Groups**: {c['sensitive_candidates_count']} / {c['conflict_count']} / {c['shared_group_count']}",
            "",
            "## Parameter Inventory (Redacted Values Only)",
            "",
            "| Method | Endpoint | Original Name | Structural Path | Location | Type | Requiredness | Sensitivity | Provenance |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for p in session.parameters[:500]:
            lines.append(
                f"| `{p.http_method}` | `{p.endpoint_path}` | `{p.original_name}` | `{p.structural_path}` | "
                f"`{p.location.value}` | `{p.structural_type.value}` | `{p.requiredness.value}` | "
                f"`{p.sensitivity_label.value}` | `{p.primary_evidence.value}` |"
            )

        if session.conflicts:
            lines.extend(["", "## Cross-Source Discrepancies & Conflicts", "", "| Conflict Kind | Endpoint | Parameter | Detail A | Detail B |", "|---|---|---|---|---|"])
            for cf in session.conflicts[:200]:
                lines.append(
                    f"| `{cf.conflict_kind.value}` | `{cf.http_method} {cf.endpoint_path}` | `{cf.param_name}` | {cf.detail_a or '-'} | {cf.detail_b or '-'} |"
                )

        if session.shared_groups:
            lines.extend(["", "## Shared Parameter Catalogue", "", "| Parameter | Category | Endpoints | Locations |", "|---|---|---:|---|"])
            for sg in session.shared_groups[:100]:
                lines.append(f"| `{sg.normalized_name}` | `{sg.semantic_category.value}` | {sg.endpoint_count} | `{', '.join(sg.locations)}` |")

        return "\n".join(lines) + "\n"

    @staticmethod
    def to_html(session: ParameterSession) -> str:
        e = html.escape
        c = session.summary_counts
        rows = []
        for p in session.parameters[:500]:
            rows.append(
                "<tr>"
                f"<td><strong>{e(p.http_method)}</strong></td>"
                f"<td><code>{e(p.endpoint_path)}</code></td>"
                f"<td><code>{e(p.original_name)}</code></td>"
                f"<td><code>{e(p.structural_path)}</code></td>"
                f"<td>{e(p.location.value)}</td>"
                f"<td>{e(p.structural_type.value)}</td>"
                f"<td>{e(p.sensitivity_label.value)}</td>"
                f"<td>{e(p.primary_evidence.value)}</td>"
                "</tr>"
            )
        conf_rows = []
        for cf in session.conflicts[:200]:
            conf_rows.append(
                "<tr>"
                f"<td>{e(cf.conflict_kind.value)}</td>"
                f"<td><code>{e(cf.http_method)} {e(cf.endpoint_path)}</code></td>"
                f"<td><code>{e(cf.param_name)}</code></td>"
                f"<td>{e(cf.detail_a or '-')} vs {e(cf.detail_b or '-')}</td>"
                "</tr>"
            )
        return (
            "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
            f"<title>ReconX Stage 36 Report - {e(session.target)}</title>"
            "<style>body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px;}"
            "table{width:100%;border-collapse:collapse;margin:16px 0;}th,td{border:1px solid #334155;padding:7px;text-align:left;font-size:13px;}"
            "th{background:#1e293b;color:#38bdf8;}code{color:#a5f3fc;}</style></head><body>"
            f"<h1>ReconX API Parameter Intelligence: {e(session.target)}</h1>"
            f"<p>Session: <code>{e(session.session_id)}</code> | Parameters: {c['total_parameters']} | "
            f"Occurrences: {c['total_occurrences']} | Sensitive Candidates: {c['sensitive_candidates_count']} | "
            f"Conflicts: {c['conflict_count']}</p>"
            "<h2>Parameter Inventory (Values Redacted)</h2><table><thead><tr><th>Method</th><th>Endpoint</th>"
            "<th>Original Name</th><th>Structural Path</th><th>Location</th><th>Type</th><th>Sensitivity</th><th>Provenance</th></tr></thead><tbody>"
            + "".join(rows)
            + "</tbody></table><h2>Cross-Source Discrepancies</h2><table><thead><tr><th>Conflict</th><th>Endpoint</th>"
            "<th>Parameter</th><th>Details</th></tr></thead><tbody>"
            + "".join(conf_rows)
            + "</tbody></table></body></html>"
        )
