"""
ReconX Stage 44 — Secret-Redacted, XSS-Escaped, CSV Formula-Safe Report Exporter.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, Dict, List

from reconx.core.correlation.models import (
    CorrelationConflictRecord,
    CorrelationJobRecord,
    RelationshipRecord,
)
from reconx.core.correlation.security import csv_safe_cell, redact_secrets_from_text, scrub_payload_secrets


class CorrelationExporter:
    """Renders safe JSON, Markdown, HTML and CSV intelligence correlation reports."""

    @staticmethod
    def export(
        *,
        relationships: List[RelationshipRecord],
        conflicts: List[CorrelationConflictRecord],
        jobs: List[CorrelationJobRecord],
        metrics: Dict[str, Any],
        fmt: str = "json",
    ) -> str:
        fmt_l = fmt.strip().lower()
        if fmt_l == "csv":
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow([
                "relationship_id", "source", "source_type", "relationship_type", "target", "target_type",
                "epistemic_class", "confidence_score", "confidence_label", "independent_sources",
                "observations", "state", "historical_status", "has_conflicts", "ownership_implied", "rule_id", "explanation",
            ])
            for r in relationships:
                w.writerow([
                    csv_safe_cell(r.relationship_id),
                    csv_safe_cell(r.source_value),
                    csv_safe_cell(r.source_entity_type),
                    csv_safe_cell(r.relationship_type.value),
                    csv_safe_cell(r.target_value),
                    csv_safe_cell(r.target_entity_type),
                    csv_safe_cell(r.epistemic_class.value),
                    r.confidence_score,
                    csv_safe_cell(r.confidence_label.value),
                    r.independent_source_count,
                    r.observation_count,
                    csv_safe_cell(r.relationship_state.value),
                    csv_safe_cell(r.historical_status.value),
                    r.has_conflicts,
                    r.ownership_implied,
                    csv_safe_cell(r.rule_id),
                    csv_safe_cell(r.explanation),
                ])
            return buf.getvalue()

        if fmt_l in ("md", "markdown"):
            lines = [
                "# ReconX Stage 44 — Cross-Source Intelligence Correlation Report",
                "",
                "## Overview Metrics",
                f"- Canonical Entities Available: **{metrics.get('canonical_entities', 0)}**",
                f"- Total Relationships: **{metrics.get('total_relationships', len(relationships))}**",
                f"- Directly Observed: **{metrics.get('directly_observed', 0)}** | Inferred: **{metrics.get('inferred', 0)}**",
                f"- Corroborated (>=2 Independent Sources): **{metrics.get('corroborated', 0)}**",
                f"- Open Conflicts: **{metrics.get('open_conflicts', len(conflicts))}**",
                "",
                "## Relationships",
                "| Source | Type | Target | Epistemic | Confidence | Sources | State |",
                "|---|---|---|---|---:|---:|---|",
            ]
            for r in relationships[:300]:
                lines.append(
                    f"| `{redact_secrets_from_text(r.source_value)}` | `{r.relationship_type.value}` | `{redact_secrets_from_text(r.target_value)}` "
                    f"| {r.epistemic_class.value} | {r.confidence_score:.2f} ({r.confidence_label.value}) | {r.independent_source_count} | {r.relationship_state.value} |"
                )
            lines.extend(["", "## Conflicts", "| Conflict ID | Kind | Field | Sources | Resolution State |", "|---|---|---|---|---|"])
            for c in conflicts[:100]:
                lines.append(
                    f"| `{c.conflict_id}` | `{c.conflict_kind}` | `{redact_secrets_from_text(c.conflicting_field)}` "
                    f"| {', '.join(c.sources)} | {c.resolution_state.value} |"
                )
            return "\n".join(lines)

        if fmt_l == "html":
            rows = []
            for r in relationships[:300]:
                rows.append(
                    "<tr>"
                    f"<td><code>{html.escape(redact_secrets_from_text(r.source_value))}</code></td>"
                    f"<td>{html.escape(r.relationship_type.value)}</td>"
                    f"<td><code>{html.escape(redact_secrets_from_text(r.target_value))}</code></td>"
                    f"<td>{html.escape(r.epistemic_class.value)}</td>"
                    f"<td>{r.confidence_score:.2f} ({html.escape(r.confidence_label.value)})</td>"
                    f"<td>{r.independent_source_count}</td>"
                    f"<td>{html.escape(r.explanation)}</td>"
                    "</tr>"
                )
            return (
                "<!DOCTYPE html><html><head><meta charset='utf-8'><title>ReconX Stage 44 Correlation Report</title>"
                "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:20px}"
                "table{border-collapse:collapse;width:100%}th,td{border:1px solid #334155;padding:6px;font-size:12px;text-align:left}</style></head>"
                "<body><h1>ReconX Stage 44 — Cross-Source Intelligence Correlation</h1>"
                f"<p>Total Relationships: {len(relationships)} | Open Conflicts: {sum(1 for c in conflicts if c.resolution_state.value == 'open')}</p>"
                "<table><thead><tr><th>Source</th><th>Relationship</th><th>Target</th><th>Epistemic</th><th>Confidence</th><th>Ind Sources</th><th>Explanation</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></body></html>"
            )

        payload = {
            "metrics": scrub_payload_secrets(metrics),
            "relationships": [scrub_payload_secrets(r.model_dump(mode="json")) for r in relationships],
            "conflicts": [scrub_payload_secrets(c.model_dump(mode="json")) for c in conflicts],
            "jobs": [scrub_payload_secrets(j.model_dump(mode="json")) for j in jobs],
        }
        return json.dumps(payload, indent=2, default=str)
