"""
ReconX Stage 42 — Safe Multi-Format Tool Health Exporter (JSON, Markdown, Escaped HTML & CSV).
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import List

from reconx.core.tool_health.models import (
    CompatibilityState,
    ToolHealthSession,
    ToolHealthState,
    ToolHealthSummaryRecord,
    UpdateAvailabilityState,
)
from reconx.core.tool_health.security import redact_secrets_from_text, sanitize_csv_cell


def _filter_tools(session: ToolHealthSession, report_kind: str = "inventory") -> List[ToolHealthSummaryRecord]:
    rk = (report_kind or "inventory").strip().lower()
    tools = list(session.tools)
    if rk == "installed":
        return [t for t in tools if t.selected_executable_path and t.overall_health != ToolHealthState.MISSING]
    if rk == "missing":
        return [t for t in tools if t.overall_health == ToolHealthState.MISSING]
    if rk == "versions":
        return [t for t in tools if t.detected_version]
    if rk in ("tool_compatibility", "adapter_compatibility", "incompatible"):
        return [t for t in tools if t.compatibility_state in (CompatibilityState.INCOMPATIBLE, CompatibilityState.UNSUPPORTED, CompatibilityState.PARTIALLY_COMPATIBLE)]
    if rk == "updates":
        return [t for t in tools if t.update_state in (UpdateAvailabilityState.UPDATE_AVAILABLE, UpdateAvailabilityState.MAJOR_UPDATE_AVAILABLE, UpdateAvailabilityState.UNSUPPORTED_RELEASE)]
    if rk == "unsupported":
        return [t for t in tools if t.overall_health in (ToolHealthState.UNSUPPORTED_VERSION, ToolHealthState.INCOMPATIBLE_VERSION, ToolHealthState.DISABLED_BY_POLICY)]
    if rk == "providers":
        return [t for t in tools if t.tool_type.value == "external_provider"]
    return tools


class ToolHealthExporter:
    """Renders sanitized, redacted reports across all Stage 42 slices."""

    @classmethod
    def export(cls, session: ToolHealthSession, fmt: str = "json", *, report_kind: str = "inventory") -> str:
        f = (fmt or "json").strip().lower()
        if f in ("md", "markdown"):
            return cls.to_markdown(session, report_kind=report_kind)
        if f in ("html", "htm"):
            return cls.to_html(session, report_kind=report_kind)
        if f == "csv":
            return cls.to_csv(session, report_kind=report_kind)
        return cls.to_json(session, report_kind=report_kind)

    @staticmethod
    def to_json(session: ToolHealthSession, *, report_kind: str = "inventory") -> str:
        rows = _filter_tools(session, report_kind)
        payload = {
            "session_id": session.session_id,
            "profile": session.profile,
            "report_kind": report_kind,
            "policy_notice": "Stage 42 Diagnostic & Update Guidance Only — Zero automatic installation/upgrades.",
            "metrics": session.metrics,
            "tools": [t.model_dump(mode="json") for t in rows],
            "dependencies": [d.model_dump(mode="json") for d in session.dependencies] if report_kind in ("inventory", "dependencies") else [],
            "providers": [p.model_dump(mode="json") for p in session.providers] if report_kind in ("inventory", "providers") else [],
            "updates": [u.model_dump(mode="json") for u in session.updates] if report_kind in ("inventory", "updates") else [],
            "changes": [c.model_dump(mode="json") for c in session.changes] if report_kind in ("inventory", "history") else [],
            "evidence": [e.model_dump(mode="json") for e in session.evidence] if report_kind in ("inventory", "evidence") else [],
            "warnings": session.warnings,
        }
        return redact_secrets_from_text(json.dumps(payload, indent=2, default=str))

    @staticmethod
    def to_markdown(session: ToolHealthSession, *, report_kind: str = "inventory") -> str:
        rows = _filter_tools(session, report_kind)
        lines = [
            f"# ReconX Stage 42 Tool Health & Intelligence Report ({report_kind})",
            f"- **Session:** `{session.session_id}` | **Profile:** `{session.profile}` | **Records:** {len(rows)}",
            "- **Policy:** Diagnostics & manual update guidance only — no automatic updates performed.",
            "",
            "| Tool | Category | Health | Compat | Version | Latest | Path / Endpoint | Remediation |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for t in rows:
            lines.append(
                f"| {t.display_name} (`{t.tool_id}`) | {t.category.value} | **{t.overall_health.value}** | "
                f"{t.compatibility_state.value} | `{t.detected_version or '-'}` | `{t.latest_known_version or '-'}` | "
                f"`{t.selected_executable_path or '-'}` | {t.remediation_guidance or '-'} |"
            )
        return redact_secrets_from_text("\n".join(lines))

    @staticmethod
    def to_html(session: ToolHealthSession, *, report_kind: str = "inventory") -> str:
        rows = _filter_tools(session, report_kind)
        e = html.escape
        tr_rows = "\n".join(
            f"<tr><td>{e(t.display_name)}</td><td>{e(t.vendor)}</td><td>{e(t.category.value)}</td><td><strong>{e(t.overall_health.value)}</strong></td>"
            f"<td>{e(t.compatibility_state.value)}</td><td><code>{e(t.detected_version or '-')}</code></td>"
            f"<td><code>{e(t.selected_executable_path or '-')}</code></td><td>{e(t.explanation)}</td></tr>"
            for t in rows
        )
        doc = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<title>ReconX Stage 42 Report — {e(report_kind)}</title>"
            "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}"
            "table{width:100%;border-collapse:collapse}th,td{border:1px solid #334155;padding:6px 8px;text-align:left;font-size:12px}</style>"
            "</head><body>"
            f"<h1>ReconX Tool Health Report ({e(report_kind)})</h1>"
            f"<p>Session: {e(session.session_id)} | Policy: Diagnostics &amp; Manual Guidance Only</p>"
            "<table><thead><tr><th>Tool</th><th>Vendor</th><th>Category</th><th>Health</th><th>Compatibility</th><th>Version</th><th>Executable Path</th><th>Explanation</th></tr></thead>"
            f"<tbody>{tr_rows}</tbody></table></body></html>"
        )
        return redact_secrets_from_text(doc)

    @staticmethod
    def to_csv(session: ToolHealthSession, *, report_kind: str = "inventory") -> str:
        rows = _filter_tools(session, report_kind)
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["tool_id", "display_name", "category", "health", "readiness", "compatibility", "version", "latest", "path", "explanation"])
        for t in rows:
            w.writerow([
                sanitize_csv_cell(t.tool_id),
                sanitize_csv_cell(t.display_name),
                sanitize_csv_cell(t.category.value),
                sanitize_csv_cell(t.overall_health.value),
                sanitize_csv_cell(t.execution_readiness),
                sanitize_csv_cell(t.compatibility_state.value),
                sanitize_csv_cell(t.detected_version or ""),
                sanitize_csv_cell(t.latest_known_version or ""),
                sanitize_csv_cell(t.selected_executable_path or ""),
                sanitize_csv_cell(t.explanation),
            ])
        return redact_secrets_from_text(buf.getvalue())
