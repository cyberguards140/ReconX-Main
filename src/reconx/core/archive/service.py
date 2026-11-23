"""ReconX Stage 27 — Master Historical URL Discovery & Archive Intelligence Service.

Coordinates public web archive queries (Wayback Machine, Common Crawl, urlscan.io, AlienVault OTX),
cross-source deduplication, temporal timeline aggregation, query parameter intelligence,
live-vs-historical comparisons, and multi-format exports.
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from reconx.core.archive.comparison import HistoricalComparisonEngine
from reconx.core.archive.graph import HistoricalGraphAdapter
from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveDiscoverySession,
    ArchiveSourceId,
    ArchiveSourceMetadata,
    HistoricalComparisonResult,
    HistoricalQueryParameter,
    HistoricalRecord,
    HistoricalUrlSummary,
    QueryMatchType,
    SourceHealthStatus,
    TemporalComparisonReport,
)
from reconx.core.archive.params import QueryParameterAnalyzer
from reconx.core.archive.sources.base import ArchiveSourceAdapter
from reconx.core.archive.sources.commoncrawl import CommonCrawlAdapter
from reconx.core.archive.sources.otx import AlienVaultOtxAdapter
from reconx.core.archive.sources.urlscan import UrlscanAdapter
from reconx.core.archive.sources.wayback import WaybackMachineAdapter
from reconx.core.archive.temporal import TemporalProcessor
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.crawler.models import CrawlConfig

logger = logging.getLogger("reconx.core.archive.service")


class HistoricalIntelligenceService:
    """Master orchestrator for historical URL discovery and web archive intelligence."""

    PROFILES: Dict[str, Dict[str, Any]] = {
        "standard_archive_discovery": {
            "name": "Standard Archive Discovery",
            "description": "Balanced sweep using Wayback Machine and Common Crawl.",
            "sources": [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL],
            "limit_per_source": 500,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "wayback_deep_recon": {
            "name": "Wayback Deep Recon",
            "description": "Exhaustive CDX query against the Internet Archive.",
            "sources": [ArchiveSourceId.WAYBACK],
            "limit_per_source": 1000,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "commoncrawl_temporal_index": {
            "name": "Common Crawl Temporal Index",
            "description": "Queries the latest active Common Crawl web index.",
            "sources": [ArchiveSourceId.COMMON_CRAWL],
            "limit_per_source": 1000,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "api_endpoint_harvesting": {
            "name": "API Endpoint Harvesting",
            "description": "Historical discovery targeting API, REST, and GraphQL endpoints.",
            "sources": [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL, ArchiveSourceId.URLSCAN],
            "limit_per_source": 500,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "historical_js_css_discovery": {
            "name": "Historical JS & CSS Discovery",
            "description": "Recovers historical frontend bundles, scripts, and source maps.",
            "sources": [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL],
            "limit_per_source": 500,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "query_parameter_intelligence": {
            "name": "Query Parameter Intelligence",
            "description": "Aggregates historical URL query parameters with automatic value redaction.",
            "sources": [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL],
            "limit_per_source": 750,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "admin_auth_discovery": {
            "name": "Admin & Authentication Discovery",
            "description": "Focuses on historical login, portal, and administrative path patterns.",
            "sources": [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL, ArchiveSourceId.URLSCAN],
            "limit_per_source": 500,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "cross_archive_comprehensive": {
            "name": "Cross-Archive Comprehensive",
            "description": "Queries all available public web archives and telemetry sources.",
            "sources": [
                ArchiveSourceId.WAYBACK,
                ArchiveSourceId.COMMON_CRAWL,
                ArchiveSourceId.URLSCAN,
                ArchiveSourceId.ALIENVAULT_OTX,
            ],
            "limit_per_source": 1000,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "temporal_drift_analysis": {
            "name": "Temporal Drift Analysis",
            "description": "Historical archive discovery paired for delta comparison against live crawls.",
            "sources": [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL],
            "limit_per_source": 500,
            "match_type": QueryMatchType.DOMAIN,
            "redact_parameters": True,
        },
        "fast_recent_snapshot": {
            "name": "Fast Recent Snapshot",
            "description": "Fast bounded query for rapid reconnaissance.",
            "sources": [ArchiveSourceId.WAYBACK],
            "limit_per_source": 100,
            "match_type": QueryMatchType.HOST,
            "redact_parameters": True,
        },
    }

    def __init__(self):
        self._adapters: Dict[ArchiveSourceId, ArchiveSourceAdapter] = {
            ArchiveSourceId.WAYBACK: WaybackMachineAdapter(),
            ArchiveSourceId.COMMON_CRAWL: CommonCrawlAdapter(),
            ArchiveSourceId.URLSCAN: UrlscanAdapter(),
            ArchiveSourceId.ALIENVAULT_OTX: AlienVaultOtxAdapter(),
        }
        self._sessions: Dict[str, ArchiveDiscoverySession] = {}
        self._raw_records: Dict[str, List[HistoricalRecord]] = {}
        self._summaries: Dict[str, List[HistoricalUrlSummary]] = {}
        self._parameters: Dict[str, List[HistoricalQueryParameter]] = {}
        self._comparisons: Dict[str, TemporalComparisonReport] = {}

    def get_profiles(self) -> Dict[str, Dict[str, Any]]:
        """Return all supported configuration profile definitions."""
        return self.PROFILES

    def create_config_from_profile(self, target: str, profile_name: str, **overrides) -> ArchiveDiscoveryConfig:
        """Construct an ArchiveDiscoveryConfig from a named profile."""
        profile = self.PROFILES.get(profile_name, self.PROFILES["standard_archive_discovery"]).copy()
        profile.pop("name", None)
        profile.pop("description", None)

        kwargs = {"target": target}
        kwargs.update(profile)
        kwargs.update(overrides)

        return ArchiveDiscoveryConfig(**kwargs)

    def get_sources_metadata(self) -> List[ArchiveSourceMetadata]:
        """Return operational metadata for all registered archive adapters."""
        return [adapter.get_metadata() for adapter in self._adapters.values()]

    async def check_sources_health(self) -> Dict[str, SourceHealthStatus]:
        """Verify endpoint reachability across all registered archive sources."""
        results: Dict[str, SourceHealthStatus] = {}
        async with httpx.AsyncClient(timeout=10.0) as client:
            tasks = [adapter.check_health(client) for adapter in self._adapters.values()]
            health_statuses = await asyncio.gather(*tasks, return_exceptions=True)
            for adapter, status in zip(self._adapters.values(), health_statuses):
                if isinstance(status, SourceHealthStatus):
                    results[adapter.source_id.value] = status
                else:
                    results[adapter.source_id.value] = SourceHealthStatus.UNAVAILABLE
        return results

    async def discover_urls(self, config: ArchiveDiscoveryConfig) -> ArchiveDiscoverySession:
        """Execute historical URL discovery across configured public web archives."""
        start_time = datetime.now(timezone.utc)
        start_perf = time.perf_counter()
        session_id = f"hist_{uuid.uuid4().hex[:12]}"

        # Initialize session
        session = ArchiveDiscoverySession(
            session_id=session_id,
            target=config.target,
            config=config,
            start_time=start_time,
            status="running",
            sources_attempted=[s.value for s in config.sources],
        )
        self._sessions[session_id] = session

        # Pre-validate target scope & prevent SSRF
        target_norm = config.target if config.target.startswith(("http://", "https://")) else f"https://{config.target}"
        crawl_cfg = CrawlConfig(target=target_norm, allow_private=config.allow_private)
        scope_validator = ScopeValidator(crawl_cfg)
        in_scope, _ = scope_validator.evaluate(target_norm)
        if not in_scope and not config.allow_private:
            session.status = "failed"
            session.errors.append(f"Target {config.target} rejected by scope validation or anti-SSRF policy.")
            session.duration_seconds = time.perf_counter() - start_perf
            session.end_time = datetime.now(timezone.utc)
            return session

        all_records: List[HistoricalRecord] = []
        sources_successful: List[str] = []
        errors: List[str] = []

        async with httpx.AsyncClient(timeout=config.timeout, verify=False) as client:
            tasks = []
            valid_adapters = []

            for src in config.sources:
                adapter = self._adapters.get(src)
                if adapter:
                    tasks.append(adapter.query_records(config, client))
                    valid_adapters.append(adapter)

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for adapter, res in zip(valid_adapters, results):
                if isinstance(res, Exception):
                    err_msg = f"Source {adapter.source_id.value} failed: {str(res)}"
                    logger.debug(err_msg)
                    errors.append(err_msg)
                elif isinstance(res, list):
                    all_records.extend(res)
                    sources_successful.append(adapter.source_id.value)

        # Cross-Source Deduplication (idempotent, deterministic)
        seen_captures = set()
        deduped_records: List[HistoricalRecord] = []
        for r in all_records:
            # Unique capture tuple: canonical_hash + raw_timestamp + source
            cap_key = (r.canonical_hash, r.raw_timestamp_str or "", r.source_id.value)
            if cap_key not in seen_captures:
                seen_captures.add(cap_key)
                deduped_records.append(r)

        # Temporal Aggregation and Parameter Analysis
        param_analyzer = QueryParameterAnalyzer(redact_values=config.redact_parameters)
        summaries = TemporalProcessor.aggregate_records(deduped_records, param_analyzer=param_analyzer)
        params = param_analyzer.get_aggregated_parameters()

        # Integrate relationships into Stage 22 graph
        HistoricalGraphAdapter.integrate_historical_summaries(summaries)

        duration = time.perf_counter() - start_perf
        end_time = datetime.now(timezone.utc)

        session.status = "completed"
        session.duration_seconds = duration
        session.end_time = end_time
        session.total_records_ingested = len(deduped_records)
        session.unique_urls_discovered = len(summaries)
        session.sources_successful = sources_successful
        session.errors = errors

        # Cache session artifacts
        self._raw_records[session_id] = deduped_records
        self._summaries[session_id] = summaries
        self._parameters[session_id] = params

        return session

    def get_session(self, session_id: str) -> Optional[ArchiveDiscoverySession]:
        """Retrieve discovery session envelope."""
        return self._sessions.get(session_id)

    def get_records(self, session_id: str) -> List[HistoricalRecord]:
        """Retrieve raw historical captures for a session."""
        return self._raw_records.get(session_id, [])

    def get_summaries(self, session_id: str) -> List[HistoricalUrlSummary]:
        """Retrieve distinct normalized URL summaries for a session."""
        return self._summaries.get(session_id, [])

    def get_parameters(self, session_id: str) -> List[HistoricalQueryParameter]:
        """Retrieve analyzed query parameters for a session."""
        return self._parameters.get(session_id, [])

    def compare_with_live(
        self,
        session_id: str,
        live_urls: List[Dict[str, Any]],
    ) -> Optional[TemporalComparisonReport]:
        """Compare historical findings from a session against active live crawl observations."""
        session = self.get_session(session_id)
        if not session:
            return None

        summaries = self.get_summaries(session_id)
        report = HistoricalComparisonEngine.compare_observations(
            session_id=session_id,
            target=session.target,
            historical_summaries=summaries,
            current_live_urls=live_urls,
        )

        self._comparisons[session_id] = report
        # Also update topology with live correspondences
        HistoricalGraphAdapter.integrate_historical_summaries(summaries, comparisons=report.comparisons)
        return report

    def get_comparison(self, session_id: str) -> Optional[TemporalComparisonReport]:
        """Retrieve existing comparison report for a session."""
        return self._comparisons.get(session_id)

    def export_session(self, session_id: str, export_format: str = "json") -> str:
        """Export session results into JSON, JSONL, CSV, Markdown, or HTML."""
        session = self.get_session(session_id)
        if not session:
            return ""

        summaries = self.get_summaries(session_id)
        params = self.get_parameters(session_id)
        records = self.get_records(session_id)
        comparison = self.get_comparison(session_id)

        fmt = export_format.lower().strip()

        if fmt == "json":
            payload = {
                "session": session.model_dump(mode="json"),
                "summaries": [s.model_dump(mode="json") for s in summaries],
                "parameters": [p.model_dump(mode="json") for p in params],
                "comparison": comparison.model_dump(mode="json") if comparison else None,
            }
            return json.dumps(payload, indent=2)

        elif fmt == "jsonl":
            lines = [json.dumps({"type": "session", "data": session.model_dump(mode="json")})]
            for s in summaries:
                lines.append(json.dumps({"type": "url_summary", "data": s.model_dump(mode="json")}))
            for p in params:
                lines.append(json.dumps({"type": "query_parameter", "data": p.model_dump(mode="json")}))
            return "\n".join(lines)

        elif fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["normalized_url", "hostname", "path", "category", "first_seen", "last_seen", "captures", "sources"])
            for s in summaries:
                writer.writerow([
                    s.normalized_url,
                    s.hostname,
                    s.path,
                    s.resource_category.value,
                    s.first_observed.isoformat(),
                    s.last_observed.isoformat(),
                    s.total_observations,
                    ", ".join([src.value for src in s.sources_observed]),
                ])
            return buf.getvalue()

        elif fmt == "markdown":
            md = [
                f"# ReconX Historical Web Archive Intelligence Report: {session.target}",
                f"",
                f"- **Session ID:** `{session.session_id}`",
                f"- **Target:** `{session.target}`",
                f"- **Duration:** `{session.duration_seconds:.2f}s`",
                f"- **Sources Succeeded:** `{', '.join(session.sources_successful) or 'None'}`",
                f"- **Total Records Ingested:** `{session.total_records_ingested}`",
                f"- **Unique URLs Discovered:** `{session.unique_urls_discovered}`",
                f"- **Unique Query Parameters:** `{len(params)}`",
                f"",
                f"## Discovered Historical URLs (Sample)",
                f"| Category | Normalized URL | Captures | First Observed | Last Observed |",
                f"| :--- | :--- | :--- | :--- | :--- |",
            ]
            for s in summaries[:25]:
                md.append(f"| `{s.resource_category.value}` | `{s.normalized_url[:45]}` | `{s.total_observations}` | `{s.first_observed.strftime('%Y-%m-%d')}` | `{s.last_observed.strftime('%Y-%m-%d')}` |")

            if params:
                md.extend([
                    f"",
                    f"## Top Query Parameters (Sample)",
                    f"| Parameter | Count | Sensitive | Example Value |",
                    f"| :--- | :--- | :--- | :--- |",
                ])
                for p in params[:15]:
                    md.append(f"| `{p.param_name}` | `{p.occurrence_count}` | `{'YES' if p.is_sensitive else 'no'}` | `{p.example_value}` |")

            return "\n".join(md)

        elif fmt == "html":
            rows = ""
            for s in summaries[:50]:
                rows += f"<tr><td>{s.resource_category.value}</td><td>{s.normalized_url}</td><td>{s.total_observations}</td><td>{s.first_observed.strftime('%Y-%m-%d')}</td><td>{s.last_observed.strftime('%Y-%m-%d')}</td></tr>\n"

            return f"""<!DOCTYPE html>
<html>
<head><title>ReconX Historical URL Intelligence: {session.target}</title><style>body{{font-family:sans-serif;padding:20px;}}table{{border-collapse:collapse;width:100%;}}th,td{{border:1px solid #ddd;padding:8px;}}</style></head>
<body>
<h1>Historical URL Intelligence: {session.target}</h1>
<p>Session: {session.session_id} | Ingested Captures: {session.total_records_ingested} | Unique URLs: {session.unique_urls_discovered}</p>
<table><tr><th>Category</th><th>Normalized URL</th><th>Captures</th><th>First Seen</th><th>Last Seen</th></tr>
{rows}
</table></body></html>"""

        return ""


archive_service = HistoricalIntelligenceService()
