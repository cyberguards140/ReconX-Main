"""ReconX Stage 29 — Virtual Host Discovery & Intelligence Service.

Central orchestrator for candidate collection, DNS-to-IP correlation, HTTP Host-header
differential probing, TLS SNI negotiation, multi-factor classification, topology graph
integration, historical cross-correlation, and multi-format reporting.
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
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.vhost.candidates import VirtualHostCandidateManager
from reconx.core.vhost.classifier import VirtualHostClassifier
from reconx.core.vhost.comparator import VirtualHostResponseComparator
from reconx.core.vhost.correlation import VirtualHostCorrelationEngine
from reconx.core.vhost.dns_correlator import DnsCorrelationRecord, VirtualHostDnsCorrelator
from reconx.core.vhost.graph import VirtualHostGraphAdapter
from reconx.core.vhost.models import (
    HostHeaderObservation,
    SniObservation,
    VirtualHostCandidate,
    VirtualHostClassification,
    VirtualHostComparisonStatus,
    VirtualHostDiscoveryConfig,
    VirtualHostDiscoveryMode,
    VirtualHostDiscoverySession,
    VirtualHostObservation,
    VirtualHostRelationship,
)
from reconx.core.vhost.prober import HostHeaderProber, TlsSniProber

logger = logging.getLogger("reconx.core.vhost.service")


class VirtualHostService:
    """Master orchestrator for virtual host discovery and hosting intelligence."""

    PROFILES = {
        "dns_correlation_only": {
            "name": "DNS Correlation Only",
            "description": "Pure DNS-to-IP correlation mapping candidate hostnames to resolved IP endpoints.",
            "discovery_mode": VirtualHostDiscoveryMode.DNS_CORRELATION,
            "concurrency": 10,
            "rate_limit": 20,
            "timeout_seconds": 5.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "http_host_header_comparison": {
            "name": "HTTP Host Header Comparison",
            "description": "Probes HTTP services with varied Host headers and compares responses against baseline.",
            "discovery_mode": VirtualHostDiscoveryMode.HTTP_HOST_HEADER,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout_seconds": 10.0,
            "ports": [80],
            "schemes": ["http"],
        },
        "https_sni_comparison": {
            "name": "HTTPS SNI Comparison",
            "description": "Performs TLS client handshakes with varied SNI values to inspect presented certificates.",
            "discovery_mode": VirtualHostDiscoveryMode.HTTPS_SNI,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout_seconds": 10.0,
            "ports": [443],
            "schemes": ["https"],
        },
        "comprehensive_vhost_discovery": {
            "name": "Comprehensive Virtual Host Discovery",
            "description": "Full multi-vector discovery combining DNS, HTTP Host headers, and TLS SNI handshakes.",
            "discovery_mode": VirtualHostDiscoveryMode.COMPREHENSIVE,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout_seconds": 10.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "stealth_vhost_probing": {
            "name": "Stealth Virtual Host Probing",
            "description": "Low-rate, high-jitter probing with minimal traffic footprint to avoid rate limiting.",
            "discovery_mode": VirtualHostDiscoveryMode.HYBRID,
            "concurrency": 2,
            "rate_limit": 2,
            "timeout_seconds": 15.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "cdn_aware_vhost_mapping": {
            "name": "CDN-Aware Virtual Host Mapping",
            "description": "Identifies CDN reverse proxies and maps edge virtual hosting relationships.",
            "discovery_mode": VirtualHostDiscoveryMode.COMPREHENSIVE,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout_seconds": 10.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "subdomain_vhost_verification": {
            "name": "Subdomain Virtual Host Verification",
            "description": "Verifies whether discovered subdomains from Stage 10 are actively routed on the target IP.",
            "discovery_mode": VirtualHostDiscoveryMode.HYBRID,
            "concurrency": 8,
            "rate_limit": 15,
            "timeout_seconds": 8.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "historical_vhost_correlation": {
            "name": "Historical Virtual Host Correlation",
            "description": "Correlates web archive hostnames with current IP hosting to detect infrastructure drift.",
            "discovery_mode": VirtualHostDiscoveryMode.HISTORICAL_VERIFICATION,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout_seconds": 10.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "fast_vhost_enumeration": {
            "name": "Fast Virtual Host Enumeration",
            "description": "High-throughput bounded concurrent evaluation across large candidate wordlists.",
            "discovery_mode": VirtualHostDiscoveryMode.WORDLIST_ENUMERATION,
            "concurrency": 15,
            "rate_limit": 30,
            "timeout_seconds": 6.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
        "isolated_ip_vhost_audit": {
            "name": "Isolated IP Virtual Host Audit",
            "description": "Targeted deep audit of a single network IP address across candidate hostnames.",
            "discovery_mode": VirtualHostDiscoveryMode.COMPREHENSIVE,
            "concurrency": 5,
            "rate_limit": 10,
            "timeout_seconds": 10.0,
            "ports": [80, 443],
            "schemes": ["http", "https"],
        },
    }

    def __init__(self):
        self._sessions: Dict[str, VirtualHostDiscoverySession] = {}
        self._observations: Dict[str, List[VirtualHostObservation]] = {}
        self._relationships: Dict[str, List[VirtualHostRelationship]] = {}

    def get_profiles(self) -> Dict[str, Any]:
        """Return the dictionary of 10 available operational profiles."""
        return self.PROFILES

    def get_session(self, session_id: str) -> Optional[VirtualHostDiscoverySession]:
        """Retrieve a session by its unique ID."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> List[VirtualHostDiscoverySession]:
        """List all tracked discovery sessions."""
        return list(self._sessions.values())

    def get_observations(self, session_id: str) -> List[VirtualHostObservation]:
        """Get observations recorded for a given session."""
        return self._observations.get(session_id, [])

    def get_relationships(self, session_id: str) -> List[VirtualHostRelationship]:
        """Get relationships recorded for a given session."""
        return self._relationships.get(session_id, [])

    async def run_discovery(
        self,
        config: VirtualHostDiscoveryConfig,
        explicit_candidates: Optional[List[str]] = None,
        cross_stage_sources: Optional[Dict[str, List[str]]] = None,
    ) -> Tuple[VirtualHostDiscoverySession, List[VirtualHostObservation], List[VirtualHostRelationship]]:
        """Execute complete virtual host discovery workflow according to configuration."""
        target_display = config.target_ip or config.target_host or "unknown_target"
        session = VirtualHostDiscoverySession(
            target=target_display,
            discovery_mode=config.discovery_mode,
            status="running",
            config=config,
            start_time=datetime.now(timezone.utc),
        )
        self._sessions[session.session_id] = session

        candidate_mgr = VirtualHostCandidateManager(config)
        candidates = candidate_mgr.collect_candidates(
            explicit_candidates=explicit_candidates,
            base_domain=config.target_host,
            include_common_prefixes=bool(config.wordlists or config.discovery_mode == VirtualHostDiscoveryMode.WORDLIST_ENUMERATION),
            cross_stage_sources=cross_stage_sources,
        )

        session.candidates_count = len(candidates)
        logger.info(f"[{session.session_id}] Beginning vhost discovery against {target_display} with {len(candidates)} candidates")

        target_ip = config.target_ip or config.target_host
        if not target_ip:
            session.status = "failed"
            session.summary["error"] = "Neither target_ip nor target_host was provided"
            session.end_time = datetime.now(timezone.utc)
            return session, [], []

        # 1. DNS Correlation if applicable
        dns_records: Dict[str, DnsCorrelationRecord] = {}
        if config.discovery_mode in (
            VirtualHostDiscoveryMode.DNS_CORRELATION,
            VirtualHostDiscoveryMode.HYBRID,
            VirtualHostDiscoveryMode.COMPREHENSIVE,
            VirtualHostDiscoveryMode.HISTORICAL_VERIFICATION,
        ):
            dns_correlator = VirtualHostDnsCorrelator(target_ip=target_ip, timeout=config.timeout_seconds)
            cand_names = [c.hostname for c in candidates]
            dns_records = await dns_correlator.correlate_candidates(cand_names, concurrency=config.concurrency)

        observations: List[VirtualHostObservation] = []

        # If DNS_CORRELATION only, skip HTTP/TLS probing
        if config.discovery_mode == VirtualHostDiscoveryMode.DNS_CORRELATION:
            for cand in candidates:
                dns_rec = dns_records.get(cand.hostname)
                classification, conf, notes = VirtualHostClassifier.classify(
                    candidate_hostname=cand.hostname,
                    target_ip=target_ip,
                    dns_rec=dns_rec,
                )
                obs = VirtualHostObservation(
                    session_id=session.session_id,
                    candidate_hostname=cand.hostname,
                    target_ip=target_ip,
                    target_port=config.ports[0] if config.ports else 80,
                    scheme="http",
                    source=cand.source,
                    classification=classification,
                    confidence=conf,
                    in_scope=cand.in_scope,
                    is_distinct_vhost=(classification in (VirtualHostClassification.HTTP_VHOST_OBSERVED, VirtualHostClassification.HTTPS_SNI_OBSERVED)),
                    notes=notes,
                )
                observations.append(obs)
        else:
            # Multi-vector probing (HTTP + SNI)
            comparator = VirtualHostResponseComparator()

            # For each configured scheme and port
            for scheme in config.schemes:
                default_port = 443 if scheme == "https" else 80
                ports_for_scheme = [p for p in config.ports if (scheme == "https" and p in (443, 8443)) or (scheme == "http" and p in (80, 8080))] or [default_port]

                for port in ports_for_scheme:
                    # Setup probers
                    http_prober = None
                    sni_prober = None

                    try:
                        http_prober = HostHeaderProber(
                            target_ip=target_ip,
                            target_port=port,
                            scheme=scheme,
                            timeout=config.timeout_seconds,
                            verify_ssl=config.verify_ssl,
                            follow_redirects=config.follow_redirects,
                            allow_private_ips=config.allow_private_ips,
                            custom_headers=config.custom_headers,
                            user_agent=config.user_agent,
                        )
                    except Exception as e:
                        logger.warning(f"Could not initialize HostHeaderProber: {e}")

                    if scheme == "https":
                        try:
                            sni_prober = TlsSniProber(
                                target_ip=target_ip,
                                target_port=port,
                                timeout=config.timeout_seconds,
                                allow_private_ips=config.allow_private_ips,
                            )
                        except Exception as e:
                            logger.warning(f"Could not initialize TlsSniProber: {e}")

                    # Baseline Probes
                    baseline_host_header = config.baseline_host_override or f"baseline-{uuid.uuid4().hex[:8]}.internal"
                    baseline_http_obs: Optional[HostHeaderObservation] = None
                    baseline_sni_obs: Optional[SniObservation] = None

                    if http_prober:
                        try:
                            baseline_http_obs = await http_prober.probe(baseline_host_header, is_baseline=True)
                        except Exception as e:
                            logger.debug(f"Baseline HTTP probe failed: {e}")

                    if sni_prober:
                        try:
                            baseline_sni_obs = await sni_prober.probe(baseline_host_header, is_baseline=True)
                        except Exception as e:
                            logger.debug(f"Baseline SNI probe failed: {e}")

                    # Concurrently probe candidates
                    semaphore = asyncio.Semaphore(config.concurrency)

                    async def _probe_single_candidate(cand: VirtualHostCandidate) -> VirtualHostObservation:
                        async with semaphore:
                            # Apply rate limiting if requested
                            if config.rate_limit > 0:
                                await asyncio.sleep(1.0 / config.rate_limit)

                            cand_http_obs = None
                            cand_sni_obs = None
                            comp_report = None

                            if http_prober:
                                try:
                                    cand_http_obs = await http_prober.probe(cand.hostname)
                                    if baseline_http_obs:
                                        comp_report = comparator.compare(cand_http_obs, baseline_http_obs)
                                except Exception as err:
                                    logger.debug(f"HTTP probe failed for {cand.hostname}: {err}")

                            if sni_prober:
                                try:
                                    cand_sni_obs = await sni_prober.probe(cand.hostname)
                                except Exception as err:
                                    logger.debug(f"SNI probe failed for {cand.hostname}: {err}")

                            dns_rec = dns_records.get(cand.hostname)
                            classification, conf, notes = VirtualHostClassifier.classify(
                                candidate_hostname=cand.hostname,
                                target_ip=target_ip,
                                host_obs=cand_http_obs,
                                sni_obs=cand_sni_obs,
                                comp_report=comp_report,
                                dns_rec=dns_rec,
                            )

                            is_distinct = (
                                comp_report is not None
                                and comp_report.comparison_status == VirtualHostComparisonStatus.DISTINCT_VHOST
                            ) or (
                                cand_sni_obs is not None
                                and cand_sni_obs.sni_status.value == "sni_match"
                            )

                            return VirtualHostObservation(
                                session_id=session.session_id,
                                candidate_hostname=cand.hostname,
                                target_ip=target_ip,
                                target_port=port,
                                scheme=scheme,
                                source=cand.source,
                                host_header_obs=cand_http_obs,
                                sni_obs=cand_sni_obs,
                                comparison_report=comp_report,
                                classification=classification,
                                confidence=conf,
                                in_scope=cand.in_scope,
                                is_distinct_vhost=is_distinct,
                                notes=notes,
                            )

                    cand_tasks = [_probe_single_candidate(c) for c in candidates]
                    port_observations = await asyncio.gather(*cand_tasks, return_exceptions=False)
                    observations.extend(port_observations)

        # 3. Post-processing: Relationships, Correlation, Graph Projection
        relationships = VirtualHostCorrelationEngine.build_relationships(observations, session.session_id)
        self._observations[session.session_id] = observations
        self._relationships[session.session_id] = relationships

        try:
            VirtualHostGraphAdapter.project_to_topology(target_ip, observations, relationships)
        except Exception as e:
            logger.warning(f"Graph projection warning: {e}")

        # Summary statistics
        distinct_count = sum(1 for o in observations if o.is_distinct_vhost)
        cdn_count = sum(1 for o in observations if o.classification == VirtualHostClassification.CDN_FRONTED)
        shared_ip_count = sum(1 for o in observations if o.classification == VirtualHostClassification.SHARED_IP)

        session.probed_count = len(observations)
        session.distinct_vhosts_count = distinct_count
        session.cdn_fronted_count = cdn_count
        session.shared_ip_count = shared_ip_count
        session.status = "completed"
        session.end_time = datetime.now(timezone.utc)
        session.summary = {
            "target": target_display,
            "total_candidates": len(candidates),
            "total_probed": len(observations),
            "distinct_vhosts": distinct_count,
            "cdn_fronted": cdn_count,
            "shared_ip": shared_ip_count,
            "relationships_mapped": len(relationships),
            "duration_seconds": round((session.end_time - session.start_time).total_seconds(), 2),
        }

        logger.info(
            f"[{session.session_id}] VHost discovery completed: {distinct_count} distinct vhosts, "
            f"{len(relationships)} relationships mapped in {session.summary['duration_seconds']}s"
        )
        return session, observations, relationships

    # Multi-format exports
    def export_json(self, session_id: str) -> str:
        """Export session data in JSON format."""
        session = self.get_session(session_id)
        obs = self.get_observations(session_id)
        rels = self.get_relationships(session_id)
        payload = {
            "session": session.model_dump() if session else None,
            "observations": [o.model_dump() for o in obs],
            "relationships": [r.model_dump() for r in rels],
        }
        return json.dumps(payload, indent=2, default=str)

    def export_jsonl(self, session_id: str) -> str:
        """Export observations in newline-delimited JSON format."""
        obs = self.get_observations(session_id)
        lines = [json.dumps(o.model_dump(), default=str) for o in obs]
        return "\n".join(lines)

    def export_csv(self, session_id: str) -> str:
        """Export observations in CSV format."""
        obs = self.get_observations(session_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "observation_id",
            "candidate_hostname",
            "target_ip",
            "target_port",
            "scheme",
            "classification",
            "confidence",
            "is_distinct_vhost",
            "status_code",
            "content_length",
            "sni_status",
            "notes",
        ])
        for o in obs:
            status_code = o.host_header_obs.status_code if o.host_header_obs else ""
            content_length = o.host_header_obs.content_length if o.host_header_obs else ""
            sni_status = o.sni_obs.sni_status.value if o.sni_obs else ""
            writer.writerow([
                o.observation_id,
                o.candidate_hostname,
                o.target_ip,
                o.target_port,
                o.scheme,
                o.classification.value,
                o.confidence,
                o.is_distinct_vhost,
                status_code,
                content_length,
                sni_status,
                o.notes or "",
            ])
        return output.getvalue()

    def export_markdown(self, session_id: str) -> str:
        """Export human-readable Markdown summary report."""
        session = self.get_session(session_id)
        obs = self.get_observations(session_id)
        rels = self.get_relationships(session_id)

        target = session.target if session else "Unknown"
        md = [
            f"# ReconX Virtual Host Intelligence Report — {target}",
            f"\n**Session ID:** `{session_id}`  ",
            f"**Execution Mode:** `{session.discovery_mode.value if session else 'N/A'}`  ",
            f"**Status:** `{session.status if session else 'N/A'}`  ",
            f"**Start Time:** `{session.start_time if session else 'N/A'}`  ",
            f"**Distinct VHosts Found:** `{session.distinct_vhosts_count if session else len(rels)}`\n",
            "## Summary Metrics",
            f"- **Total Candidates Evaluated:** {session.candidates_count if session else len(obs)}",
            f"- **Distinct Virtual Hosts:** {session.distinct_vhosts_count if session else 0}",
            f"- **CDN Fronted Endpoints:** {session.cdn_fronted_count if session else 0}",
            f"- **Shared IP Relationships:** {session.shared_ip_count if session else 0}",
            "\n## Virtual Host Observations",
            "| Hostname | Target Endpoint | Classification | Conf | Distinct | HTTP Status | SNI Status | Notes |",
            "|:---|:---|:---|:---:|:---:|:---:|:---|:---|",
        ]
        for o in obs:
            sc = o.host_header_obs.status_code if o.host_header_obs else "—"
            sni = o.sni_obs.sni_status.value if o.sni_obs else "—"
            md.append(
                f"| `{o.candidate_hostname}` | `{o.target_ip}:{o.target_port}` | `{o.classification.value}` | "
                f"{o.confidence:.2f} | {'✓' if o.is_distinct_vhost else '✗'} | {sc} | `{sni}` | {o.notes or '—'} |"
            )

        if rels:
            md.append("\n## Mapped Infrastructure Relationships")
            md.append("| Target IP | Hostname | Relationship | Confidence |")
            md.append("|:---|:---|:---|:---:|")
            for r in rels:
                md.append(f"| `{r.target_ip}` | `{r.hostname}` | `{r.relationship_type.value}` | {r.confidence:.2f} |")

        return "\n".join(md)

    def export_html(self, session_id: str) -> str:
        """Export styled HTML report."""
        md_content = self.export_markdown(session_id)
        html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>ReconX Virtual Host Intelligence Report</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; margin: 30px; background: #0f172a; color: #f8fafc; }}
h1, h2 {{ color: #38bdf8; }}
table {{ border-collapse: collapse; width: 100%; margin: 20px 0; background: #1e293b; border-radius: 8px; overflow: hidden; }}
th, td {{ border: 1px solid #334155; padding: 10px 14px; text-align: left; }}
th {{ background: #0f172a; color: #94a3b8; font-weight: 600; }}
code {{ background: #334155; padding: 2px 6px; border-radius: 4px; color: #38bdf8; font-family: monospace; }}
</style>
</head>
<body>
<pre style="white-space: pre-wrap; font-family: inherit;">
{md_content}
</pre>
</body>
</html>"""
        return html


# Global singleton
virtual_host_service = VirtualHostService()
