"""ReconX Stage 29 — Virtual Host Multi-Signal Evidence Classifier.

Synthesizes DNS records, HTTP Host-header response differentials, TLS SNI certificates,
and CDN fronting signatures into an evidence-backed virtual host classification with
calibrated confidence metrics.
"""

from __future__ import annotations

import logging
from typing import Optional, Set

from reconx.core.vhost.dns_correlator import DnsCorrelationRecord
from reconx.core.vhost.models import (
    HostHeaderObservation,
    SniObservation,
    TlsSniStatus,
    VirtualHostClassification,
    VirtualHostComparisonReport,
    VirtualHostComparisonStatus,
)

logger = logging.getLogger("reconx.core.vhost.classifier")

KNOWN_CDN_SIGNATURES = {
    "cloudflare", "cloudfront", "akamai", "fastly", "imperva", "incapsula",
    "sucuri", "azureedge", "stackpath", "edgecast"
}


class VirtualHostClassifier:
    """Classifies virtual host relationships based on multi-vector reconnaissance evidence."""

    @staticmethod
    def is_cdn_fronted(
        host_obs: Optional[HostHeaderObservation],
        dns_rec: Optional[DnsCorrelationRecord],
    ) -> bool:
        """Evaluate if endpoint is fronted by a Content Delivery Network / reverse proxy."""
        if host_obs:
            server = host_obs.headers.get("server", "").lower()
            cf_ray = host_obs.headers.get("cf-ray")
            x_amz_cf_id = host_obs.headers.get("x-amz-cf-id")
            x_cache = host_obs.headers.get("x-cache", "").lower()

            if cf_ray or "cloudflare" in server:
                return True
            if x_amz_cf_id or "cloudfront" in server:
                return True
            for sig in KNOWN_CDN_SIGNATURES:
                if sig in server or sig in x_cache:
                    return True

        if dns_rec and dns_rec.cnames:
            for cname in dns_rec.cnames:
                cname_lower = cname.lower()
                for sig in KNOWN_CDN_SIGNATURES:
                    if sig in cname_lower:
                        return True

        return False

    @classmethod
    def classify(
        cls,
        candidate_hostname: str,
        target_ip: str,
        host_obs: Optional[HostHeaderObservation] = None,
        sni_obs: Optional[SniObservation] = None,
        comp_report: Optional[VirtualHostComparisonReport] = None,
        dns_rec: Optional[DnsCorrelationRecord] = None,
    ) -> tuple[VirtualHostClassification, float, str]:
        """Synthesize multi-source observations into classification, confidence, and explanation."""
        evidence_signals = []
        confidence = 0.50

        # Check for CDN fronting first
        if cls.is_cdn_fronted(host_obs, dns_rec):
            evidence_signals.append("CDN/Edge fronting signature detected")
            if comp_report and comp_report.comparison_status == VirtualHostComparisonStatus.DISTINCT_VHOST:
                return VirtualHostClassification.CDN_FRONTED, 0.90, "Virtual host routed via CDN/Edge infrastructure"
            return VirtualHostClassification.CDN_FRONTED, 0.85, "Target IP / service fronted by CDN"

        # Check canonical redirects
        if comp_report and comp_report.comparison_status == VirtualHostComparisonStatus.REDIRECT_TO_CANONICAL:
            target = comp_report.details.get("redirect_target", "")
            return VirtualHostClassification.CANONICAL_REDIRECT, 0.95, f"Redirects to canonical target: {target}"

        # Check errors / filtered
        if comp_report and comp_report.comparison_status == VirtualHostComparisonStatus.ERROR_OR_FILTERED:
            return VirtualHostClassification.REJECTED_OR_FILTERED, 0.90, "Server rejected or filtered candidate hostname"

        # Check SNI evidence
        sni_matched = sni_obs and sni_obs.sni_status in (TlsSniStatus.SNI_MATCH, TlsSniStatus.SNI_WILDCARD_MATCH)
        sni_fallback = sni_obs and sni_obs.sni_status == TlsSniStatus.SNI_FALLBACK

        # Check HTTP diff evidence
        http_distinct = comp_report and comp_report.comparison_status == VirtualHostComparisonStatus.DISTINCT_VHOST
        http_default = comp_report and comp_report.comparison_status == VirtualHostComparisonStatus.IDENTICAL_TO_DEFAULT

        # Check DNS evidence
        dns_matched = dns_rec and dns_rec.matches_target_ip
        shared_dns = dns_rec and len(dns_rec.shared_with_hostnames) > 0

        # Multi-signal decision matrix
        if sni_matched and http_distinct:
            confidence = 0.98 if dns_matched else 0.92
            return (
                VirtualHostClassification.SNI_DEPENDENT,
                confidence,
                "Both TLS SNI certificate match and distinct HTTP virtual host response observed"
            )

        if http_distinct:
            if sni_fallback:
                return (
                    VirtualHostClassification.HOST_HEADER_DEPENDENT,
                    0.88,
                    "Distinct HTTP virtual host observed despite TLS SNI fallback certificate"
                )
            confidence = 0.95 if dns_matched else 0.85
            return (
                VirtualHostClassification.HTTP_VHOST_OBSERVED,
                confidence,
                "Distinct HTTP application response observed for candidate Host header"
            )

        if sni_matched:
            confidence = 0.95 if dns_matched else 0.85
            return (
                VirtualHostClassification.HTTPS_SNI_OBSERVED,
                confidence,
                f"TLS certificate matches candidate hostname ({sni_obs.sni_status.value})"
            )

        if http_default:
            if dns_matched:
                if shared_dns:
                    return (
                        VirtualHostClassification.SHARED_IP,
                        0.85,
                        f"Resolves to target IP and shares address with {len(dns_rec.shared_with_hostnames)} other hostnames, but returns default web response"
                    )
                return (
                    VirtualHostClassification.DNS_ASSOCIATED,
                    0.80,
                    "Hostname resolves to target IP in DNS, but HTTP returns default host response"
                )
            return (
                VirtualHostClassification.DEFAULT_VHOST,
                0.80,
                "Returns identical response to server default virtual host"
            )

        if dns_matched:
            return (
                VirtualHostClassification.DNS_ASSOCIATED,
                0.75,
                "Candidate resolves to target IP in DNS (HTTP/TLS inconclusive)"
            )

        return VirtualHostClassification.UNKNOWN, 0.40, "Insufficient evidence to classify virtual host relationship"
