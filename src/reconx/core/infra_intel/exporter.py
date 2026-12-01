"""
ReconX Stage 39 — Redacted Multi-Format Infrastructure Exporter (JSON, Markdown, HTML, CSV).
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, List

from reconx.core.infra_intel.models import InfraIntelSession
from reconx.core.infra_intel.security import redact_excerpt, sanitize_csv_cell, sanitize_source_location


class InfraExporter:
    """Exports Stage 39 WAF/CDN/Proxy/Hosting intelligence cleanly across 4 formats."""

    @staticmethod
    def export(session: InfraIntelSession, fmt: str = "json") -> str:
        f = (fmt or "json").strip().lower()
        if f == "json":
            return InfraExporter.to_json(session)
        if f in ("md", "markdown"):
            return InfraExporter.to_markdown(session)
        if f == "html":
            return InfraExporter.to_html(session)
        if f == "csv":
            return InfraExporter.to_csv(session)
        raise ValueError(f"Unsupported export format '{fmt}'. Choose from: json, markdown, html, csv.")

    @staticmethod
    def to_json(session: InfraIntelSession) -> str:
        cfg = session.config
        inc_ev = cfg.include_evidence is not False
        inc_conf = cfg.include_confidence is not False
        inc_prov = cfg.include_provenance is not False

        cls_out: List[dict[str, Any]] = []
        for c in session.classifications:
            item: dict[str, Any] = {
                "classification_id": c.classification_id,
                "domain": c.domain,
                "application": sanitize_source_location(c.application or ""),
                "provider_id": c.provider_id,
                "provider_name": c.provider_name,
                "product_name": c.product_name,
                "infra_role": c.infra_role.value,
                "waf_state": c.waf_state.value,
                "proxy_state": c.proxy_state.value,
                "origin_edge_state": c.origin_edge_state.value,
                "observed_ips": list(c.observed_ips),
                "observed_asns": list(c.observed_asns),
                "cname_chain": list(c.cname_chain),
                "has_conflict": c.has_conflict,
                "is_shared_infra": c.is_shared_infra,
                "is_false_positive": c.is_false_positive,
                "limitations_note": c.limitations_note,
                "is_redacted": True,
            }
            if inc_conf:
                item["confidence"] = c.confidence
                item["confidence_band"] = c.confidence_band.value
                item["confidence_explanation"] = c.confidence_explanation
            if inc_prov:
                item["evidence_sources"] = list(c.evidence_sources)
                item["matching_rules"] = list(c.matching_rules)
                item["rule_version"] = c.rule_version
            if inc_ev:
                item["evidence_records"] = [
                    {
                        **e.model_dump(mode="json"),
                        "source_location": sanitize_source_location(e.source_location),
                        "matched_pattern": redact_excerpt(e.matched_pattern),
                        "raw_excerpt_redacted": redact_excerpt(e.raw_excerpt_redacted) if e.raw_excerpt_redacted else None,
                    }
                    for e in c.evidence_records
                ]
            cls_out.append(item)

        payload: dict[str, Any] = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "ruleset_version": session.ruleset_version,
            "summary": session.summary_counts,
            "classifications": cls_out,
            "dns_chains": [d.model_dump(mode="json") for d in session.dns_chains],
            "asn_ip_records": [a.model_dump(mode="json") for a in session.asn_ip_records],
            "tls_correlations": [t.model_dump(mode="json") for t in session.tls_correlations],
            "is_redacted": True,
        }
        if cfg.include_conflicts is not False:
            payload["conflicts"] = [cf.model_dump(mode="json") for cf in session.conflicts]
        if cfg.include_graph is not False:
            payload["graph_metrics"] = session.graph_metrics
        return json.dumps(payload, indent=2, default=str)

    @staticmethod
    def to_markdown(session: InfraIntelSession) -> str:
        c = session.summary_counts
        lines = [
            f"# ReconX Stage 39 Infrastructure Intelligence — `{session.target}`",
            "",
            f"- **Session ID:** `{session.session_id}` | **Profile:** `{session.profile}` | **Ruleset:** `v{session.ruleset_version}`",
            f"- **Summary:** {c['total_classifications']} classifications (CDN={c['cdn_count']}, WAF={c['waf_count']}, Proxy={c['proxy_count']}, Hosting/Cloud={c['hosting_count']}, LB={c['lb_count']}, Conflicts={c['conflict_count']})",
            "",
            "## Infrastructure Inventory",
            "",
            "| Domain | Provider | Role | WAF State | Origin/Edge | Band | Conf | Evidence |",
            "|---|---|---|---|---|---|---:|---|",
        ]
        for x in session.classifications:
            if x.is_false_positive:
                continue
            lines.append(
                f"| `{x.domain}` | {redact_excerpt(x.provider_name)} | `{x.infra_role.value}` | `{x.waf_state.value}` | `{x.origin_edge_state.value}` | `{x.confidence_band.value}` | {x.confidence:.2f} | {', '.join(x.evidence_sources[:3])} |"
            )
        return "\n".join(lines)

    @staticmethod
    def to_html(session: InfraIntelSession) -> str:
        rows_html: List[str] = []
        for x in session.classifications:
            if x.is_false_positive:
                continue
            rows_html.append(
                "<tr>"
                f"<td>{html.escape(x.domain)}</td>"
                f"<td>{html.escape(x.provider_name)}</td>"
                f"<td>{html.escape(x.infra_role.value)}</td>"
                f"<td>{html.escape(x.waf_state.value)}</td>"
                f"<td>{html.escape(x.origin_edge_state.value)}</td>"
                f"<td>{html.escape(x.confidence_band.value)} ({x.confidence:.2f})</td>"
                f"<td>{html.escape(', '.join(x.evidence_sources[:3]))}</td>"
                "</tr>"
            )
        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<title>ReconX Stage 39 Infrastructure — {html.escape(session.target)}</title>"
            "<style>body{font-family:sans-serif;margin:20px}table{border-collapse:collapse;width:100%}"
            "th,td{border:1px solid #ccc;padding:6px 10px;text-align:left}th{background:#0f172a;color:#fff}</style></head><body>"
            f"<h1>ReconX Stage 39 Infrastructure Intelligence: {html.escape(session.target)}</h1>"
            f"<p>Session: <code>{html.escape(session.session_id)}</code> | Profile: <code>{html.escape(session.profile)}</code> | Redacted: Yes</p>"
            "<table><thead><tr><th>Domain</th><th>Provider</th><th>Role</th><th>WAF State</th><th>Origin / Edge</th><th>Confidence</th><th>Evidence</th></tr></thead>"
            f"<tbody>{''.join(rows_html)}</tbody></table></body></html>"
        )

    @staticmethod
    def to_csv(session: InfraIntelSession) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "classification_id",
                "domain",
                "provider_name",
                "product_name",
                "infra_role",
                "waf_state",
                "origin_edge_state",
                "confidence",
                "confidence_band",
                "observed_ips",
                "observed_asns",
                "cname_chain",
                "evidence_sources",
                "limitations_note",
            ]
        )
        for x in session.classifications:
            if x.is_false_positive:
                continue
            writer.writerow(
                [
                    sanitize_csv_cell(x.classification_id),
                    sanitize_csv_cell(x.domain),
                    sanitize_csv_cell(redact_excerpt(x.provider_name)),
                    sanitize_csv_cell(redact_excerpt(x.product_name or "")),
                    sanitize_csv_cell(x.infra_role.value),
                    sanitize_csv_cell(x.waf_state.value),
                    sanitize_csv_cell(x.origin_edge_state.value),
                    f"{x.confidence:.3f}",
                    sanitize_csv_cell(x.confidence_band.value),
                    sanitize_csv_cell("; ".join(x.observed_ips)),
                    sanitize_csv_cell("; ".join(str(a) for a in x.observed_asns)),
                    sanitize_csv_cell("; ".join(x.cname_chain)),
                    sanitize_csv_cell("; ".join(x.evidence_sources)),
                    sanitize_csv_cell(redact_excerpt(x.limitations_note)),
                ]
            )
        return buf.getvalue()
