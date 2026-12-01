"""
ReconX Stage 35 — Multi-Format Exporter (JSON, Markdown, HTML, CSV).

Ensures all HTML output is strictly escaped (XSS-safe) and exported records never
leak unredacted credentials.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any

from reconx.core.api_schema.models import ApiSchemaSession


class SchemaExporter:
    """Exports Stage 35 schema intelligence sessions to JSON, Markdown, HTML, and CSV."""

    @staticmethod
    def export(session: ApiSchemaSession, fmt: str = "json") -> str:
        normalized_fmt = (fmt or "json").strip().lower()
        if normalized_fmt == "json":
            return SchemaExporter.to_json(session)
        if normalized_fmt in ("md", "markdown"):
            return SchemaExporter.to_markdown(session)
        if normalized_fmt == "html":
            return SchemaExporter.to_html(session)
        if normalized_fmt == "csv":
            return SchemaExporter.to_csv(session)
        raise ValueError(f"Unsupported export format '{fmt}'. Choose from: json, markdown, html, csv.")

    @staticmethod
    def to_json(session: ApiSchemaSession) -> str:
        payload: dict[str, Any] = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "status": session.status,
            "summary": session.summary_counts,
            "coverage": session.coverage.model_dump(mode="json"),
            "specs": [s.model_dump(mode="json", exclude={"raw_redacted_text"}) for s in session.specs],
            "correlations": [c.model_dump(mode="json") for c in session.correlations],
            "sources": [src.model_dump(mode="json") for src in session.sources],
            "warnings": session.warnings,
            "created_at": session.created_at.isoformat(),
        }
        return json.dumps(payload, indent=2, default=str)

    @staticmethod
    def to_csv(session: ApiSchemaSession) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "spec_id",
            "title",
            "format",
            "declared_version",
            "validation_status",
            "method",
            "normalized_path",
            "operation_id",
            "deprecated",
            "param_count",
            "security_schemes",
            "correlation_status",
        ])
        for spec in session.specs:
            if not spec.operations:
                writer.writerow([
                    spec.spec_id,
                    spec.title or "",
                    spec.detected_format.value,
                    spec.declared_version or "",
                    spec.validation_status.value,
                    "",
                    "",
                    "",
                    "",
                    0,
                    "",
                    "no_operations",
                ])
                continue
            for op in spec.operations:
                sec = ",".join(s.scheme_name for s in op.security_requirements)
                writer.writerow([
                    spec.spec_id,
                    spec.title or "",
                    spec.detected_format.value,
                    spec.declared_version or "",
                    spec.validation_status.value,
                    op.http_method,
                    op.normalized_path,
                    op.operation_id or "",
                    "true" if op.deprecated else "false",
                    len(op.parameters),
                    sec,
                    op.correlation_status,
                ])
        return buf.getvalue()

    @staticmethod
    def to_markdown(session: ApiSchemaSession) -> str:
        counts = session.summary_counts
        cov = session.coverage
        lines = [
            f"# ReconX Stage 35 — API Schema Intelligence Report ({session.target})",
            "",
            f"- **Session ID**: `{session.session_id}`",
            f"- **Profile**: `{session.profile}`",
            f"- **Status**: `{session.status}`",
            f"- **Specs Discovered / Valid**: {counts['specs_discovered']} / {counts['specs_valid']}",
            f"- **Documented Operations**: {counts['total_operations']}",
            f"- **Parameters / Components / Security Schemes**: {counts['total_parameters']} / {counts['total_components']} / {counts['total_security_schemes']}",
            f"- **References (Unresolved)**: {counts['total_references']} ({counts['unresolved_references']})",
            f"- **Coverage Ratio**: {cov.coverage_ratio:.1%} (Corroborated: {cov.documented_and_observed_count}, Doc-Only: {cov.documented_only_count}, Undocumented Observed: {cov.undocumented_observed_count})",
            "",
            "## Discovered Specifications",
            "",
            "| Spec ID | Title | Format | Declared Version | Validation | Operations | Unresolved Refs |",
            "|---|---|---|---|---|---:|---:|",
        ]
        for s in session.specs:
            lines.append(
                f"| `{s.spec_id}` | {s.title or '-'} | `{s.detected_format.value}` | "
                f"`{s.declared_version or '-'}` | `{s.validation_status.value}` | {len(s.operations)} | {s.unresolved_ref_count} |"
            )

        lines.extend(["", "## Documented Operations & Correlation", "", "| Method | Normalized Path | Operation ID | Params | Auth | Correlation |", "|---|---|---|---:|---|---|"])
        for s in session.specs:
            for op in s.operations:
                auth_str = ", ".join(r.scheme_name for r in op.security_requirements) or "none"
                lines.append(
                    f"| `{op.http_method}` | `{op.normalized_path}` | `{op.operation_id or '-'}` | "
                    f"{len(op.parameters)} | `{auth_str}` | `{op.correlation_status}` |"
                )

        if session.correlations:
            lines.extend(["", "## Undocumented & Discrepancy Highlights", ""])
            for c in session.correlations:
                if c.classification.value in ("undocumented_endpoint", "method_mismatch", "ambiguous_match") or c.auth_discrepancy:
                    lines.append(
                        f"- **{c.classification.value}**: doc=`{c.spec_method or '-'} {c.spec_path or '-'}` vs "
                        f"obs=`{c.endpoint_method or '-'} {c.endpoint_path or '-'}` (confidence={c.confidence:.2f}; {', '.join(c.match_reasons)})"
                    )
        return "\n".join(lines) + "\n"

    @staticmethod
    def to_html(session: ApiSchemaSession) -> str:
        e = html.escape
        counts = session.summary_counts
        cov = session.coverage
        spec_rows = []
        for s in session.specs:
            spec_rows.append(
                "<tr>"
                f"<td><code>{e(s.spec_id)}</code></td>"
                f"<td>{e(s.title or '-')}</td>"
                f"<td>{e(s.detected_format.value)}</td>"
                f"<td>{e(s.declared_version or '-')}</td>"
                f"<td>{e(s.validation_status.value)}</td>"
                f"<td>{len(s.operations)}</td>"
                f"<td>{s.unresolved_ref_count}</td>"
                "</tr>"
            )
        op_rows = []
        for s in session.specs:
            for op in s.operations:
                auth_str = ", ".join(r.scheme_name for r in op.security_requirements) or "none"
                op_rows.append(
                    "<tr>"
                    f"<td><strong>{e(op.http_method)}</strong></td>"
                    f"<td><code>{e(op.normalized_path)}</code></td>"
                    f"<td>{e(op.operation_id or '-')}</td>"
                    f"<td>{len(op.parameters)}</td>"
                    f"<td>{e(auth_str)}</td>"
                    f"<td>{e(op.correlation_status)}</td>"
                    "</tr>"
                )
        return (
            "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
            f"<title>ReconX Stage 35 Report - {e(session.target)}</title>"
            "<style>body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px;}"
            "table{width:100%;border-collapse:collapse;margin:16px 0;}th,td{border:1px solid #334155;padding:8px;text-align:left;}"
            "th{background:#1e293b;color:#38bdf8;}code{color:#a5f3fc;}</style></head><body>"
            f"<h1>ReconX API Schema Intelligence: {e(session.target)}</h1>"
            f"<p>Session: <code>{e(session.session_id)}</code> | Profile: <code>{e(session.profile)}</code> | "
            f"Specs: {counts['specs_discovered']} | Operations: {counts['total_operations']} | "
            f"Coverage: {cov.coverage_ratio:.1%}</p>"
            "<h2>Specifications</h2><table><thead><tr><th>Spec ID</th><th>Title</th><th>Format</th><th>Version</th>"
            "<th>Validation</th><th>Operations</th><th>Unresolved Refs</th></tr></thead><tbody>"
            + "".join(spec_rows)
            + "</tbody></table><h2>Operations</h2><table><thead><tr><th>Method</th><th>Normalized Path</th>"
            "<th>Operation ID</th><th>Parameters</th><th>Auth</th><th>Correlation</th></tr></thead><tbody>"
            + "".join(op_rows)
            + "</tbody></table></body></html>"
        )
