"""
ReconX Stage 17 — Certificate Reuse & Shared Infrastructure Analyzer.
Discovers identical certificates and public keys deployed across multiple hostnames,
IP endpoints, or services, distinguishing CDN/shared hosting from common organizational control.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.certificates.models import (
    CertificateRecord,
    CertificateReuseObservation,
    TLSHandshakeTelemetry,
)

logger = logging.getLogger("reconx.core.certificates.reuse")


class CertificateReuseAnalyzer:
    """Analyzes certificate reuse across discovered endpoints and network infrastructure."""

    def analyze_telemetry_batch(
        self,
        telemetry_list: Sequence[TLSHandshakeTelemetry],
    ) -> list[CertificateReuseObservation]:
        """
        Group TLS handshakes by certificate SHA-256 fingerprint to identify shared deployments.
        """
        groups: dict[str, dict[str, Any]] = {}

        for t in telemetry_list:
            if not t.peer_certificate:
                continue

            fp = t.peer_certificate.fingerprint_sha256
            if fp not in groups:
                groups[fp] = {
                    "fingerprint": fp,
                    "subject_cn": t.peer_certificate.subject_cn,
                    "hostnames": set(),
                    "ips": set(),
                    "ports": set(),
                }

            groups[fp]["hostnames"].add(t.target_host)
            if t.sni_hostname:
                groups[fp]["hostnames"].add(t.sni_hostname)
            groups[fp]["ips"].add(t.target_ip)
            groups[fp]["ports"].add(t.port)

        results: list[CertificateReuseObservation] = []
        for fp, data in groups.items():
            hostnames = sorted(list(data["hostnames"]))
            ips = sorted(list(data["ips"]))
            ports = sorted(list(data["ports"]))

            is_multi_ip = len(ips) > 1
            is_multi_host = len(hostnames) > 1

            if is_multi_ip or is_multi_host:
                results.append(
                    CertificateReuseObservation(
                        fingerprint_sha256=fp,
                        subject_cn=data["subject_cn"],
                        hostnames=hostnames,
                        ip_addresses=ips,
                        ports=ports,
                        is_shared_across_ips=is_multi_ip,
                        is_shared_across_domains=is_multi_host,
                    )
                )

        return results


# Global singleton instance
reuse_analyzer = CertificateReuseAnalyzer()
