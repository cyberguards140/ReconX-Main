"""
ReconX Stage 13 — Resolution Confidence Scoring Engine.
Generates transparent, evidence-backed confidence scores with explainable reasons.
"""

from __future__ import annotations

import logging
from typing import Any

from reconx.core.dns.models import ResolutionConfidence

logger = logging.getLogger("reconx.core.dns.confidence")


class ResolutionConfidenceCalculator:
    """Calculates objective confidence metrics for DNS resolution outcomes."""

    @staticmethod
    def calculate(
        has_answers: bool,
        multi_resolver_agreement: bool = False,
        is_authoritative: bool = False,
        is_wildcard: bool = False,
        has_historical_continuity: bool = False,
        is_cached: bool = False,
    ) -> ResolutionConfidence:
        """
        Derives an explainable confidence score between 0.0 and 1.0 based on evidence.
        """
        if not has_answers:
            return ResolutionConfidence(
                score=0.0,
                reasons=["No resource records returned"],
                multi_resolver_agreement=False,
                is_authoritative=False,
                is_wildcard=is_wildcard,
                has_historical_continuity=has_historical_continuity,
            )

        score = 0.4  # Baseline for valid query response
        reasons: list[str] = ["Live DNS query returned valid resource records"]

        if multi_resolver_agreement:
            score += 0.25
            reasons.append("Answer verified identically across multiple independent resolvers")

        if is_authoritative:
            score += 0.15
            reasons.append("Response authenticated directly from authoritative nameserver (AA flag)")

        if not is_wildcard:
            score += 0.1
            reasons.append("Confirmed unique hostname distinct from wildcard DNS baseline")
        else:
            score -= 0.3
            reasons.append("Answer matches domain wildcard baseline (potential false positive)")

        if has_historical_continuity:
            score += 0.1
            reasons.append("Historical continuity confirmed across multiple scan sessions")

        if is_cached:
            reasons.append("Served from bounded in-memory cache within TTL validity window")

        final_score = max(0.0, min(1.0, round(score, 2)))

        return ResolutionConfidence(
            score=final_score,
            reasons=reasons,
            multi_resolver_agreement=multi_resolver_agreement,
            is_authoritative=is_authoritative,
            is_wildcard=is_wildcard,
            has_historical_continuity=has_historical_continuity,
        )


confidence_calculator = ResolutionConfidenceCalculator()
