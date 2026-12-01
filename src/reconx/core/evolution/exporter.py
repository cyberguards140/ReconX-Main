"""
ReconX Stage 45 — Secret-Redacted, XSS-Escaped, CSV Formula-Safe Historical Export Engine.
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, Dict, List

from reconx.core.evolution.models import ChangeEventRecord, ComparisonResultRecord, SnapshotRecord
from reconx.core.evolution.security import csv_safe_cell, redact_secrets_from_text, scrub_payload_secrets


class EvolutionExporter:
    """Exports historical snapshots, diffs, and entity timelines safely."""

    @staticmethod
    def export(
        *,
        snapshots: List[SnapshotRecord],
        comparisons: List[ComparisonResultRecord],
        changes: List[ChangeEventRecord],
        metrics: Dict[str, Any],
        fmt: str = "json",
    ) -> str:
        fmt_l = fmt.strip().lower()
        if fmt_l == "csv":
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow([
                "change_id", "comparison_id", "entity_type", "entity_value", "change_family", "change_type",
                "priority_class", "before_value", "after_value", "confidence_score", "status", "explanation",
            ])
            for ch in changes:
                w.writerow([
                    csv_safe_cell(ch.change_id),
                    csv_safe_cell(ch.comparison_id or ""),
                    csv_safe_cell(ch.entity_type),
                    csv_safe_cell(ch.entity_value),
                    csv_safe_cell(ch.change_family.value),
                    csv_safe_cell(ch.change_type.value),
                    csv_safe_cell(ch.priority_class.value),
                    csv_safe_cell(ch.before_value or ""),
                    csv_safe_cell(ch.after_value or ""),
                    ch.confidence_score,
                    csv_safe_cell(ch.assessment_status),
                    csv_safe_cell(ch.assessment_explanation),
                ])
            return buf.getvalue()

        if fmt_l in ("md", "markdown"):
            lines = [
                "# ReconX Stage 45 — Historical Asset Comparison & Evolution Report",
                "",
                "## Overview Metrics",
                f"- Available Snapshots: **{metrics.get('total_snapshots', len(snapshots))}** (Complete: **{metrics.get('complete_snapshots', 0)}**, Partial: **{metrics.get('partial_snapshots', 0)}**)",
                f"- Recorded Change Events: **{metrics.get('total_changes', len(changes))}**",
                f"- Reappeared Assets: **{metrics.get('reappeared_assets', 0)}** | Not Observed Latest: **{metrics.get('no_longer_observed_assets', 0)}**",
                "",
                "## Comparisons",
                "| Comparison ID | Baseline | Current | Compatibility | Total Changes | Summary |",
                "|---|---|---|---|---:|---|",
            ]
            for cp in comparisons[:50]:
                lines.append(
                    f"| `{cp.comparison_id}` | `{cp.baseline_snapshot_id}` | `{cp.current_snapshot_id}` | `{cp.compatibility_status}` | {cp.total_changes} | {redact_secrets_from_text(cp.summary)} |"
                )
            lines.extend(["", "## Change Events", "| Change ID | Entity | Change Type | Priority | Before | After | Explanation |", "|---|---|---|---|---|---|---|"])
            for ch in changes[:300]:
                lines.append(
                    f"| `{ch.change_id}` | `{redact_secrets_from_text(ch.entity_value)}` | `{ch.change_type.value}` | `{ch.priority_class.value}` "
                    f"| `{redact_secrets_from_text(ch.before_value or '-')}` | `{redact_secrets_from_text(ch.after_value or '-')}` | {redact_secrets_from_text(ch.assessment_explanation)} |"
                )
            return "\n".join(lines)

        if fmt_l == "html":
            rows = []
            for ch in changes[:300]:
                rows.append(
                    "<tr>"
                    f"<td><code>{html.escape(redact_secrets_from_text(ch.entity_value))}</code></td>"
                    f"<td>{html.escape(ch.change_type.value)}</td>"
                    f"<td>{html.escape(ch.priority_class.value)}</td>"
                    f"<td><code>{html.escape(redact_secrets_from_text(ch.before_value or '-'))}</code></td>"
                    f"<td><code>{html.escape(redact_secrets_from_text(ch.after_value or '-'))}</code></td>"
                    f"<td>{html.escape(redact_secrets_from_text(ch.assessment_explanation))}</td>"
                    "</tr>"
                )
            return (
                "<!DOCTYPE html><html><head><meta charset='utf-8'><title>ReconX Stage 45 Historical Comparison</title>"
                "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:20px}"
                "table{border-collapse:collapse;width:100%}th,td{border:1px solid #334155;padding:6px;font-size:12px;text-align:left}</style></head>"
                "<body><h1>ReconX Stage 45 — Attack Surface Evolution Report</h1>"
                f"<p>Snapshots: {len(snapshots)} | Comparisons: {len(comparisons)} | Changes: {len(changes)}</p>"
                "<table><thead><tr><th>Entity</th><th>Change Type</th><th>Priority</th><th>Before</th><th>After</th><th>Explanation</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></body></html>"
            )

        payload = {
            "metrics": scrub_payload_secrets(metrics),
            "snapshots": [scrub_payload_secrets(s.model_dump(mode="json")) for s in snapshots],
            "comparisons": [scrub_payload_secrets(c.model_dump(mode="json")) for c in comparisons],
            "changes": [scrub_payload_secrets(ch.model_dump(mode="json")) for ch in changes],
        }
        return json.dumps(payload, indent=2, default=str)
