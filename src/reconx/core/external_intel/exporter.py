"""
ReconX Stage 40 — Secret-Free Multi-Format External Intelligence Exporter (JSON, Markdown, HTML, CSV).
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, List

from reconx.core.external_intel.models import ExternalIntelSession
from reconx.core.external_intel.security import redact_secrets_from_text, sanitize_csv_cell


class ExternalIntelExporter:
    """Renders Stage 40 sessions strictly without credentials, secret tokens, XSS, or CSV formulas."""

    @staticmethod
    def export(session: ExternalIntelSession, fmt: str = "json") -> str:
        f = (fmt or "json").strip().lower()
        if f == "json":
            return ExternalIntelExporter.to_json(session)
        if f in ("md", "markdown"):
            return ExternalIntelExporter.to_markdown(session)
        if f == "html":
            return ExternalIntelExporter.to_html(session)
        if f == "csv":
            return ExternalIntelExporter.to_csv(session)
        raise ValueError(f"Unsupported format '{fmt}'. Choose from json, markdown, html, csv.")

    @staticmethod
    def to_json(session: ExternalIntelSession) -> str:
        cfg = session.config
        res_out: List[dict[str, Any]] = []
        for r in session.results:
            item: dict[str, Any] = {
                "result_id": r.result_id,
                "provider_id": r.provider_id,
                "provider_name": r.provider_name if cfg.include_provider_metadata is not False else None,
                "api_version": r.api_version,
                "query_type": r.query_type.value,
                "query_identifier": r.query_identifier,
                "data_category": r.data_category.value,
                "normalized_entity": r.normalized_entity,
                "attributes": r.attributes,
                "limitations": r.limitations,
            }
            if cfg.include_confidence is not False:
                item["provider_confidence_raw"] = r.provider_confidence_raw
                item["provider_confidence_semantics"] = r.provider_confidence_semantics
            if cfg.include_cache_status is not False:
                item["cache_status"] = r.cache_status
            res_out.append(item)

        payload: dict[str, Any] = {
            "session_id": session.session_id,
            "target": session.target,
            "profile": session.profile,
            "dry_run": session.dry_run,
            "summary": session.summary_counts,
            "results": res_out,
            "correlations": [c.model_dump(mode="json") for c in session.correlations],
            "disclosures": [d.model_dump(mode="json") for d in session.disclosures],
            "credentials_exported": False,
            "is_redacted": True,
        }
        if cfg.include_provenance is not False:
            payload["evidence"] = [e.model_dump(mode="json") for e in session.evidence]
        if cfg.include_conflicts is not False:
            payload["conflicts"] = [cf.model_dump(mode="json") for cf in session.conflicts]
        if cfg.include_errors is not False:
            payload["executions"] = [ex.model_dump(mode="json") for ex in session.executions]
        raw = json.dumps(payload, indent=2, default=str)
        return redact_secrets_from_text(raw)

    @staticmethod
    def to_markdown(session: ExternalIntelSession) -> str:
        sc = session.summary_counts
        lines = [
            f"# ReconX Stage 40 External Intelligence Report — `{session.target}`",
            f"- **Session ID:** `{session.session_id}` | **Profile:** `{session.profile}` | **Dry-Run:** `{session.dry_run}`",
            f"- **Totals:** {sc['total_results']} results across {sc['providers_queried']} providers ({sc['cache_hits']} cache hits, {sc['conflicts_count']} conflicts)",
            "",
            "| Provider | Category | Query | Normalized Entity | Cache | Confidence Semantics |",
            "|---|---|---|---|---|---|",
        ]
        for r in session.results:
            lines.append(
                f"| {r.provider_name} | {r.data_category.value} | {r.query_type.value} | `{r.normalized_entity}` | {r.cache_status} | {r.provider_confidence_raw or '-'} |"
            )
        if session.conflicts and session.config.include_conflicts is not False:
            lines += ["", "## Conflicts Preserved", ""]
            for cf in session.conflicts:
                lines.append(f"- **{cf.conflict_kind.value}** (`{cf.entity_key}`): {cf.detail_a} vs {cf.detail_b}")
        return redact_secrets_from_text("\n".join(lines))

    @staticmethod
    def to_html(session: ExternalIntelSession) -> str:
        e = html.escape
        rows = "".join(
            f"<tr><td>{e(r.provider_name)}</td><td>{e(r.data_category.value)}</td><td>{e(r.query_type.value)}</td>"
            f"<td><code>{e(r.normalized_entity)}</code></td><td>{e(r.cache_status)}</td><td>{e(str(r.provider_confidence_raw or '-'))}</td></tr>"
            for r in session.results
        )
        doc = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<title>ReconX Stage 40 Report — {e(session.target)}</title></head><body>"
            f"<h1>ReconX External Intelligence — {e(session.target)}</h1>"
            f"<p>Session: <code>{e(session.session_id)}</code> | Credentials exported: <b>NONE</b></p>"
            "<table><thead><tr><th>Provider</th><th>Category</th><th>Query</th><th>Entity</th><th>Cache</th><th>Confidence</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></body></html>"
        )
        return redact_secrets_from_text(doc)

    @staticmethod
    def to_csv(session: ExternalIntelSession) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["result_id", "provider_id", "provider_name", "category", "query_type", "normalized_entity", "cache_status", "confidence_raw", "attributes"])
        for r in session.results:
            writer.writerow(
                [
                    sanitize_csv_cell(r.result_id),
                    sanitize_csv_cell(r.provider_id),
                    sanitize_csv_cell(r.provider_name),
                    sanitize_csv_cell(r.data_category.value),
                    sanitize_csv_cell(r.query_type.value),
                    sanitize_csv_cell(r.normalized_entity),
                    sanitize_csv_cell(r.cache_status),
                    sanitize_csv_cell(r.provider_confidence_raw or ""),
                    sanitize_csv_cell(redact_secrets_from_text(json.dumps(r.attributes, default=str))),
                ]
            )
        return redact_secrets_from_text(buf.getvalue())
