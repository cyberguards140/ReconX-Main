"""
ReconX Stage 37 — Privacy-Preserving, Escaped Multi-Format Communication Exporter.

Generates JSON, Markdown, HTML (strictly escaped against XSS), and CSV
(formula-injection-neutralized) reports over Stage 37 application communication maps
while honoring mandatory redaction guarantees and output visibility toggles.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, List

from reconx.core.app_communication.models import AppCommSession
from reconx.core.app_communication.security import (
    redact_excerpt,
    sanitize_csv_cell,
    sanitize_source_location,
)


class CommunicationExporter:
    """Exports Stage 37 frontend <-> backend communication intelligence."""

    @staticmethod
    def enabled_formats(session: AppCommSession) -> List[str]:
        cfg = session.config
        fmts: List[str] = []
        if cfg.output_json is not False:
            fmts.append("json")
        if cfg.output_markdown is not False:
            fmts.append("markdown")
        if cfg.output_html is not False:
            fmts.append("html")
        if cfg.output_csv:
            fmts.append("csv")
        return fmts

    @staticmethod
    def export(session: AppCommSession, fmt: str = "json") -> str:
        f = (fmt or "json").strip().lower()
        if f == "json":
            return CommunicationExporter.to_json(session)
        if f in ("md", "markdown"):
            return CommunicationExporter.to_markdown(session)
        if f == "html":
            return CommunicationExporter.to_html(session)
        if f == "csv":
            return CommunicationExporter.to_csv(session)
        raise ValueError(f"Unsupported export format '{fmt}'. Choose from: json, markdown, html, csv.")

    @staticmethod
    def to_json(session: AppCommSession) -> str:
        cfg = session.config
        inc_prov = cfg.include_provenance is not False
        inc_conf = cfg.include_confidence is not False
        inc_src = cfg.include_source_locations is not False
        inc_hist = cfg.include_historical_changes is not False
        inc_graph = cfg.include_graph_relationships is not False
        sens_p = cfg.sensitive_parameter_names
        max_len = cfg.max_evidence_excerpt_length

        rels_out: List[dict[str, Any]] = []
        for r in session.relationships:
            item: dict[str, Any] = {
                "relationship_id": r.relationship_id,
                "app_id": r.app_id,
                "page_id": r.page_id if inc_src else None,
                "asset_id": r.asset_id,
                "client_id": r.client_id,
                "call_site_id": r.call_site_id if inc_src else None,
                "endpoint_id": r.endpoint_id,
                "endpoint_url": sanitize_source_location(r.endpoint_url),
                "endpoint_host": r.endpoint_host,
                "endpoint_path": r.endpoint_path,
                "http_method": r.http_method,
                "api_group": r.api_group,
                "spec_operation_id": r.spec_operation_id,
                "classification": r.classification.value,
                "protocol": r.protocol.value,
                "direction": r.direction.value,
                "service_category": r.service_category.value,
                "relationship_state": r.relationship_state.value,
                "is_third_party": r.is_third_party,
                "is_redacted": True,
            }
            if inc_prov:
                item["evidence_state"] = r.evidence_state.value
                item["rules_applied"] = list(r.rules_applied)
                item["supporting_evidence"] = [
                    redact_excerpt(e_txt, max_len=max_len, custom_sensitive=sens_p)
                    for e_txt in r.supporting_evidence
                ]
                item["conflicting_evidence"] = [
                    redact_excerpt(e_txt, max_len=max_len, custom_sensitive=sens_p)
                    for e_txt in r.conflicting_evidence
                ]
                item["algorithm_version"] = r.algorithm_version
            if inc_conf:
                item["confidence"] = r.confidence
            rels_out.append(item)

        clients_out = [
            {
                "client_id": c.client_id,
                "app_id": c.app_id,
                "asset_id": c.asset_id,
                "library": c.library,
                "client_name": c.client_name,
                "configured_base_url": sanitize_source_location(c.configured_base_url) if c.configured_base_url else None,
                "default_header_names": list(c.default_header_names),
                "default_content_type": c.default_content_type,
                "evidence_state": c.evidence_state.value if inc_prov else "redacted",
                "source_location": sanitize_source_location(c.source_location) if inc_src else None,
                "source_line": c.source_line if inc_src else None,
                "is_redacted": True,
            }
            for c in session.clients
        ]

        call_sites_out = [
            {
                "call_site_id": cs.call_site_id,
                "app_id": cs.app_id,
                "asset_id": cs.asset_id,
                "client_id": cs.client_id,
                "library": cs.library,
                "static_pattern": cs.static_pattern,
                "raw_expression_redacted": redact_excerpt(
                    cs.raw_expression_redacted, max_len=max_len, custom_sensitive=sens_p
                ),
                "referenced_endpoint": sanitize_source_location(cs.referenced_endpoint),
                "http_method": cs.http_method,
                "resolution_classification": cs.resolution_classification.value,
                "confidence": cs.confidence if inc_conf else None,
                "evidence_state": cs.evidence_state.value if inc_prov else None,
                "source_location": sanitize_source_location(cs.source_location) if inc_src else None,
                "source_line": cs.source_line if inc_src else None,
                "parameter_names": list(cs.parameter_names),
            }
            for cs in session.call_sites
        ]

        payload: dict[str, Any] = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "status": session.status,
            "summary": session.summary_counts,
            "applications": [a.model_dump(mode="json") for a in session.applications],
            "pages": [
                {
                    **p.model_dump(mode="json"),
                    "original_url": sanitize_source_location(p.original_url),
                    "normalized_url": sanitize_source_location(p.normalized_url),
                }
                for p in session.pages
            ],
            "assets": [
                {
                    **a.model_dump(mode="json"),
                    "original_url": sanitize_source_location(a.original_url),
                    "normalized_url": sanitize_source_location(a.normalized_url),
                }
                for a in session.assets
            ],
            "clients": clients_out,
            "call_sites": call_sites_out,
            "relationships": rels_out,
            "group_associations": [g.model_dump(mode="json") for g in session.group_associations],
            "parameter_flows": [pf.model_dump(mode="json") for pf in session.parameter_flows],
            "unmatched_orphans": [u.model_dump(mode="json") for u in session.unmatched_orphans],
            "warnings": session.warnings,
            "created_at": session.created_at.isoformat(),
        }
        if inc_hist:
            payload["snapshots"] = [s.model_dump(mode="json") for s in session.snapshots]
        if inc_graph:
            payload["graph_metrics"] = session.graph_metrics
        return json.dumps(payload, indent=2, default=str)

    @staticmethod
    def to_csv(session: AppCommSession) -> str:
        cfg = session.config
        inc_prov = cfg.include_provenance is not False
        inc_conf = cfg.include_confidence is not False
        buf = io.StringIO()
        writer = csv.writer(buf)
        headers = [
            "relationship_id",
            "app_id",
            "asset_id",
            "method",
            "endpoint_host",
            "endpoint_path",
            "endpoint_url",
            "api_group",
            "spec_operation_id",
            "classification",
            "protocol",
            "direction",
            "service_category",
            "relationship_state",
            "is_third_party",
        ]
        if inc_prov:
            headers.append("evidence_state")
        if inc_conf:
            headers.append("confidence")
        writer.writerow(headers)

        for r in session.relationships:
            row: List[Any] = [
                sanitize_csv_cell(r.relationship_id),
                sanitize_csv_cell(r.app_id),
                sanitize_csv_cell(r.asset_id or ""),
                sanitize_csv_cell(r.http_method),
                sanitize_csv_cell(r.endpoint_host),
                sanitize_csv_cell(r.endpoint_path),
                sanitize_csv_cell(sanitize_source_location(r.endpoint_url)),
                sanitize_csv_cell(r.api_group or ""),
                sanitize_csv_cell(r.spec_operation_id or ""),
                sanitize_csv_cell(r.classification.value),
                sanitize_csv_cell(r.protocol.value),
                sanitize_csv_cell(r.direction.value),
                sanitize_csv_cell(r.service_category.value),
                sanitize_csv_cell(r.relationship_state.value),
                str(bool(r.is_third_party)).lower(),
            ]
            if inc_prov:
                row.append(sanitize_csv_cell(r.evidence_state.value))
            if inc_conf:
                row.append(r.confidence)
            writer.writerow(row)
        return buf.getvalue()

    @staticmethod
    def to_markdown(session: AppCommSession) -> str:
        c = session.summary_counts
        cfg = session.config
        inc_prov = cfg.include_provenance is not False
        inc_conf = cfg.include_confidence is not False
        lines = [
            f"# ReconX Stage 37 — Application Communication Mapping Report ({session.target})",
            "",
            f"- **Session ID**: `{session.session_id}`",
            f"- **Profile**: `{session.profile}` | **Status**: `{session.status}`",
            f"- **Applications / Pages / Assets**: {c['total_applications']} / {c['total_pages']} / {c['total_assets']}",
            f"- **API Clients / Call Sites**: {c['total_clients']} / {c['total_call_sites']}",
            f"- **Mapped Relationships / Third-Party / Param Flows**: {c['total_relationships']} / {c['third_party_count']} / {c['parameter_flow_count']}",
            f"- **Unmatched Refs / Orphaned Backend Endpoints**: {c['unmatched_count']} / {c['orphaned_count']}",
            "",
            "## Application Communication Matrix (Redacted Passive Map)",
            "",
            "| App ID | Method | Endpoint | Host | Group | Spec Op | Classification | Category | Provenance | Conf |",
            "|---|---|---|---|---|---|---|---|---|---:|",
        ]
        for r in session.relationships[:500]:
            ev_s = r.evidence_state.value if inc_prov else "hidden"
            cf_s = f"{r.confidence:.2f}" if inc_conf else "-"
            lines.append(
                f"| `{r.app_id}` | `{r.http_method}` | `{r.endpoint_path}` | `{r.endpoint_host}` | "
                f"`{r.api_group or '-'}` | `{r.spec_operation_id or '-'}` | `{r.classification.value}` | "
                f"`{r.service_category.value}` | `{ev_s}` | {cf_s} |"
            )

        if session.group_associations:
            lines.extend([
                "",
                "## Application -> API Group Associations",
                "",
                "| App ID | API Group | Backend Host | Service Category | Endpoints | Relationships |",
                "|---|---|---|---|---:|---:|",
            ])
            for g in session.group_associations[:200]:
                lines.append(
                    f"| `{g.app_id}` | `{g.api_group_name}` | `{g.backend_host}` | `{g.service_category.value}` | "
                    f"{g.endpoint_count} | {g.relationship_count} |"
                )

        if session.unmatched_orphans:
            lines.extend([
                "",
                "## Unmatched References & Orphaned Backend Endpoints",
                "",
                "| Kind | Subject | Possible Explanation | Evidence State |",
                "|---|---|---|---|",
            ])
            for u in session.unmatched_orphans[:300]:
                lines.append(
                    f"| `{u.kind.value}` | `{sanitize_source_location(u.subject)}` | "
                    f"`{u.possible_explanation.value}` | `{u.evidence_state.value}` |"
                )

        return "\n".join(lines) + "\n"

    @staticmethod
    def to_html(session: AppCommSession) -> str:
        e = html.escape
        c = session.summary_counts
        cfg = session.config
        inc_prov = cfg.include_provenance is not False
        inc_conf = cfg.include_confidence is not False

        rel_rows: List[str] = []
        for r in session.relationships[:500]:
            rel_rows.append(
                "<tr>"
                f"<td><code>{e(r.app_id)}</code></td>"
                f"<td><strong>{e(r.http_method)}</strong></td>"
                f"<td><code>{e(r.endpoint_host)}{e(r.endpoint_path)}</code></td>"
                f"<td><code>{e(r.api_group or '-')}</code></td>"
                f"<td>{e(r.classification.value)}</td>"
                f"<td>{e(r.service_category.value)}</td>"
                f"<td>{'Third-Party' if r.is_third_party else 'First-Party'}</td>"
                f"<td>{e(r.evidence_state.value if inc_prov else 'redacted')}</td>"
                f"<td>{e(f'{r.confidence:.2f}' if inc_conf else '-')}</td>"
                "</tr>"
            )

        grp_rows: List[str] = []
        for g in session.group_associations[:200]:
            grp_rows.append(
                "<tr>"
                f"<td><code>{e(g.app_id)}</code></td>"
                f"<td><code>{e(g.api_group_name)}</code></td>"
                f"<td><code>{e(g.backend_host)}</code></td>"
                f"<td>{e(g.service_category.value)}</td>"
                f"<td>{g.endpoint_count}</td>"
                f"<td>{g.relationship_count}</td>"
                "</tr>"
            )

        uo_rows: List[str] = []
        for u in session.unmatched_orphans[:200]:
            uo_rows.append(
                "<tr>"
                f"<td>{e(u.kind.value)}</td>"
                f"<td><code>{e(sanitize_source_location(u.subject))}</code></td>"
                f"<td>{e(u.possible_explanation.value)}</td>"
                f"<td>{e(u.evidence_state.value)}</td>"
                "</tr>"
            )

        return (
            "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'/>"
            f"<title>ReconX Stage 37 Report - {e(session.target)}</title>"
            "<style>body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;padding:24px;}"
            "table{width:100%;border-collapse:collapse;margin:16px 0;}th,td{border:1px solid #334155;padding:7px;text-align:left;font-size:13px;}"
            "th{background:#1e293b;color:#38bdf8;}code{color:#a5f3fc;}</style></head><body>"
            f"<h1>ReconX Application Communication Map: {e(session.target)}</h1>"
            f"<p>Session: <code>{e(session.session_id)}</code> | Apps: {c['total_applications']} | "
            f"Assets: {c['total_assets']} | Relationships: {c['total_relationships']} | "
            f"Third-Party: {c['third_party_count']} | Unmatched: {c['unmatched_count']} | "
            f"Orphaned: {c['orphaned_count']}</p>"
            "<h2>Frontend &lt;-&gt; Backend Relationships (Passive Redacted Evidence)</h2><table><thead><tr>"
            "<th>App</th><th>Method</th><th>Host + Path</th><th>API Group</th><th>Classification</th>"
            "<th>Service Category</th><th>Scope</th><th>Provenance</th><th>Conf</th></tr></thead><tbody>"
            + "".join(rel_rows)
            + "</tbody></table><h2>Application -&gt; API Group Associations</h2><table><thead><tr>"
            "<th>App</th><th>API Group</th><th>Backend Host</th><th>Category</th><th>Endpoints</th><th>Relationships</th>"
            "</tr></thead><tbody>"
            + "".join(grp_rows)
            + "</tbody></table><h2>Unmatched References &amp; Orphaned Endpoints</h2><table><thead><tr>"
            "<th>Kind</th><th>Subject</th><th>Possible Explanation</th><th>Evidence State</th></tr></thead><tbody>"
            + "".join(uo_rows)
            + "</tbody></table></body></html>"
        )
