"""
ReconX Stage 47 — Redacted Repository & Metadata Report Exporter (JSON, Markdown, CSV, Escaped HTML).
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict

from reconx.core.repo_intel.security import SecretSafeRedactor, safe_html, sanitize_csv_cell


class RepoIntelExporter:
    """Exports strictly secret-redacted repository intelligence reports."""

    @staticmethod
    def to_json(report: Dict[str, Any]) -> str:
        scrubbed = SecretSafeRedactor.scrub_dict(report)
        return json.dumps(scrubbed, indent=2, default=str)

    @staticmethod
    def to_csv(report: Dict[str, Any]) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "record_kind",
            "id",
            "platform_or_ecosystem",
            "name_or_url",
            "classification_or_state",
            "confidence_or_version",
            "detail_redacted",
        ])
        for r in report.get("repositories", []) or []:
            writer.writerow([
                "repository",
                sanitize_csv_cell(r.get("repo_id")),
                sanitize_csv_cell(r.get("platform")),
                sanitize_csv_cell(r.get("canonical_url")),
                sanitize_csv_cell(r.get("visibility")),
                sanitize_csv_cell(r.get("confidence_score")),
                sanitize_csv_cell(r.get("description") or r.get("license_spdx") or ""),
            ])
        for d in report.get("dependencies", []) or []:
            writer.writerow([
                "dependency",
                sanitize_csv_cell(d.get("dep_id")),
                sanitize_csv_cell(d.get("ecosystem")),
                sanitize_csv_cell(d.get("package_name")),
                sanitize_csv_cell(d.get("dependency_state")),
                sanitize_csv_cell(d.get("resolved_version") or d.get("version_constraint")),
                sanitize_csv_cell(d.get("registry_url") or ""),
            ])
        for e in report.get("exposures", []) or []:
            writer.writerow([
                "exposure",
                sanitize_csv_cell(e.get("exp_id")),
                sanitize_csv_cell(e.get("artifact_type")),
                sanitize_csv_cell(e.get("source_location")),
                sanitize_csv_cell(e.get("exposure_classification")),
                sanitize_csv_cell(e.get("confidence_score")),
                sanitize_csv_cell(e.get("redacted_snippet")),
            ])
        return buf.getvalue()

    @staticmethod
    def to_markdown(report: Dict[str, Any]) -> str:
        s = SecretSafeRedactor.scrub_dict(report)
        lines = [
            f"# ReconX Stage 47 Repository & Metadata Intelligence Report",
            "",
            f"- **Workspace:** `{s.get('workspace_id', 'default')}`",
            f"- **Target Scope:** `{s.get('target_scope', 'default')}`",
            f"- **Repositories:** {len(s.get('repositories', []))}",
            f"- **Manifests:** {len(s.get('manifests', []))}",
            f"- **Dependencies:** {len(s.get('dependencies', []))}",
            f"- **Build Artifacts:** {len(s.get('build_artifacts', []))}",
            f"- **Exposure Assessments:** {len(s.get('exposures', []))}",
            "",
            "## Repositories",
            "| Platform | Canonical URL | Visibility | Default Branch | License |",
            "|---|---|---|---|---|",
        ]
        for r in s.get("repositories", []) or []:
            lines.append(
                f"| {r.get('platform')} | `{r.get('canonical_url')}` | {r.get('visibility')} | "
                f"{r.get('default_branch') or '-'} | {r.get('license_spdx') or '-'} |"
            )
        lines.extend(["", "## Exposure Assessments (Redacted)"])
        for e in s.get("exposures", []) or []:
            lines.append(
                f"- **[{e.get('exposure_classification')}]** `{e.get('artifact_type')}` at `{e.get('source_location')}` — "
                f"fp: `{e.get('secret_fingerprint') or 'none'}` — snippet: `{e.get('redacted_snippet')}`"
            )
        return "\n".join(lines)

    @staticmethod
    def to_html(report: Dict[str, Any]) -> str:
        s = SecretSafeRedactor.scrub_dict(report)
        rows = "".join(
            f"<tr><td>{safe_html(r.get('platform'))}</td><td>{safe_html(r.get('canonical_url'))}</td>"
            f"<td>{safe_html(r.get('visibility'))}</td><td>{safe_html(r.get('license_spdx') or '-')}</td></tr>"
            for r in (s.get("repositories") or [])
        )
        exps = "".join(
            f"<tr><td>{safe_html(e.get('exposure_classification'))}</td><td>{safe_html(e.get('artifact_type'))}</td>"
            f"<td>{safe_html(e.get('source_location'))}</td><td>{safe_html(e.get('redacted_snippet'))}</td></tr>"
            for e in (s.get("exposures") or [])
        )
        return (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<title>ReconX Stage 47 Repository Report</title></head><body>"
            f"<h1>ReconX Repository &amp; Metadata Intelligence ({safe_html(s.get('target_scope', 'default'))})</h1>"
            "<h2>Repositories</h2><table border='1'><tr><th>Platform</th><th>Canonical URL</th><th>Visibility</th><th>License</th></tr>"
            f"{rows}</table>"
            "<h2>Exposure Assessments (Redacted)</h2><table border='1'><tr><th>Class</th><th>Type</th><th>Location</th><th>Redacted Snippet</th></tr>"
            f"{exps}</table></body></html>"
        )
