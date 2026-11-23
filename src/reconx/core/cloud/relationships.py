"""
ReconX Stage 15 — Cloud Infrastructure Relationship Builder.
Extracts topological graph relationships connecting Domains, IPs, Cloud Providers,
CDN Reverse Proxies, and Cloud Services for ingestion into Stage 7 UnifiedIngestionPipeline.
"""

from __future__ import annotations

import logging
from typing import Any

from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudServiceCategory,
    InfrastructureRole,
)
from reconx.core.intelligence.enums import RelationshipType

logger = logging.getLogger("reconx.core.cloud.relationships")


class CloudRelationshipBuilder:
    """Builds topological graph edges for cloud and infrastructure assets."""

    @staticmethod
    def extract_relationships(classification: CloudAssetClassification) -> list[dict[str, Any]]:
        """
        Extract graph relationship dictionaries from a cloud asset classification.
        """
        edges: list[dict[str, Any]] = []
        target = classification.target
        primary_prov = classification.primary_provider
        prov_name = classification.provider_name

        if not primary_prov or primary_prov == "unknown":
            return edges

        # 1. Target -> Primary Cloud Provider (HOSTS / HOSTED_ON)
        # Using RelationshipType.HOSTS with provider as source or target
        edges.append({
            "source": prov_name,
            "target": target,
            "type": RelationshipType.HOSTS.value,
            "confidence": classification.confidence_score,
            "description": f"Provider {prov_name} hosts infrastructure for {target}",
        })

        # 2. CDN Reverse Proxy relationship
        if InfrastructureRole.CDN_REVERSE_PROXY in classification.infrastructure_roles:
            edges.append({
                "source": target,
                "target": prov_name,
                "type": "FRONTED_BY_CDN",
                "confidence": 0.95,
                "description": f"Target {target} is fronted by CDN reverse proxy {prov_name}",
            })

        # 3. Object Storage service relationship
        if CloudServiceCategory.OBJECT_STORAGE in classification.service_categories:
            edges.append({
                "source": target,
                "target": f"{prov_name}_ObjectStorage",
                "type": "USES_STORAGE",
                "confidence": 0.90,
                "description": f"Target {target} points to cloud object storage service",
            })

        # 4. Target -> Associated IPs (RESOLVES_TO)
        for ip in classification.associated_ips:
            if ip != target:
                edges.append({
                    "source": target,
                    "target": ip,
                    "type": RelationshipType.RESOLVES_TO.value,
                    "confidence": 1.0,
                    "description": f"Target {target} resolves to IP {ip}",
                })

        # 5. Target -> CNAME targets
        for cname in classification.associated_cnames:
            edges.append({
                "source": target,
                "target": cname,
                "type": "CNAME_POINTS_TO",
                "confidence": 1.0,
                "description": f"Target {target} delegates via CNAME to {cname}",
            })

        return edges


cloud_relationship_builder = CloudRelationshipBuilder()
