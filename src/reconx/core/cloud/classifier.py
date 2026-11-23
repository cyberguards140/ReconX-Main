"""
ReconX Stage 15 — Cloud & Infrastructure Classifier.
Correlates IP datasets, DNS CNAME chains, nameservers, ASN mappings, and HTTP header
telemetry to classify cloud hosting, CDN edge delivery, and service categories.
Enforces multi-role attribution separation between infrastructure operator and tenant owner.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Optional

from reconx.core.cloud.catalogue import cloud_catalogue
from reconx.core.cloud.datasets import cloud_dataset_manager
from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudEvidenceItem,
    CloudEvidenceType,
    CloudProviderCategory,
    CloudServiceCategory,
    ConfidenceBand,
    InfrastructureRole,
)
from reconx.core.cloud.patterns import pattern_matcher

logger = logging.getLogger("reconx.core.cloud.classifier")

# HTTP Header Signature Map for passive verification
HTTP_HEADER_SIGNATURES = [
    ("cf-ray", "cloudflare", CloudServiceCategory.CDN_EDGE_DELIVERY, "Cloudflare Edge Ray ID Header"),
    ("cf-cache-status", "cloudflare", CloudServiceCategory.CDN_EDGE_DELIVERY, "Cloudflare Cache Header"),
    ("x-amz-cf-id", "aws", CloudServiceCategory.CDN_EDGE_DELIVERY, "Amazon CloudFront Edge ID Header"),
    ("x-amz-request-id", "aws", CloudServiceCategory.CLOUD_INFRASTRUCTURE, "Amazon Web Services Request ID"),
    ("x-azure-ref", "azure", CloudServiceCategory.CDN_EDGE_DELIVERY, "Azure Front Door Reference Header"),
    ("x-fastly-request-id", "fastly", CloudServiceCategory.CDN_EDGE_DELIVERY, "Fastly Edge Request ID Header"),
    ("x-github-request-id", "github_pages", CloudServiceCategory.STATIC_WEB, "GitHub Pages Request ID"),
    ("x-vercel-id", "vercel", CloudServiceCategory.APPLICATION_PLATFORM, "Vercel Edge Deployment ID"),
    ("x-nf-request-id", "netlify", CloudServiceCategory.APPLICATION_PLATFORM, "Netlify Edge Request ID"),
]


class CloudInfrastructureClassifier:
    """Classifies cloud hosting, CDN platforms, and infrastructure service categories."""

    def __init__(self) -> None:
        self.catalogue = cloud_catalogue
        self.dataset_manager = cloud_dataset_manager
        self.pattern_matcher = pattern_matcher

    def classify(
        self,
        target: str,
        ips: list[str] | None = None,
        cnames: list[str] | None = None,
        ns_records: list[str] | None = None,
        asns: list[int] | None = None,
        http_headers: dict[str, str] | None = None,
    ) -> CloudAssetClassification:
        """
        Synthesize multi-vector technical evidence to produce an explainable cloud classification.
        """
        clean_target = (target or "").strip().lower()
        supporting_evidence: list[CloudEvidenceItem] = []
        conflicting_evidence: list[CloudEvidenceItem] = []

        all_ips = list(ips or [])
        # If target itself is an IP address
        if not all_ips and ("." in clean_target or ":" in clean_target):
            # Check if clean_target is an IP
            import ipaddress
            try:
                ipaddress.ip_address(clean_target)
                all_ips.append(clean_target)
            except ValueError:
                pass

        target_type = "ip" if (all_ips and clean_target in all_ips) else "domain"

        # -------------------------------------------------------------------
        # 1. Official Cloud IP Range Dataset Lookups
        # -------------------------------------------------------------------
        for ip in all_ips:
            ip_match = self.dataset_manager.match_ip(ip)
            if ip_match:
                supporting_evidence.append(CloudEvidenceItem(
                    evidence_type=CloudEvidenceType.OFFICIAL_IP_RANGE,
                    indicator=f"{ip} in {ip_match.cidr}",
                    provider_id=ip_match.provider_id,
                    weight=1.0,
                    service_hint=CloudServiceCategory.CDN_EDGE_DELIVERY if ip_match.service == "CLOUDFRONT" else (
                        CloudServiceCategory.VIRTUAL_MACHINE if ip_match.service == "EC2" else None
                    ),
                    details=f"Official published range: service={ip_match.service or 'ANY'} region={ip_match.region or 'ANY'}",
                ))

        # -------------------------------------------------------------------
        # 2. Hostname & CNAME Pattern Matching
        # -------------------------------------------------------------------
        all_hostnames = [clean_target] + list(cnames or [])
        for host in all_hostnames:
            cname_ev = self.pattern_matcher.match_hostname_or_cname(host)
            supporting_evidence.extend(cname_ev)

        # -------------------------------------------------------------------
        # 3. Authoritative Nameserver (NS) Delegation Matching
        # -------------------------------------------------------------------
        for ns in (ns_records or []):
            ns_ev = self.pattern_matcher.match_nameserver(ns)
            if ns_ev:
                supporting_evidence.append(ns_ev)

        # -------------------------------------------------------------------
        # 4. ASN Registry Attribution
        # -------------------------------------------------------------------
        for asn in (asns or []):
            prov = self.catalogue.find_by_asn(asn)
            if prov:
                supporting_evidence.append(CloudEvidenceItem(
                    evidence_type=CloudEvidenceType.ASN_ATTRIBUTION,
                    indicator=f"AS{asn}",
                    provider_id=prov.provider_id,
                    weight=0.85,
                    details=f"Autonomous system AS{asn} registered to {prov.name}",
                ))

        # -------------------------------------------------------------------
        # 5. HTTP Response Header Fingerprinting
        # -------------------------------------------------------------------
        if http_headers:
            headers_lower = {k.lower(): v.lower() for k, v in http_headers.items()}
            for hdr_key, prov_id, s_cat, desc in HTTP_HEADER_SIGNATURES:
                if hdr_key in headers_lower:
                    supporting_evidence.append(CloudEvidenceItem(
                        evidence_type=CloudEvidenceType.HTTP_HEADER,
                        indicator=f"{hdr_key}: {headers_lower[hdr_key]}",
                        provider_id=prov_id,
                        weight=0.90,
                        service_hint=s_cat,
                        details=desc,
                    ))

            # Inspect 'server' header
            server_val = headers_lower.get("server", "")
            if "cloudflare" in server_val:
                supporting_evidence.append(CloudEvidenceItem(
                    evidence_type=CloudEvidenceType.HTTP_HEADER,
                    indicator=f"server: {server_val}",
                    provider_id="cloudflare",
                    weight=0.90,
                    service_hint=CloudServiceCategory.CDN_EDGE_DELIVERY,
                    details="Cloudflare Server Banner",
                ))

        # -------------------------------------------------------------------
        # 6. Provider Synthesis & Conflict Resolution
        # -------------------------------------------------------------------
        provider_weights: dict[str, float] = {}
        for ev in supporting_evidence:
            provider_weights[ev.provider_id] = provider_weights.get(ev.provider_id, 0.0) + ev.weight

        detected_providers = sorted(list(provider_weights.keys()), key=lambda p: provider_weights[p], reverse=True)

        primary_provider = None
        provider_name = "Unknown"
        provider_category = CloudProviderCategory.UNKNOWN
        service_categories: set[CloudServiceCategory] = set()
        infrastructure_roles: set[InfrastructureRole] = set()

        if detected_providers:
            primary_provider = detected_providers[0]
            prov_def = self.catalogue.get_provider(primary_provider)
            if prov_def:
                provider_name = prov_def.name
                provider_category = prov_def.category

            # Collect service hints
            for ev in supporting_evidence:
                if ev.service_hint and ev.service_hint != CloudServiceCategory.UNKNOWN:
                    service_categories.add(ev.service_hint)

            # Assign infrastructure roles
            for ev in supporting_evidence:
                if ev.evidence_type == CloudEvidenceType.OFFICIAL_IP_RANGE:
                    infrastructure_roles.add(InfrastructureRole.IP_ALLOCATION_HOLDER)
                    infrastructure_roles.add(InfrastructureRole.HOSTING_INFRASTRUCTURE)
                elif ev.evidence_type == CloudEvidenceType.ASN_ATTRIBUTION:
                    infrastructure_roles.add(InfrastructureRole.NETWORK_OPERATOR)
                    infrastructure_roles.add(InfrastructureRole.ROUTING_ORIGIN)
                elif ev.evidence_type == CloudEvidenceType.NS_PATTERN:
                    infrastructure_roles.add(InfrastructureRole.DNS_HOST)
                elif ev.evidence_type in (CloudEvidenceType.CNAME_PATTERN, CloudEvidenceType.HTTP_HEADER):
                    if ev.service_hint == CloudServiceCategory.CDN_EDGE_DELIVERY:
                        infrastructure_roles.add(InfrastructureRole.CDN_REVERSE_PROXY)
                    elif ev.service_hint in (CloudServiceCategory.APPLICATION_PLATFORM, CloudServiceCategory.STATIC_WEB):
                        infrastructure_roles.add(InfrastructureRole.HOSTING_INFRASTRUCTURE)

            # Check for multi-provider conflicts (e.g. AWS CNAME vs GCP IP)
            if len(detected_providers) > 1:
                # If there are 2 providers of the same category, e.g. AWS and GCP
                p1_cat = self.catalogue.get_provider(detected_providers[0]).category
                p2_cat = self.catalogue.get_provider(detected_providers[1]).category
                if p1_cat == CloudProviderCategory.CLOUD_INFRASTRUCTURE and p2_cat == CloudProviderCategory.CLOUD_INFRASTRUCTURE:
                    # Divergent hosting infrastructure evidence
                    conflicting_evidence = [ev for ev in supporting_evidence if ev.provider_id == detected_providers[1]]

        # -------------------------------------------------------------------
        # 7. Confidence Band & Explanation
        # -------------------------------------------------------------------
        confidence_band = ConfidenceBand.UNKNOWN
        score = 0.0
        reasons: list[str] = []

        if not supporting_evidence:
            confidence_band = ConfidenceBand.UNKNOWN
            score = 0.0
            reasons.append("No cloud or hosting provider signatures detected")
        elif conflicting_evidence:
            confidence_band = ConfidenceBand.CONFLICTING
            score = 0.50
            reasons.append(f"Conflicting provider evidence observed between {detected_providers[0]} and {detected_providers[1]}")
        else:
            has_official_ip = any(ev.evidence_type == CloudEvidenceType.OFFICIAL_IP_RANGE for ev in supporting_evidence)
            has_cname = any(ev.evidence_type == CloudEvidenceType.CNAME_PATTERN for ev in supporting_evidence)
            has_asn = any(ev.evidence_type == CloudEvidenceType.ASN_ATTRIBUTION for ev in supporting_evidence)
            has_http = any(ev.evidence_type == CloudEvidenceType.HTTP_HEADER for ev in supporting_evidence)

            if has_official_ip:
                confidence_band = ConfidenceBand.CONFIRMED_DATASET_MATCH
                score = 0.98
                reasons.append(f"Confirmed match against official {provider_name} published IP range dataset")
            elif (has_cname and (has_asn or has_http)) or (has_asn and has_http):
                confidence_band = ConfidenceBand.STRONGLY_SUPPORTED
                score = 0.90
                reasons.append(f"Multi-source corroboration ({len(supporting_evidence)} independent signals) confirms {provider_name}")
            elif has_cname or has_asn or has_http:
                confidence_band = ConfidenceBand.PROBABLE_ASSOCIATION
                score = 0.75
                reasons.append(f"High-fidelity pattern match indicates {provider_name}")
            else:
                confidence_band = ConfidenceBand.POSSIBLE_ASSOCIATION
                score = 0.45
                reasons.append(f"Weak signal suggests {provider_name}")

        explanation = "; ".join(reasons)

        return CloudAssetClassification(
            target=clean_target,
            target_type=target_type,
            primary_provider=primary_provider,
            provider_name=provider_name,
            provider_category=provider_category,
            detected_providers=detected_providers,
            service_categories=sorted(list(service_categories), key=lambda x: x.value),
            infrastructure_roles=sorted(list(infrastructure_roles), key=lambda x: x.value),
            confidence_band=confidence_band,
            confidence_score=round(score, 2),
            confidence_explanation=explanation,
            supporting_evidence=supporting_evidence,
            conflicting_evidence=conflicting_evidence,
            associated_ips=all_ips,
            associated_cnames=list(cnames or []),
        )


cloud_classifier = CloudInfrastructureClassifier()
