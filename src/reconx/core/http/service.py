"""
ReconX Stage 24 — HTTP Intelligence Subsystem Master Service.
Coordinates target normalization, scope validation, execution probes, differential comparisons,
historical timeline tracking, multi-format reporting, and persistent storage integration.
"""

from __future__ import annotations

import csv
import io
import json
import logging
from typing import Any, Dict, List, Optional

from reconx.core.http.engine import HttpExecutionEngine, http_execution_engine
from reconx.core.http.history import HttpHistoryEngine, http_history_engine
from reconx.core.http.models import (
    HttpHistoricalDiff,
    HttpRequestConfig,
    HttpResponseComparison,
    HttpResponseObservation,
)
from reconx.core.http.security import HttpSecurityValidator, http_security_validator

logger = logging.getLogger(__name__)


class HttpIntelligenceService:
    """Master service providing comprehensive HTTP and web technology reconnaissance capabilities."""

    def __init__(
        self,
        engine: Optional[HttpExecutionEngine] = None,
        history: Optional[HttpHistoryEngine] = None,
        validator: Optional[HttpSecurityValidator] = None,
    ) -> None:
        self.engine = engine or http_execution_engine
        self.history = history or http_history_engine
        self.validator = validator or http_security_validator

    def inspect_url(
        self,
        target_url: str,
        config: Optional[HttpRequestConfig] = None,
    ) -> HttpResponseObservation:
        """Inspects an authorized web origin, capturing response headers, cookies, and tech stack."""
        return self.engine.execute_probe(target_url=target_url, config=config)

    def inspect_targets(
        self,
        targets: List[str],
        config: Optional[HttpRequestConfig] = None,
    ) -> List[HttpResponseObservation]:
        """Batch inspects a list of target URLs or hostnames sequentially with safety controls."""
        results: List[HttpResponseObservation] = []
        for t in targets:
            clean = t.strip()
            if not clean:
                continue
            obs = self.inspect_url(clean, config=config)
            results.append(obs)
        return results

    def compare_observations(
        self,
        obs_a: HttpResponseObservation,
        obs_b: HttpResponseObservation,
    ) -> HttpResponseComparison:
        """Compares two HTTP responses across hosts, schemes, or ports."""
        return self.history.compare_responses(obs_a, obs_b)

    def track_history(
        self,
        obs_prev: HttpResponseObservation,
        obs_curr: HttpResponseObservation,
    ) -> HttpHistoricalDiff:
        """Tracks deltas, technology additions/removals, and status changes across time."""
        return self.history.track_historical_change(obs_prev, obs_curr)

    def export_observations(
        self,
        observations: List[HttpResponseObservation],
        format_type: str = "json",
    ) -> str:
        """
        Exports HTTP intelligence observations into structured formats:
        json, jsonl, csv, or markdown.
        """
        fmt = format_type.strip().lower()

        if fmt == "json":
            return json.dumps([o.model_dump(mode="json") for o in observations], indent=2)

        if fmt == "jsonl":
            return "\n".join(json.dumps(o.model_dump(mode="json")) for o in observations)

        if fmt == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "target",
                "requested_url",
                "final_url",
                "status_code",
                "response_category",
                "content_type",
                "size_bytes",
                "server",
                "technologies",
                "duration_ms",
                "fingerprint_id",
            ])
            for o in observations:
                tech_names = "; ".join(t.technology_name for t in o.technologies)
                writer.writerow([
                    o.target,
                    o.requested_url,
                    o.final_url,
                    o.status_code,
                    o.response_category.value,
                    o.content_type_declared or "",
                    o.size_bytes,
                    o.headers.get("server", ""),
                    tech_names,
                    o.duration_ms,
                    o.fingerprint.fingerprint_id if o.fingerprint else "",
                ])
            return output.getvalue()

        if fmt in ("md", "markdown"):
            lines = [
                "# ReconX HTTP Intelligence Dossier",
                f"Generated at: {observations[0].timestamp.isoformat() if observations else 'N/A'}",
                "",
                "| Target | URL | Status | Category | Content Type | Server | Technologies | Size (Bytes) |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
            for o in observations:
                tech_names = ", ".join(t.technology_name for t in o.technologies) or "None"
                lines.append(
                    f"| {o.target} | {o.final_url} | {o.status_code} | {o.response_category.value} | "
                    f"{o.content_type_declared or 'N/A'} | {o.headers.get('server', 'N/A')} | {tech_names} | {o.size_bytes} |"
                )
            return "\n".join(lines)

        raise ValueError(f"Unsupported export format '{format_type}'. Supported: json, jsonl, csv, markdown.")


# Global singleton instance
http_intelligence_service = HttpIntelligenceService()
