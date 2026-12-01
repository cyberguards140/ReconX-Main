"""
ReconX Stage 43 — Secret-Redacted Multi-Format Deduplication Exporter (JSON, MD, HTML, CSV).
"""

from __future__ import annotations

import csv
import html
import io
import json
from typing import Any, Dict, List

from reconx.core.deduplication.models import (
    CanonicalEntityRecord,
    DuplicateCandidateRecord,
    IdentityConflictRecord,
    ReconciliationJobRecord,
)
from reconx.core.deduplication.security import redact_secrets_from_text, sanitize_csv_cell


class DedupExporter:
    """Produces sanitized, XSS-safe & formula-safe deduplication & reconciliation reports."""

    @classmethod
    def export(
        cls,
        *,
        entities: List[CanonicalEntityRecord],
        candidates: List[DuplicateCandidateRecord] | None = None,
        conflicts: List[IdentityConflictRecord] | None = None,
        jobs: List[ReconciliationJobRecord] | None = None,
        metrics: Dict[str, Any] | None = None,
        fmt: str = "json",
    ) -> str:
        f = (fmt or "json").strip().lower()
        cands = candidates or []
        confs = conflicts or []
        jlist = jobs or []
        if f in ("md", "markdown"):
            return cls.to_markdown(entities, cands, confs, jlist, metrics or {})
        if f in ("html", "htm"):
            return cls.to_html(entities, cands, confs, jlist, metrics or {})
        if f == "csv":
            return cls.to_csv(entities)
        return cls.to_json(entities, cands, confs, jlist, metrics or {})

    @staticmethod
    def to_json(
        entities: List[CanonicalEntityRecord],
        candidates: List[DuplicateCandidateRecord],
        conflicts: List[IdentityConflictRecord],
        jobs: List[ReconciliationJobRecord],
        metrics: Dict[str, Any],
    ) -> str:
        payload = {
            "stage": "Stage 43 Universal Deduplication Engine",
            "policy_notice": "Non-destructive identity resolution: immutable raw observations & provenance preserved.",
            "metrics": metrics,
            "entities": [e.model_dump(mode="json") for e in entities],
            "duplicate_candidates": [c.model_dump(mode="json") for c in candidates],
            "conflicts": [cf.model_dump(mode="json") for cf in conflicts],
            "reconciliation_jobs": [j.model_dump(mode="json") for j in jobs],
        }
        return redact_secrets_from_text(json.dumps(payload, indent=2, default=str))

    @staticmethod
    def to_markdown(
        entities: List[CanonicalEntityRecord],
        candidates: List[DuplicateCandidateRecord],
        conflicts: List[IdentityConflictRecord],
        jobs: List[ReconciliationJobRecord],
        metrics: Dict[str, Any],
    ) -> str:
        lines = [
            "# ReconX Stage 43 Deduplication & Identity Report",
            f"- **Canonical Entities:** {len(entities)} | **Candidates:** {len(candidates)} | **Conflicts:** {len(conflicts)} | **Jobs:** {len(jobs)}",
            "",
            "| Canonical ID | Type | Canonical Value | Sources | Observations | Evidence | Agreement | Conflicts |",
            "|---|---|---|---:|---:|---:|---|---:|",
        ]
        for e in entities:
            lines.append(
                f"| `{e.canonical_id}` | {e.entity_type.value} | `{e.canonical_value}` | "
                f"{e.distinct_source_count} | {e.observation_count} | {e.evidence_count} | "
                f"{e.agreement_state.value} | {e.has_conflicts} |"
            )
        return redact_secrets_from_text("\n".join(lines))

    @staticmethod
    def to_html(
        entities: List[CanonicalEntityRecord],
        candidates: List[DuplicateCandidateRecord],
        conflicts: List[IdentityConflictRecord],
        jobs: List[ReconciliationJobRecord],
        metrics: Dict[str, Any],
    ) -> str:
        esc = html.escape
        rows = "\n".join(
            f"<tr><td><code>{esc(e.canonical_id)}</code></td><td>{esc(e.entity_type.value)}</td>"
            f"<td>{esc(e.canonical_value)}</td><td>{esc(e.display_value)}</td><td>{e.distinct_source_count}</td>"
            f"<td>{e.observation_count}</td><td>{esc(e.agreement_state.value)}</td></tr>"
            for e in entities
        )
        doc = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<title>ReconX Stage 43 Deduplication Report</title>"
            "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:24px}"
            "table{width:100%;border-collapse:collapse}th,td{border:1px solid #334155;padding:6px 8px;text-align:left;font-size:12px}</style>"
            "</head><body>"
            "<h1>ReconX Universal Deduplication &amp; Identity Report</h1>"
            f"<p>Entities: {len(entities)} | Candidates: {len(candidates)} | Conflicts: {len(conflicts)}</p>"
            "<table><thead><tr><th>Canonical ID</th><th>Type</th><th>Value</th><th>Display</th><th>Sources</th><th>Observations</th><th>Agreement</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></body></html>"
        )
        return redact_secrets_from_text(doc)

    @staticmethod
    def to_csv(entities: List[CanonicalEntityRecord]) -> str:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["canonical_id", "workspace_id", "entity_type", "canonical_value", "display_value", "distinct_source_count", "observation_count", "evidence_count", "identity_confidence", "agreement_state", "has_conflicts", "status"])
        for e in entities:
            w.writerow([
                sanitize_csv_cell(e.canonical_id),
                sanitize_csv_cell(e.workspace_id),
                sanitize_csv_cell(e.entity_type.value),
                sanitize_csv_cell(e.canonical_value),
                sanitize_csv_cell(e.display_value),
                e.distinct_source_count,
                e.observation_count,
                e.evidence_count,
                e.identity_confidence,
                sanitize_csv_cell(e.agreement_state.value),
                e.has_conflicts,
                sanitize_csv_cell(e.status),
            ])
        return redact_secrets_from_text(buf.getvalue())
