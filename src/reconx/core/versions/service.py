"""
ReconX Stage 20 — Master Service Version & Product Fingerprinting Service.
Coordinates target normalization, scope gating, detection planning, banner collection,
fingerprint registry matching, version normalization, multi-source correlation, and drift tracking.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Optional

from reconx.core.ports.models import TargetScopeSpec
from reconx.core.services.normalizer import ServiceScopeValidator
from reconx.core.services.service import ServiceIdentificationService
from reconx.core.services.tls import ServiceTLSProber
from reconx.core.versions.banner_engine import BannerCollectionEngine
from reconx.core.versions.confidence import VersionConfidenceEvaluator
from reconx.core.versions.correlation import VersionCorrelationEngine
from reconx.core.versions.fingerprint_registry import FingerprintRegistry
from reconx.core.versions.history import VersionHistoryTracker
from reconx.core.versions.models import (
    HostVersionDossier,
    NormalizedVersion,
    ProductFingerprintDefinition,
    ServiceVersionObservation,
    VersionComparison,
    VersionConfidence,
    VersionDetectionPlan,
    VersionDisclosureState,
    VersionTransition,
)
from reconx.core.versions.nmap_adapter import NmapVersionAdapter
from reconx.core.versions.normalizer import VersionNormalizer
from reconx.core.versions.planner import VersionDetectionPlanner
from reconx.core.versions.relationships import VersionRelationshipBuilder

logger = logging.getLogger("reconx.core.versions.service")


class VersionIntelligenceService:
    """Authoritative service coordinating active version intelligence and banner fingerprinting."""

    def __init__(self):
        self.planner = VersionDetectionPlanner()
        self.fingerprints = FingerprintRegistry()
        self.correlator = VersionCorrelationEngine()
        self.history_tracker = VersionHistoryTracker()
        self.relationship_builder = VersionRelationshipBuilder()

    def plan_detection(
        self,
        target: str,
        endpoints: list[dict[str, Any]],
        preferred_tool: str = "auto",
        scope: Optional[TargetScopeSpec] = None,
        max_endpoints_budget: int = 500,
    ) -> VersionDetectionPlan:
        """Generate an explainable version detection plan prior to active network probing."""
        return self.planner.create_plan(
            target=target,
            endpoints=endpoints,
            preferred_tool=preferred_tool,
            scope=scope,
            max_endpoints_budget=max_endpoints_budget,
        )

    async def detect_service_version(
        self,
        target: str,
        port: int,
        transport: str = "tcp",
        protocol: Optional[str] = None,
        tool: str = "native",
        scope: Optional[TargetScopeSpec] = None,
        timeout: float = 3.0,
        sni: Optional[str] = None,
        execution_id: Optional[str] = None,
    ) -> ServiceVersionObservation:
        """
        Collect banner, match fingerprint rules, and extract normalized version on a single endpoint.
        A detected version is an observation, not proof of a vulnerability or exploitability.
        """
        scope = scope or TargetScopeSpec()
        norm_tgt = ServiceScopeValidator.validate_target(target, scope=scope)
        if not norm_tgt.is_in_scope:
            raise PermissionError(norm_tgt.scope_violation_reason or "Target is outside authorized scope")

        canonical_ip = norm_tgt.canonical_host or target
        exec_id = execution_id or f"ver-{uuid.uuid4().hex[:8]}"
        proto_hint = (protocol or "unknown").lower()
        selected_tool = tool.lower()

        # 1. External tool execution (Nmap -sV)
        if selected_tool in ("nmap", "nmap_sv"):
            if NmapVersionAdapter.is_available():
                obs_list = await NmapVersionAdapter.detect_versions(
                    target=target,
                    canonical_ip=canonical_ip,
                    ports=[port],
                    transport=transport,
                    timeout=timeout * 3.0,
                    execution_id=exec_id,
                )
                if obs_list:
                    return obs_list[0]
            logger.warning("Nmap is not installed; falling back to native version engine")
            selected_tool = "native"

        # 2. Native Banner & Fingerprint Collection
        start_time = time.perf_counter()
        is_tls = proto_hint in ("https", "smtps", "imaps", "pop3s", "ldaps", "dot") or port in (443, 8443, 990, 465, 993, 995, 636, 853)
        headers: dict[str, str] = {}
        banner_text: str = ""
        rtt_ms: Optional[float] = None
        tls_version: Optional[str] = None
        cert_fp: Optional[str] = None
        alpn: Optional[str] = None

        if is_tls:
            tls_res = await ServiceTLSProber.probe_direct_tls(host=sni or target, port=port, timeout=timeout, sni=sni)
            if tls_res.tls_negotiated:
                tls_version = tls_res.tls_version
                cert_fp = tls_res.cert_fingerprint_sha256
                alpn = tls_res.alpn_selected

        # Collect appropriate banner
        if proto_hint in ("http", "https") or port in (80, 443, 8080, 8443, 8000, 8888, 3000, 5000):
            http_data = await BannerCollectionEngine.collect_http_banner(
                host=target,
                canonical_ip=canonical_ip,
                port=port,
                use_tls=is_tls,
                timeout=timeout,
                sni=sni,
            )
            banner_text = http_data.get("banner", "")
            headers = http_data.get("headers", {})
            rtt_ms = http_data.get("rtt_ms")
        else:
            tcp_data = await BannerCollectionEngine.collect_tcp_greeting_banner(
                host=target,
                canonical_ip=canonical_ip,
                port=port,
                timeout=timeout,
            )
            banner_text = tcp_data.get("banner", "")
            rtt_ms = tcp_data.get("rtt_ms")

        if not rtt_ms:
            rtt_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        # 3. Match against Fingerprint Registry
        matched_fp, extracted_ver, extracted_os = FingerprintRegistry.match(
            protocol=proto_hint if proto_hint != "unknown" else ("http" if (port in (80, 443) or "http" in banner_text.lower()) else "*"),
            banner=banner_text,
            headers=headers,
        )

        product = None
        vendor = None
        version_str = extracted_ver
        fingerprint_id = None
        fingerprint_rule = None

        if matched_fp:
            product = matched_fp.product
            vendor = matched_fp.vendor
            fingerprint_id = matched_fp.fingerprint_id
            fingerprint_rule = matched_fp.description
        elif headers.get("server"):
            raw_srv = headers["server"]
            product, vendor = VersionNormalizer.normalize_product(raw_srv)
            if "/" in raw_srv:
                version_str = raw_srv.split("/", 1)[1].split()[0]
        elif banner_text:
            product, vendor = VersionNormalizer.normalize_product(banner_text.split()[0] if banner_text else None)

        # 4. Version Normalization
        norm_ver: Optional[NormalizedVersion] = None
        if version_str:
            norm_ver = VersionNormalizer.normalize_version(version_str, product_hint=product)

        # 5. OS Inference
        os_hint, os_family = VersionNormalizer.infer_os_from_banner(banner_text, headers=headers)
        if extracted_os and not os_hint:
            os_hint = extracted_os
            os_family = "Linux" if "linux" in extracted_os.lower() or "ubuntu" in extracted_os.lower() or "debian" in extracted_os.lower() else "Unix"

        # 6. Version Family
        ver_family = VersionNormalizer.determine_version_family(product or "Unknown", norm_ver)

        # 7. Confidence & Disclosure Evaluation
        conf_enum, conf_score, disc_state, rationale = VersionConfidenceEvaluator.evaluate(
            product=product,
            version=version_str,
            normalized_version=norm_ver,
            banner=banner_text,
            detection_method="header_analysis" if headers.get("server") else "native_banner",
            is_masked=version_str is None and product is not None,
        )

        return ServiceVersionObservation(
            asset_id=f"version:{canonical_ip}:{port}/{transport}",
            target=target,
            canonical_ip=canonical_ip,
            port=port,
            transport=transport,
            protocol=proto_hint if proto_hint != "unknown" else "tcp",
            service_name=product or "Unknown Service",
            product=product,
            vendor=vendor,
            original_version=version_str,
            normalized_version=norm_ver,
            version_family=ver_family,
            os_hint=os_hint,
            os_family=os_family,
            banner_raw=banner_text[:1024] if banner_text else None,
            headers_raw=headers if headers else None,
            disclosure_state=disc_state,
            confidence=conf_enum,
            confidence_score=conf_score,
            confidence_rationale=rationale,
            fingerprint_id=fingerprint_id,
            fingerprint_rule=fingerprint_rule,
            detection_method="header_analysis" if headers.get("server") else "native_banner",
            tls_observed=is_tls,
            tls_version=tls_version,
            cert_fingerprint=cert_fp,
            alpn_selected=alpn,
            rtt_ms=rtt_ms,
            tool_id="reconx_version_engine",
            execution_id=exec_id,
            raw_evidence={
                "server_header": headers.get("server"),
                "powered_by": headers.get("x-powered-by"),
            },
        )

    async def detect_host_versions(
        self,
        target: str,
        ports: Optional[list[int]] = None,
        tool: str = "native",
        scope: Optional[TargetScopeSpec] = None,
        concurrency: int = 5,
        timeout: float = 3.0,
        execution_id: Optional[str] = None,
    ) -> HostVersionDossier:
        """
        Collect version and banner intelligence across all active ports on target.
        Retrieves Stage 19 service observations automatically if ports is None.
        """
        scope = scope or TargetScopeSpec()
        norm_tgt = ServiceScopeValidator.validate_target(target, scope=scope)
        if not norm_tgt.is_in_scope:
            raise PermissionError(norm_tgt.scope_violation_reason or "Target is outside authorized scope")

        canonical_ip = norm_tgt.canonical_host or target
        exec_id = execution_id or f"host-ver-{uuid.uuid4().hex[:8]}"
        start_time = time.perf_counter()

        # 1. Resolve endpoints to probe
        endpoints_to_probe: list[dict[str, Any]] = []
        if ports is not None:
            endpoints_to_probe = [{"port": p, "transport": "tcp", "protocol": "unknown"} for p in ports]
        else:
            # Load Stage 19 service observations
            srv_svc = ServiceIdentificationService()
            latest_srv_dossier = srv_svc.history_tracker.get_latest_dossier(target)
            if latest_srv_dossier and latest_srv_dossier.services:
                for s in latest_srv_dossier.services:
                    endpoints_to_probe.append({
                        "port": s.port,
                        "transport": s.transport,
                        "protocol": s.protocol,
                    })
            else:
                endpoints_to_probe = [
                    {"port": 80, "transport": "tcp", "protocol": "http"},
                    {"port": 443, "transport": "tcp", "protocol": "https"},
                    {"port": 22, "transport": "tcp", "protocol": "ssh"},
                ]

        selected_tool = tool.lower()
        observations: list[ServiceVersionObservation] = []

        # 2. Bulk detection with Nmap if selected and available
        if selected_tool in ("nmap", "nmap_sv") and NmapVersionAdapter.is_available():
            port_numbers = [ep["port"] for ep in endpoints_to_probe]
            observations = await NmapVersionAdapter.detect_versions(
                target=target,
                canonical_ip=canonical_ip,
                ports=port_numbers,
                timeout=timeout * len(port_numbers),
                execution_id=exec_id,
            )
        else:
            # 3. Native bounded concurrency probing
            sem = asyncio.Semaphore(min(max(1, concurrency), 20))

            async def _detect_one(ep: dict[str, Any]):
                async with sem:
                    try:
                        obs = await self.detect_service_version(
                            target=target,
                            port=ep["port"],
                            transport=ep.get("transport", "tcp"),
                            protocol=ep.get("protocol"),
                            tool="native",
                            scope=scope,
                            timeout=timeout,
                            execution_id=exec_id,
                        )
                        observations.append(obs)
                    except Exception as exc:
                        logger.debug(f"Version detection failed on {target}:{ep['port']}: {exc}")

            tasks = [_detect_one(ep) for ep in endpoints_to_probe]
            await asyncio.gather(*tasks)

        elapsed = time.perf_counter() - start_time

        # 4. Count metrics
        confirmed = sum(1 for o in observations if o.confidence == VersionConfidence.CONFIRMED)
        inferred = sum(1 for o in observations if o.disclosure_state == VersionDisclosureState.INFERRED)
        masked = sum(1 for o in observations if o.disclosure_state == VersionDisclosureState.MASKED)
        unknown = sum(1 for o in observations if o.confidence == VersionConfidence.UNKNOWN or o.product is None)

        dossier = HostVersionDossier(
            target=target,
            canonical_ip=canonical_ip,
            total_endpoints_probed=len(observations),
            confirmed_versions_count=confirmed,
            inferred_versions_count=inferred,
            masked_versions_count=masked,
            unknown_versions_count=unknown,
            observations=observations,
            duration_seconds=round(elapsed, 2),
            tool_id=selected_tool,
            execution_id=exec_id,
        )

        # 5. Persist to historical store
        self.history_tracker.record_dossier(dossier)

        return dossier

    async def from_service_inventory(
        self,
        target: str,
        tool: str = "native",
        scope: Optional[TargetScopeSpec] = None,
        concurrency: int = 5,
    ) -> HostVersionDossier:
        """Convenience method identifying versions across all services discovered in Stage 19."""
        return await self.detect_host_versions(
            target=target,
            ports=None,  # Automatically retrieves from Stage 19 dossier
            tool=tool,
            scope=scope,
            concurrency=concurrency,
        )

    async def compare_sources(
        self,
        target: str,
        port: int,
        transport: str = "tcp",
        tools: Optional[list[str]] = None,
        scope: Optional[TargetScopeSpec] = None,
    ) -> VersionComparison:
        """
        Probe endpoint with multiple tools (Native, Nmap) and compute consensus.
        """
        tools_to_run = tools or ["native", "nmap"]
        observations: list[ServiceVersionObservation] = []

        for t in tools_to_run:
            try:
                obs = await self.detect_service_version(
                    target=target,
                    port=port,
                    transport=transport,
                    tool=t,
                    scope=scope,
                )
                observations.append(obs)
            except Exception as e:
                logger.warning(f"Tool {t} failed during version comparison: {e}")

        return self.correlator.correlate_endpoint(
            target=target,
            port=port,
            transport=transport,
            observations=observations,
        )

    def get_history(self, target: str) -> list[VersionTransition]:
        """Compute version drift transitions across recorded dossiers for target."""
        dossiers = self.history_tracker._DOSSIER_STORE.get(target.lower(), [])
        if not dossiers:
            return []
        if len(dossiers) == 1:
            return self.history_tracker.detect_transitions([], dossiers[0].observations)
        return self.history_tracker.detect_transitions(dossiers[-2].observations, dossiers[-1].observations)

    def list_fingerprints(self) -> list[ProductFingerprintDefinition]:
        """List all registered product and vendor fingerprint definitions."""
        return self.fingerprints.list_all()

    def list_tools(self) -> list[dict[str, Any]]:
        """List version detection tools and capabilities."""
        return [
            {
                "tool_id": "native",
                "name": "ReconX Native Version & Banner Engine",
                "is_installed": True,
                "version": "1.0.0",
                "description": "Zero-dependency pure Python async banner collector, regex fingerprint matcher & SemVer normalizer.",
            },
            {
                "tool_id": "nmap",
                "name": "Nmap Service Version Scanner (-sV)",
                "is_installed": NmapVersionAdapter.is_available(),
                "version": NmapVersionAdapter.get_version(),
                "is_privileged": NmapVersionAdapter.is_privileged(),
                "description": "Deep Nmap service version detection with probe intensity (0-9) and XML telemetry parsing.",
            },
        ]


version_intelligence_service = VersionIntelligenceService()
