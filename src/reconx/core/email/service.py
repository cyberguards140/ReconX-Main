"""
ReconX Stage 16 — Email Intelligence Master Service.
Orchestrates end-to-end email infrastructure discovery, policy analysis, provider attribution,
telemetry gathering, posture scoring, relationship building, and historical state tracking.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Sequence

from reconx.core.email.dkim import DKIMSelectorDiscoveryEngine, dkim_selector_discovery_engine
from reconx.core.email.dmarc import DMARCAnalyzer, dmarc_analyzer
from reconx.core.email.history import EmailHistoryManager, email_history_manager
from reconx.core.email.models import (
    DKIMKeyInfo,
    DMARCPolicyInfo,
    EmailInfrastructureDossier,
    EmailPostureSummary,
    EmailQueryConfig,
    MTASTSPolicyInfo,
    MXHostInfo,
    SMTPServerTelemetry,
    SPFPolicyInfo,
    TLSRPTReportInfo,
)
from reconx.core.email.mta_sts import MTASTSAnalyzer, mta_sts_analyzer
from reconx.core.email.mx import MXIntelligenceAnalyzer, mx_intelligence_analyzer
from reconx.core.email.posture import EmailPostureEvaluator, email_posture_evaluator
from reconx.core.email.providers import MailProviderCatalogue, mail_provider_catalogue
from reconx.core.email.relationships import EmailRelationshipBuilder, email_relationship_builder
from reconx.core.email.smtp import SMTPTelemetryCollector, smtp_telemetry_collector
from reconx.core.email.spf import SPFAnalyzer, spf_analyzer

logger = logging.getLogger("reconx.core.email.service")


class EmailIntelligenceService:
    """Master orchestrator for email reconnaissance, security posture auditing, and intelligence correlation."""

    def __init__(
        self,
        mx_analyzer: MXIntelligenceAnalyzer | None = None,
        spf_evaluator: SPFAnalyzer | None = None,
        dmarc_evaluator: DMARCAnalyzer | None = None,
        dkim_engine: DKIMSelectorDiscoveryEngine | None = None,
        mta_sts_engine: MTASTSAnalyzer | None = None,
        smtp_prober: SMTPTelemetryCollector | None = None,
        provider_catalog: MailProviderCatalogue | None = None,
        posture_evaluator: EmailPostureEvaluator | None = None,
        relationship_builder: EmailRelationshipBuilder | None = None,
        history_mgr: EmailHistoryManager | None = None,
    ) -> None:
        self.mx_analyzer = mx_analyzer or mx_intelligence_analyzer
        self.spf_evaluator = spf_evaluator or spf_analyzer
        self.dmarc_evaluator = dmarc_evaluator or dmarc_analyzer
        self.dkim_engine = dkim_engine or dkim_selector_discovery_engine
        self.mta_sts_engine = mta_sts_engine or mta_sts_analyzer
        self.smtp_prober = smtp_prober or smtp_telemetry_collector
        self.provider_catalog = provider_catalog or mail_provider_catalogue
        self.posture_evaluator = posture_evaluator or email_posture_evaluator
        self.relationship_builder = relationship_builder or email_relationship_builder
        self.history_mgr = history_mgr or email_history_manager

    async def assess_domain(
        self,
        domain: str,
        config: EmailQueryConfig | None = None,
    ) -> EmailInfrastructureDossier:
        """
        Execute comprehensive email infrastructure reconnaissance and posture assessment for a single domain.
        """
        cfg = config or EmailQueryConfig()
        clean_domain = domain.strip().lower().rstrip(".")
        start_time = time.perf_counter()

        # Update analyzers with operator config if custom nameservers/timeouts provided
        if cfg.nameservers or cfg.timeout != 3.0:
            mx_analyzer = MXIntelligenceAnalyzer(timeout=cfg.timeout, nameservers=cfg.nameservers)
            spf_evaluator = SPFAnalyzer(timeout=cfg.timeout, nameservers=cfg.nameservers, max_depth=cfg.max_spf_depth)
            dmarc_evaluator = DMARCAnalyzer(timeout=cfg.timeout, nameservers=cfg.nameservers)
            dkim_engine = DKIMSelectorDiscoveryEngine(timeout=cfg.timeout, nameservers=cfg.nameservers)
            mta_sts_engine = MTASTSAnalyzer(timeout=cfg.timeout, nameservers=cfg.nameservers)
        else:
            mx_analyzer = self.mx_analyzer
            spf_evaluator = self.spf_evaluator
            dmarc_evaluator = self.dmarc_evaluator
            dkim_engine = self.dkim_engine
            mta_sts_engine = self.mta_sts_engine

        # 1. Concurrently launch core DNS queries
        mx_task = mx_analyzer.analyze(clean_domain)
        spf_task = spf_evaluator.analyze(clean_domain, enable_recursion=cfg.enable_spf_recursion)
        dmarc_task = dmarc_evaluator.analyze(clean_domain, check_external_auth=True)
        dkim_task = (
            dkim_engine.discover_selectors(
                clean_domain,
                selectors=cfg.custom_dkim_selectors,
                max_selectors=cfg.max_dkim_selectors,
            )
            if cfg.enable_dkim_discovery
            else asyncio.sleep(0, result=[])
        )
        mta_sts_task = (
            mta_sts_engine.analyze_mta_sts(clean_domain, fetch_policy=cfg.enable_mta_sts_fetch)
            if cfg.enable_mta_sts_fetch
            else asyncio.sleep(0, result=MTASTSPolicyInfo())
        )
        tls_rpt_task = mta_sts_engine.analyze_tls_rpt(clean_domain)

        mx_res, spf_res, dmarc_res, dkim_res, mta_sts_res, tls_rpt_res = await asyncio.gather(
            mx_task, spf_task, dmarc_task, dkim_task, mta_sts_task, tls_rpt_task, return_exceptions=True
        )

        mx_hosts: list[MXHostInfo] = mx_res if isinstance(mx_res, list) else []
        spf_policy: SPFPolicyInfo | None = spf_res if isinstance(spf_res, SPFPolicyInfo) else None
        dmarc_policy: DMARCPolicyInfo | None = dmarc_res if isinstance(dmarc_res, DMARCPolicyInfo) else None
        dkim_keys: list[DKIMKeyInfo] = dkim_res if isinstance(dkim_res, list) else []
        mta_sts: MTASTSPolicyInfo | None = mta_sts_res if isinstance(mta_sts_res, MTASTSPolicyInfo) else None
        tls_rpt: TLSRPTReportInfo | None = tls_rpt_res if isinstance(tls_rpt_res, TLSRPTReportInfo) else None

        # 2. Opt-in SMTP Telemetry Handshake (strictly default OFF)
        smtp_telemetry: list[SMTPServerTelemetry] = []
        if cfg.enable_smtp_probe and mx_hosts:
            probe_tasks = []
            for mx in mx_hosts[:3]:  # Limit to top 3 preference MX hosts
                for ip in mx.ipv4_addresses[:1]:
                    for port in cfg.smtp_ports:
                        probe_tasks.append(
                            self.smtp_prober.probe_host(
                                host=mx.hostname,
                                ip=ip,
                                port=port,
                                collect_banner=cfg.smtp_banner_collection,
                            )
                        )
            if probe_tasks:
                probe_results = await asyncio.gather(*probe_tasks, return_exceptions=True)
                for pr in probe_results:
                    if isinstance(pr, SMTPServerTelemetry):
                        smtp_telemetry.append(pr)

        # 3. Provider Attribution
        mx_hostnames = [m.hostname for m in mx_hosts if not m.is_null_mx]
        spf_includes = spf_policy.includes if spf_policy else []
        identified_provider_objs = self.provider_catalog.identify_all(
            mx_hosts=mx_hostnames,
            spf_includes=spf_includes,
        )
        identified_providers = [p.name for p in identified_provider_objs]

        # 4. Security Posture Scoring & Findings
        posture_summary, findings = self.posture_evaluator.evaluate(
            domain=clean_domain,
            mx_hosts=mx_hosts,
            spf_policy=spf_policy,
            dmarc_policy=dmarc_policy,
            dkim_keys=dkim_keys,
            mta_sts=mta_sts,
            tls_rpt=tls_rpt,
        )

        # 5. Graph Relationships
        relationships = self.relationship_builder.build_relationships(
            domain=clean_domain,
            mx_hosts=mx_hosts,
            spf_policy=spf_policy,
            dmarc_policy=dmarc_policy,
            dkim_keys=dkim_keys,
            mta_sts=mta_sts,
        )

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        dossier = EmailInfrastructureDossier(
            domain=clean_domain,
            duration_ms=duration_ms,
            mx_hosts=mx_hosts,
            spf_policy=spf_policy,
            dmarc_policy=dmarc_policy,
            dkim_keys=dkim_keys,
            mta_sts=mta_sts,
            tls_rpt=tls_rpt,
            smtp_telemetry=smtp_telemetry,
            identified_providers=identified_providers,
            findings=findings,
            posture_summary=posture_summary,
            relationships=relationships,
        )

        # Record snapshot in history manager
        self.history_mgr.record_snapshot(dossier)

        return dossier

    async def bulk_assess(
        self,
        domains: Sequence[str],
        config: EmailQueryConfig | None = None,
        concurrency: int = 5,
    ) -> list[EmailInfrastructureDossier]:
        """
        Assess multiple domains in parallel with bounded concurrency.
        """
        sem = asyncio.Semaphore(concurrency)

        async def _bound(d: str) -> EmailInfrastructureDossier:
            async with sem:
                return await self.assess_domain(d, config)

        tasks = [_bound(d) for d in domains]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        dossiers: list[EmailInfrastructureDossier] = []
        for r in results:
            if isinstance(r, EmailInfrastructureDossier):
                dossiers.append(r)

        return dossiers


# Global singleton instance
email_intelligence_service = EmailIntelligenceService()
