"""
ReconX Stage 46 — Secret-Redacted Graph Exporter (JSON, CSV Nodes/Edges, GraphML XML, Markdown & HTML).
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import html
import io
import json
from typing import Any, Dict, List
import xml.etree.ElementTree as ET

from reconx.core.graph_explorer.models import GraphEdge, GraphNode
from reconx.core.graph_explorer.security import (
    MAX_EXPORT_RECORDS,
    csv_safe_cell,
    redact_secrets_from_text,
    scrub_payload_secrets,
)


class GraphExporter:
    """Exports bounded, provenance-preserving, secret-redacted graph representations."""

    @staticmethod
    def export(
        *,
        nodes: List[GraphNode],
        edges: List[GraphEdge],
        projection: str,
        workspace_id: str,
        target_scope: str,
        filters: Dict[str, Any],
        fmt: str = "json",
        max_records: int = 2500,
    ) -> str:
        cap = max(1, min(int(max_records), MAX_EXPORT_RECORDS))
        n_slice = nodes[:cap]
        e_slice = edges[:cap]
        fmt_l = fmt.strip().lower()
        exported_at = datetime.now(timezone.utc).isoformat()

        if fmt_l == "csv_nodes":
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow([
                "graph_id", "canonical_id", "entity_type", "category", "display_label",
                "target_scope", "confidence_score", "historical_state", "relationship_count", "sources",
            ])
            for n in n_slice:
                w.writerow([
                    csv_safe_cell(n.graph_id),
                    csv_safe_cell(n.canonical_id or ""),
                    csv_safe_cell(n.entity_type),
                    csv_safe_cell(n.category.value),
                    csv_safe_cell(n.display_label),
                    csv_safe_cell(n.target_scope),
                    n.confidence_score,
                    csv_safe_cell(n.historical_presence_state),
                    n.relationship_count,
                    csv_safe_cell(",".join(n.source_references)),
                ])
            return redact_secrets_from_text(buf.getvalue())

        if fmt_l in ("csv", "csv_edges"):
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow([
                "relationship_id", "source_id", "source_label", "relationship_type", "direction",
                "target_id", "target_label", "evidence_state", "confidence_score",
                "independent_sources", "has_conflicts", "sources", "explanation",
            ])
            for e in e_slice:
                w.writerow([
                    csv_safe_cell(e.relationship_id),
                    csv_safe_cell(e.source_id),
                    csv_safe_cell(e.source_label),
                    csv_safe_cell(e.relationship_type),
                    csv_safe_cell(e.direction),
                    csv_safe_cell(e.target_id),
                    csv_safe_cell(e.target_label),
                    csv_safe_cell(e.evidence_state.value),
                    e.confidence_score,
                    e.independent_source_count,
                    e.has_conflicts,
                    csv_safe_cell(",".join(e.source_provenance)),
                    csv_safe_cell(e.explanation),
                ])
            return redact_secrets_from_text(buf.getvalue())

        if fmt_l == "graphml":
            root = ET.Element(
                "graphml",
                xmlns="http://graphml.graphdrawing.org/xmlns",
            )
            for kid, kfor, kname, ktype in (
                ("k_label", "node", "label", "string"),
                ("k_etype", "node", "entity_type", "string"),
                ("k_conf", "node", "confidence", "double"),
                ("k_rtype", "edge", "relationship_type", "string"),
                ("k_estate", "edge", "evidence_state", "string"),
                ("k_econf", "edge", "confidence", "double"),
            ):
                ET.SubElement(root, "key", id=kid, **{"for": kfor, "attr.name": kname, "attr.type": ktype})

            graph_el = ET.SubElement(
                root,
                "graph",
                id=f"reconx_{workspace_id}_{projection}",
                edgedefault="directed",
            )
            for n in n_slice:
                nel = ET.SubElement(graph_el, "node", id=n.graph_id)
                d1 = ET.SubElement(nel, "data", key="k_label")
                d1.text = redact_secrets_from_text(n.display_label)
                d2 = ET.SubElement(nel, "data", key="k_etype")
                d2.text = n.entity_type
                d3 = ET.SubElement(nel, "data", key="k_conf")
                d3.text = str(n.confidence_score)

            for e in e_slice:
                eel = ET.SubElement(graph_el, "edge", id=e.relationship_id, source=e.source_id, target=e.target_id)
                d1 = ET.SubElement(eel, "data", key="k_rtype")
                d1.text = e.relationship_type
                d2 = ET.SubElement(eel, "data", key="k_estate")
                d2.text = e.evidence_state.value
                d3 = ET.SubElement(eel, "data", key="k_econf")
                d3.text = str(e.confidence_score)

            xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            return xml_bytes.decode("utf-8")

        if fmt_l in ("md", "markdown"):
            lines = [
                "# ReconX Stage 46 — Attack Surface Relationship Graph Report",
                "",
                f"- **Workspace:** `{workspace_id}` | **Target Scope:** `{target_scope}` | **Projection:** `{projection}`",
                f"- **Exported At:** `{exported_at}`",
                f"- **Nodes Exported:** `{len(n_slice)}` | **Edges Exported:** `{len(e_slice)}`",
                "",
                "## Relationships & Evidence Summary",
                "| Source | Relationship | Target | State | Badge | Conf | Sources |",
                "|---|---|---|---|---|---:|---|",
            ]
            for e in e_slice[:300]:
                lines.append(
                    f"| `{redact_secrets_from_text(e.source_label)}` | `{e.relationship_type}` | `{redact_secrets_from_text(e.target_label)}` "
                    f"| `{e.evidence_state.value}` | `{e.visual_badge}` | {e.confidence_score:.2f} | {', '.join(e.source_provenance)} |"
                )
            return "\n".join(lines)

        if fmt_l == "html":
            rows = [
                "<tr>"
                f"<td><code>{html.escape(redact_secrets_from_text(e.source_label))}</code></td>"
                f"<td>{html.escape(e.relationship_type)}</td>"
                f"<td><code>{html.escape(redact_secrets_from_text(e.target_label))}</code></td>"
                f"<td>{html.escape(e.evidence_state.value)} {html.escape(e.visual_badge)}</td>"
                f"<td>{e.confidence_score:.2f}</td>"
                f"<td>{html.escape(redact_secrets_from_text(e.explanation))}</td>"
                "</tr>"
                for e in e_slice[:300]
            ]
            return (
                "<!DOCTYPE html><html><head><meta charset='utf-8'>"
                "<title>ReconX Stage 46 Attack Surface Graph Report</title>"
                "<style>body{font-family:sans-serif;background:#0f172a;color:#e2e8f0;padding:20px}"
                "table{border-collapse:collapse;width:100%}th,td{border:1px solid #334155;padding:6px;font-size:12px;text-align:left}</style></head>"
                f"<body><h1>ReconX Stage 46 — Attack Surface Relationship Graph ({html.escape(projection)})</h1>"
                f"<p>Workspace: {html.escape(workspace_id)} | Scope: {html.escape(target_scope)} | Nodes: {len(n_slice)} | Edges: {len(e_slice)}</p>"
                "<table><thead><tr><th>Source</th><th>Relationship</th><th>Target</th><th>Evidence State</th><th>Conf</th><th>Explanation</th></tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></body></html>"
            )

        payload = {
            "metadata": {
                "workspace_id": workspace_id,
                "target_scope": target_scope,
                "projection": projection,
                "exported_at": exported_at,
                "filters": scrub_payload_secrets(filters),
                "nodes_count": len(n_slice),
                "edges_count": len(e_slice),
            },
            "nodes": [scrub_payload_secrets(n.model_dump(mode="json")) for n in n_slice],
            "edges": [scrub_payload_secrets(e.model_dump(mode="json")) for e in e_slice],
        }
        return redact_secrets_from_text(json.dumps(payload, indent=2, default=str))
