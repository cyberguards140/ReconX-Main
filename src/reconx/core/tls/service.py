"""
ReconX Stage 21 — Master TLS Intelligence Service.
Coordinates TLS collection, cipher analysis, protocol negotiation, STARTTLS inspection,
cryptographic profiling, historical tracking, and multi-source correlation.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Optional

from reconx.core.tls.adapters.nmap_tls_adapter import nmap_tls_adapter
from reconx.core.tls.adapters.openssl_adapter import openssl_adapter
from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.collector import native_tls_collector
from reconx.core.tls.correlation import tls_correlation_engine
from reconx.core.tls.history import tls_history_tracker
from reconx.core.tls.models import (
    HostTLSDossier,
    TLSCipherSuite,
    TLSCollectionPlan,
    TLSComparison,
    TLSObservation,
)
from reconx.core.tls.planner import tls_planner
from reconx.core.tls.starttls import starttls_coordinator

logger = logging.getLogger("reconx.core.tls.service")


class TLSIntelligenceService:
    """Master service for TLS intelligence and cryptographic configuration analysis."""

    def __init__(self) -> None:
        self.collector = native_tls_collector
        self.history = tls_history_tracker
        self.ciphers = cipher_registry
        self.openssl = openssl_adapter
        self.nmap = nmap_tls_adapter
        self.starttls = starttls_coordinator

    async def inspect_endpoint(
        self,
        host: str,
        port: int = 443,
        sni_hostname: Optional[str] = None,
        tool: str = "auto",
        allow_private: bool = False,
    ) -> TLSObservation:
        """
        Inspect TLS configuration for a single endpoint.
        """
        native_obs = await self.collector.collect(
            host=host,
            port=port,
            sni_hostname=sni_hostname,
            allow_private=allow_private,
        )

        openssl_res = None
        if tool in ("auto", "openssl") and self.openssl.is_available() and native_obs.target_ip != "0.0.0.0":
            openssl_res = await self.openssl.probe(
                ip=native_obs.target_ip,
                port=port,
                sni_hostname=sni_hostname,
            )

        nmap_ciphers = None
        if tool == "nmap" and self.nmap.is_available() and native_obs.target_ip != "0.0.0.0":
            nmap_ciphers = await self.nmap.run_scan(target=native_obs.target_ip, port=port)

        consensus = tls_correlation_engine.correlate_endpoint(
            native_obs=native_obs,
            openssl_result=openssl_res,
            nmap_ciphers=nmap_ciphers,
        )
        return consensus

    async def inspect_target(
        self,
        target: str,
        ports: Optional[List[int]] = None,
        sni_hostname: Optional[str] = None,
        tool: str = "auto",
        allow_private: bool = False,
    ) -> HostTLSDossier:
        """
        Inspect TLS across all target ports and return a complete HostTLSDossier.
        """
        plan = tls_planner.create_plan(
            target=target,
            ports=ports,
            allow_private=allow_private,
        )

        observations: List[TLSObservation] = []
        for host, p in plan.endpoints:
            obs = await self.inspect_endpoint(
                host=host,
                port=p,
                sni_hostname=sni_hostname,
                tool=tool,
                allow_private=allow_private,
            )
            observations.append(obs)

        dossier = tls_correlation_engine.build_host_dossier(target=target, observations=observations)
        self.history.record_dossier(dossier)
        return dossier

    async def inspect_from_services(
        self,
        services_inventory: List[Dict[str, Any]],
        allow_private: bool = False,
    ) -> HostTLSDossier:
        """
        Conduct TLS intelligence for services identified as TLS-enabled in Stage 19/20.
        """
        target = "services_inventory"
        observations: List[TLSObservation] = []

        for svc in services_inventory:
            host = svc.get("host") or svc.get("target") or "localhost"
            port = int(svc.get("port", 443))
            is_tls = svc.get("is_tls", True) or svc.get("service") in ("https", "ssl", "tls")

            if is_tls:
                target = host
                obs = await self.inspect_endpoint(
                    host=host,
                    port=port,
                    allow_private=allow_private,
                )
                observations.append(obs)

        dossier = tls_correlation_engine.build_host_dossier(target=target, observations=observations)
        self.history.record_dossier(dossier)
        return dossier

    async def probe_starttls(
        self,
        host: str,
        port: int,
        protocol: str = "smtp",
        sni_hostname: Optional[str] = None,
    ) -> TLSObservation:
        """
        Conduct protocol-specific STARTTLS upgrade and return a TLSObservation.
        """
        clean_host = host.strip().lower().rstrip(".")
        clean_proto = protocol.lower().strip()
        start_res, peer_cert, neg_ver, neg_ciph = await self.starttls.probe_starttls(
            ip=clean_host,
            port=port,
            protocol=clean_proto,
            sni_hostname=sni_hostname,
        )

        cipher_details = cipher_registry.get_by_name(neg_ciph) if neg_ciph else None
        chain = [peer_cert] if peer_cert else []

        obs_id = TLSObservation.compute_id(clean_host, port, neg_ver, neg_ciph)
        return TLSObservation(
            observation_id=obs_id,
            target_host=clean_host,
            target_ip=clean_host,
            port=port,
            sni_hostname=sni_hostname or clean_host,
            negotiated_protocol=neg_ver,
            negotiated_cipher=neg_ciph,
            cipher_suite_details=cipher_details,
            leaf_certificate=peer_cert,
            certificate_chain=chain,
            starttls=start_res,
            confidence_score=1.00 if start_res.tls_negotiated else 0.50,
            confidence_tier="CONFIRMED" if start_res.tls_negotiated else "MEDIUM",
            confidence_rationale=f"STARTTLS upgrade on {clean_proto.upper()}",
            source_tool=f"starttls_{clean_proto}",
            observed_at=datetime.now(timezone.utc),
            error_message=start_res.error_message,
        )

    def compare_dossiers(
        self,
        baseline: HostTLSDossier,
        current: HostTLSDossier,
    ) -> List[TLSComparison]:
        """Compare two dossiers across endpoints to identify configuration drift."""
        comparisons: List[TLSComparison] = []
        base_map = {f"{o.target_host}:{o.port}": o for o in baseline.observations}
        curr_map = {f"{o.target_host}:{o.port}": o for o in current.observations}

        for ep, curr_obs in curr_map.items():
            base_obs = base_map.get(ep)
            if base_obs:
                cmp_res = self.history.compare_observations(base_obs, curr_obs)
                comparisons.append(cmp_res)
            else:
                comparisons.append(
                    TLSComparison(
                        endpoint=ep,
                        transition_type="NEW_ENDPOINT",
                        previous_observed_at=None,
                        current_observed_at=curr_obs.observed_at,
                        details="Endpoint newly discovered in current scan",
                    )
                )
        return comparisons

    def get_history(self, target: str) -> List[HostTLSDossier]:
        """Retrieve historical dossiers."""
        return self.history.get_history(target)

    def list_ciphers(self) -> List[TLSCipherSuite]:
        """List registered cipher suites."""
        return self.ciphers.list_all()

    def list_tools(self) -> List[Dict[str, Any]]:
        """List available TLS discovery adapters and execution status."""
        return [
            {
                "tool_id": "native_tls_collector",
                "name": "Native Async TLS Prober",
                "installed": True,
                "version": "ReconX Native 3.0",
                "type": "native",
                "status": "ready",
            },
            {
                "tool_id": "openssl_s_client",
                "name": "OpenSSL CLI Inspector",
                "installed": self.openssl.is_available(),
                "version": "OpenSSL 3.0",
                "type": "cli_adapter",
                "status": "ready" if self.openssl.is_available() else "missing",
            },
            {
                "tool_id": "nmap_ssl_scripts",
                "name": "Nmap SSL Enumeration (ssl-enum-ciphers)",
                "installed": self.nmap.is_available(),
                "version": "7.94SVN",
                "type": "cli_adapter",
                "status": "ready" if self.nmap.is_available() else "missing",
            },
        ]


tls_service = TLSIntelligenceService()
