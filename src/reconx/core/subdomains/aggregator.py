"""
ReconX Stage 10 — Subdomain Result Aggregator & Deduplication Engine.
Normalizes, validates target scope, deduplicates across sources, and preserves
independent discovery provenance and timestamps.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Sequence

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.scope import is_restricted_target_address
from reconx.core.subdomains.models import (
    DiscoveredSubdomainRecord,
    RawSubdomainFinding,
)

logger = logging.getLogger("reconx.core.subdomains.aggregator")


class SubdomainAggregator:
    """Aggregates raw collector observations into canonical, deduplicated records with full provenance."""

    def aggregate(
        self,
        raw_findings: Sequence[RawSubdomainFinding],
        root_domain: str,
    ) -> tuple[dict[str, DiscoveredSubdomainRecord], int, int]:
        """
        Aggregate raw findings into unique canonical records.
        Returns:
            (records_dict, invalid_count, out_of_scope_count)
        """
        records: dict[str, DiscoveredSubdomainRecord] = {}
        invalid_count = 0
        out_of_scope_count = 0

        target_zone = (root_domain or "").strip().lower().rstrip(".")

        for finding in raw_findings:
            raw_val = (finding.raw_domain or "").strip()
            if not raw_val:
                invalid_count += 1
                continue

            # Check scope on raw string
            if is_restricted_target_address(raw_val):
                out_of_scope_count += 1
                continue

            # Normalize via Public Suffix List normalizer
            norm = domain_normalizer.normalize(raw_val)
            canonical = norm.normalized_domain

            if not norm.is_valid_syntax or not canonical:
                invalid_count += 1
                continue

            # Verify target zone membership
            if target_zone and not (canonical.endswith(f".{target_zone}") or canonical == target_zone):
                out_of_scope_count += 1
                continue

            # Extract subdomain prefix
            sub_label = norm.subdomain

            obs_detail = {
                "source_id": finding.source_id,
                "source_name": finding.source_name,
                "source_type": finding.source_type.value,
                "confidence_weight": finding.confidence_weight,
                "observed_at": finding.discovered_at.isoformat(),
                "evidence": finding.raw_evidence,
            }

            if canonical not in records:
                records[canonical] = DiscoveredSubdomainRecord(
                    canonical_domain=canonical,
                    root_domain=norm.root_domain or target_zone,
                    subdomain_label=sub_label,
                    observed_forms=[raw_val],
                    sources=[finding.source_name],
                    source_details=[obs_detail],
                    first_seen=finding.discovered_at,
                    last_seen=finding.discovered_at,
                )
            else:
                existing = records[canonical]
                if raw_val not in existing.observed_forms:
                    existing.observed_forms.append(raw_val)
                if finding.source_name not in existing.sources:
                    existing.sources.append(finding.source_name)
                existing.source_details.append(obs_detail)

                if finding.discovered_at < existing.first_seen:
                    existing.first_seen = finding.discovered_at
                if finding.discovered_at > existing.last_seen:
                    existing.last_seen = finding.discovered_at

        return records, invalid_count, out_of_scope_count


# Global singleton instance
subdomain_aggregator = SubdomainAggregator()
