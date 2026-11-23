"""ReconX Stage 29 — Virtual Host Cross-Stage Correlation Engine.

Correlates virtual host observations with historical archive metadata (Stage 27),
certificate SANs (Stage 17), subdomains (Stage 10), and cloud/ASN infrastructure
(Stages 14-15) to detect hosting drift, multi-tenancy, and infrastructure shifts.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field

from reconx.core.vhost.models import (
    VirtualHostClassification,
    VirtualHostObservation,
    VirtualHostRelationship,
)

logger = logging.getLogger("reconx.core.vhost.correlation")


class HostingDriftRecord(BaseModel):
    """Represents detected drift between historical presence and current virtual host behavior."""
    hostname: str
    target_ip: str
    historical_sources: List[str] = Field(default_factory=list)
    current_classification: VirtualHostClassification
    is_drift_detected: bool = False
    drift_type: str = "none"  # "decommissioned", "new_active", "persistent", "shifted_ip"
    confidence: float = 1.0
    details: Dict[str, Any] = Field(default_factory=dict)


class VirtualHostCorrelationEngine:
    """Correlates virtual host findings across ReconX historical, network, and cloud intelligence."""

    @classmethod
    def correlate_with_history(
        cls,
        current_observations: List[VirtualHostObservation],
        historical_hostnames: Optional[List[str]] = None,
        archive_urls: Optional[List[str]] = None,
    ) -> List[HostingDriftRecord]:
        """Compare current observations against known historical archive hostnames."""
        history_set: Set[str] = set()
        if historical_hostnames:
            history_set.update(h.lower().strip() for h in historical_hostnames if h.strip())

        if archive_urls:
            for u in archive_urls:
                try:
                    from urllib.parse import urlparse
                    p = urlparse(u)
                    if p.hostname:
                        history_set.add(p.hostname.lower().strip())
                except Exception:
                    pass

        drift_records: List[HostingDriftRecord] = []

        for obs in current_observations:
            host_norm = obs.candidate_hostname.lower().strip()
            was_historical = host_norm in history_set

            drift = HostingDriftRecord(
                hostname=host_norm,
                target_ip=obs.target_ip,
                current_classification=obs.classification,
                historical_sources=["web_archive"] if was_historical else [],
            )

            if was_historical:
                if obs.classification in (
                    VirtualHostClassification.REJECTED_OR_FILTERED,
                    VirtualHostClassification.DEFAULT_VHOST,
                    VirtualHostClassification.UNKNOWN,
                ):
                    drift.is_drift_detected = True
                    drift.drift_type = "decommissioned_or_dangling"
                    drift.details["description"] = (
                        "Hostname exists in historical web archive but returns default "
                        "or error response on current target IP."
                    )
                elif obs.is_distinct_vhost:
                    drift.is_drift_detected = False
                    drift.drift_type = "persistent"
                    drift.details["description"] = "Historically known virtual host remains actively hosted."
            else:
                if obs.is_distinct_vhost:
                    drift.is_drift_detected = True
                    drift.drift_type = "new_active"
                    drift.details["description"] = (
                        "Distinct virtual host observed currently without prior historical archive record."
                    )

            drift_records.append(drift)

        return drift_records

    @classmethod
    def build_relationships(
        cls,
        observations: List[VirtualHostObservation],
        session_id: str,
    ) -> List[VirtualHostRelationship]:
        """Convert verified virtual host observations into structured entity relationships."""
        relationships: List[VirtualHostRelationship] = []

        for obs in observations:
            # We record relationships for verified active virtual hosts, shared IPs, or CDN fronting
            if obs.classification in (
                VirtualHostClassification.HTTP_VHOST_OBSERVED,
                VirtualHostClassification.HTTPS_SNI_OBSERVED,
                VirtualHostClassification.SNI_DEPENDENT,
                VirtualHostClassification.HOST_HEADER_DEPENDENT,
                VirtualHostClassification.CDN_FRONTED,
                VirtualHostClassification.SHARED_IP,
                VirtualHostClassification.DNS_ASSOCIATED,
            ):
                evidence = {
                    "source": obs.source.value,
                    "confidence": obs.confidence,
                    "scheme": obs.scheme,
                    "status_code": obs.host_header_obs.status_code if obs.host_header_obs else None,
                    "title": obs.host_header_obs.title if obs.host_header_obs else None,
                    "sni_status": obs.sni_obs.sni_status.value if obs.sni_obs else None,
                    "cert_subject": obs.sni_obs.certificate_subject if obs.sni_obs else None,
                    "notes": obs.notes,
                }

                relationships.append(
                    VirtualHostRelationship(
                        session_id=session_id,
                        target_ip=obs.target_ip,
                        target_port=obs.target_port,
                        hostname=obs.candidate_hostname,
                        relationship_type=obs.classification,
                        confidence=obs.confidence,
                        evidence=evidence,
                    )
                )

        return relationships
