"""
ReconX Stage 10 — Subdomain Confidence & Quality Assessment Engine.
Computes multi-factor evidence-based confidence scores and exposes transparent rationales.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.subdomains.models import DiscoveredSubdomainRecord

logger = logging.getLogger("reconx.core.subdomains.confidence")


class ConfidenceScorer:
    """Evaluates multi-factor discovery confidence based on source independence, DNS, and history."""

    def score_records(self, records: Sequence[DiscoveredSubdomainRecord]) -> None:
        """Score all discovered records in-place and populate confidence_score and rationale."""
        for rec in records:
            self.score_single(rec)

    def score_single(self, rec: DiscoveredSubdomainRecord) -> None:
        """Compute score, level, and rationale for a single record."""
        rationale: list[str] = []
        score = 0.50

        # 1. Base score from source weights
        source_weights = [d.get("confidence_weight", 0.80) for d in rec.source_details]
        max_weight = max(source_weights) if source_weights else 0.70
        score = max_weight
        rationale.append(f"Base reliability from highest-weighted source: {max_weight:.2f}")

        # 2. Source independence bonus
        unique_sources = len(rec.sources)
        if unique_sources >= 3:
            score = min(1.0, score + 0.15)
            rationale.append(f"Observed across {unique_sources} independent sources (+0.15)")
        elif unique_sources == 2:
            score = min(1.0, score + 0.08)
            rationale.append(f"Corroborated across 2 sources (+0.08)")

        # 3. DNS resolution validation
        if rec.dns_validation_status == "RESOLVABLE" and rec.resolved_ips:
            score = min(1.0, score + 0.15)
            rationale.append("Confirmed actively resolvable via live DNS A/AAAA queries (+0.15)")
        elif rec.dns_validation_status == "NON_RESOLVABLE":
            score = max(0.20, score - 0.20)
            rationale.append("Failed live DNS resolution (NXDOMAIN or NoAnswer) (-0.20)")

        # 4. Wildcard penalty
        if rec.is_wildcard_associated:
            score = max(0.15, score - 0.35)
            rationale.append("Associated with confirmed wildcard DNS response (-0.35)")

        # 5. Historical persistence
        if rec.historical_match:
            score = min(1.0, score + 0.05)
            rationale.append("Consistent with prior historical observations in project (+0.05)")

        # Determine qualitative level
        if score >= 0.95:
            level = "CONFIRMED"
        elif score >= 0.80:
            level = "HIGH"
        elif score >= 0.55:
            level = "MEDIUM"
        elif score >= 0.30:
            level = "LOW"
        else:
            level = "INFERRED"

        rec.confidence_score = round(score, 2)
        rec.confidence_level = level
        rec.confidence_rationale = rationale


# Global singleton instance
confidence_scorer = ConfidenceScorer()
