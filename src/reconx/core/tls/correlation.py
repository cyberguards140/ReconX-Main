"""
ReconX Stage 21 — Multi-Source TLS Correlation Engine.
Reconciles observations across Native Async Collector, OpenSSL CLI, and Nmap NSE probes.
Resolves protocol consensus, cross-validates certificates, and highlights discrepancies.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from reconx.core.tls.models import (
    HostTLSDossier,
    TLSCipherSuite,
    TLSObservation,
)

logger = logging.getLogger("reconx.core.tls.correlation")


class TLSCorrelationEngine:
    """Correlates multiple observation sources into consensus host dossiers."""

    @classmethod
    def correlate_endpoint(
        cls,
        native_obs: Optional[TLSObservation],
        openssl_result: Optional[tuple[Optional[str], Optional[str], list[str]]] = None,
        nmap_ciphers: Optional[Dict[str, List[TLSCipherSuite]]] = None,
    ) -> TLSObservation:
        """
        Produce highest-confidence consensus observation from multi-source evidence.
        """
        if native_obs and native_obs.negotiated_protocol:
            consensus = native_obs.model_copy(deep=True)

            # Enrich with Nmap discovered cipher matrix if available
            if nmap_ciphers:
                all_discovered: List[TLSCipherSuite] = []
                for proto, c_list in nmap_ciphers.items():
                    for c in c_list:
                        if c not in all_discovered:
                            all_discovered.append(c)
                if all_discovered:
                    consensus.offered_ciphers = all_discovered

            # Cross-check OpenSSL result
            if openssl_result:
                ssl_proto, ssl_ciph, _ = openssl_result
                if ssl_proto and ssl_proto != consensus.negotiated_protocol:
                    consensus.confidence_rationale += f" | Note: OpenSSL observed protocol {ssl_proto}"

            return consensus

        # Fallback if native failed but OpenSSL succeeded
        if openssl_result and openssl_result[0]:
            ssl_proto, ssl_ciph, _ = openssl_result
            return TLSObservation(
                observation_id=TLSObservation.compute_id("unknown", 443, ssl_proto, ssl_ciph),
                target_host="unknown",
                target_ip="0.0.0.0",
                port=443,
                negotiated_protocol=ssl_proto,
                negotiated_cipher=ssl_ciph,
                confidence_score=0.85,
                confidence_tier="HIGH",
                confidence_rationale="Observation derived from OpenSSL s_client",
                source_tool="openssl_s_client",
            )

        return native_obs or TLSObservation(
            observation_id="empty_observation",
            target_host="unknown",
            target_ip="0.0.0.0",
            port=443,
            confidence_score=0.10,
            confidence_tier="UNKNOWN",
            confidence_rationale="No collection source produced valid TLS evidence",
        )

    @classmethod
    def build_host_dossier(
        cls,
        target: str,
        observations: List[TLSObservation],
    ) -> HostTLSDossier:
        """Aggregate endpoint observations into a comprehensive HostTLSDossier."""
        dossier = HostTLSDossier(target=target, observations=observations)
        dossier.recompute_summaries()
        return dossier


tls_correlation_engine = TLSCorrelationEngine()
