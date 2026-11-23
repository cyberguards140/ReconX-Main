"""
ReconX Stage 17 — Certificate Intelligence Master Service.
Orchestrates Certificate Transparency (CT) harvesting, TLS handshake discovery,
SAN normalization, issuer classification, chain analysis, reuse detection, and temporal drift tracking.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
import time
from typing import Sequence

from reconx.core.certificates.ca import CertificateAuthorityRegistry, ca_registry
from reconx.core.certificates.chain import CertificateChainAnalyzer, chain_analyzer
from reconx.core.certificates.ct import CertificateTransparencyEngine, ct_engine
from reconx.core.certificates.history import CertificateHistoryManager, cert_history_manager
from reconx.core.certificates.models import (
    CertificateAuthoritySignature,
    CertificateChangeRecord,
    CertificateDossier,
    CertificateObservation,
    CertificateQueryConfig,
    CertificateRecord,
    CertificateReuseObservation,
    CTLogEntry,
    SANEntry,
    TLSHandshakeTelemetry,
)
from reconx.core.certificates.observations import (
    CertificateObservationEngine,
    observation_engine,
)
from reconx.core.certificates.parser import CertificateParser, certificate_parser
from reconx.core.certificates.relationships import (
    CertificateRelationshipBuilder,
    cert_relationship_builder,
)
from reconx.core.certificates.reuse import CertificateReuseAnalyzer, reuse_analyzer
from reconx.core.certificates.san import SANIntelligenceAnalyzer, san_analyzer
from reconx.core.certificates.tls import TLSHandshakeCollector, tls_handshake_collector
from reconx.core.certificates.validity import CertificateValidityMonitor, validity_monitor

logger = logging.getLogger("reconx.core.certificates.service")


class CertificateIntelligenceService:
    """Master service for certificate reconnaissance, TLS telemetry, and CT intelligence correlation."""

    def __init__(
        self,
        parser: CertificateParser | None = None,
        ct: CertificateTransparencyEngine | None = None,
        tls_collector: TLSHandshakeCollector | None = None,
        san_engine: SANIntelligenceAnalyzer | None = None,
        validity: CertificateValidityMonitor | None = None,
        chain: CertificateChainAnalyzer | None = None,
        reuse: CertificateReuseAnalyzer | None = None,
        history: CertificateHistoryManager | None = None,
        observations: CertificateObservationEngine | None = None,
        relationships: CertificateRelationshipBuilder | None = None,
        ca_reg: CertificateAuthorityRegistry | None = None,
    ) -> None:
        self.parser = parser or certificate_parser
        self.ct = ct or ct_engine
        self.tls_collector = tls_collector or tls_handshake_collector
        self.san_engine = san_engine or san_analyzer
        self.validity = validity or validity_monitor
        self.chain = chain or chain_analyzer
        self.reuse = reuse or reuse_analyzer
        self.history = history or cert_history_manager
        self.observations = observations or observation_engine
        self.relationships = relationships or cert_relationship_builder
        self.ca_reg = ca_reg or ca_registry

    async def assess_target(
        self,
        target: str,
        config: CertificateQueryConfig | None = None,
    ) -> CertificateDossier:
        """
        Execute comprehensive certificate reconnaissance and TLS telemetry analysis for a target.
        """
        cfg = config or CertificateQueryConfig()
        clean_target = target.strip().lower().rstrip(".")
        start_time = time.perf_counter()

        # 1. Concurrently launch CT discovery and TLS probe
        ct_task = (
            self.ct.search_domain(
                clean_target,
                include_expired=cfg.include_expired,
                include_wildcards=cfg.include_wildcards,
                max_records=cfg.max_ct_records,
            )
            if cfg.enable_ct
            else asyncio.sleep(0, result=[])
        )

        tls_task = (
            self.tls_collector.probe_endpoint(
                host=clean_target,
                port=cfg.tls_ports[0] if cfg.tls_ports else 443,
                sni_hostname=cfg.sni_hostname or clean_target,
                verify_certificates=cfg.verify_certificates,
                diagnostic_insecure=cfg.diagnostic_insecure_mode,
            )
            if cfg.enable_tls_probe
            else asyncio.sleep(0, result=None)
        )

        ct_res, tls_res = await asyncio.gather(ct_task, tls_task, return_exceptions=True)

        ct_entries: list[CTLogEntry] = ct_res if isinstance(ct_res, list) else []
        tls_telemetry: TLSHandshakeTelemetry | None = tls_res if isinstance(tls_res, TLSHandshakeTelemetry) else None

        active_cert: CertificateRecord | None = tls_telemetry.peer_certificate if tls_telemetry else None
        cert_chain: list[CertificateRecord] = [active_cert] if active_cert else []

        # 2. Extract and Classify SAN Entries
        all_candidate_names: set[str] = set()
        if active_cert:
            for s in active_cert.san_entries:
                all_candidate_names.add(s.value)
            if active_cert.subject_cn:
                all_candidate_names.add(active_cert.subject_cn)

        for ct_entry in ct_entries:
            for name in ct_entry.name_value:
                all_candidate_names.add(name)
            if ct_entry.common_name:
                all_candidate_names.add(ct_entry.common_name)

        discovered_sans = self.san_engine.extract_from_names(list(all_candidate_names), clean_target)

        # 3. Chain & Validity Analysis
        chain_info = self.chain.analyze_chain(cert_chain)

        # 4. Certificate Reuse Analysis
        reuse_obs: list[CertificateReuseObservation] = []
        if tls_telemetry:
            reuse_obs = self.reuse.analyze_telemetry_batch([tls_telemetry])

        # 5. Security Observations & Findings
        findings = self.observations.evaluate(
            target=clean_target,
            cert=active_cert,
            telemetry=tls_telemetry,
            chain_info=chain_info,
            expiry_threshold_days=cfg.expiry_threshold_days,
        )

        # 6. Graph Relationships
        rels = self.relationships.build_relationships(
            target=clean_target,
            cert=active_cert,
            telemetry=tls_telemetry,
            ct_entries=ct_entries,
            sans=discovered_sans,
            reuse=reuse_obs,
        )

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        dossier = CertificateDossier(
            target=clean_target,
            duration_ms=duration_ms,
            active_certificate=active_cert,
            certificate_chain=cert_chain,
            tls_telemetry=tls_telemetry,
            ct_log_entries=ct_entries,
            discovered_sans=discovered_sans,
            reuse_observations=reuse_obs,
            observations=findings,
            relationships=rels,
        )

        # 7. Record History Snapshot & Track Drift
        drift_records = self.history.record_snapshot(dossier)
        dossier.drift_records = drift_records

        return dossier

    async def bulk_assess(
        self,
        targets: Sequence[str],
        config: CertificateQueryConfig | None = None,
        concurrency: int = 5,
    ) -> list[CertificateDossier]:
        """Assess multiple targets concurrently with bounded semaphore."""
        sem = asyncio.Semaphore(concurrency)

        async def _bound(t: str) -> CertificateDossier:
            async with sem:
                return await self.assess_target(t, config)

        tasks = [_bound(t) for t in targets]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        dossiers: list[CertificateDossier] = []
        for r in results:
            if isinstance(r, CertificateDossier):
                dossiers.append(r)

        return dossiers

    def parse_pem(self, pem_str: str) -> CertificateRecord:
        """Parse raw certificate PEM."""
        return self.parser.parse_pem(pem_str)

    def list_cas(self) -> list[CertificateAuthoritySignature]:
        """List registered CA signatures."""
        return self.ca_reg.list_cas()


# Global singleton instance
certificate_service = CertificateIntelligenceService()
