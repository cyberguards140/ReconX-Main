"""
ReconX Stage 13 — Multi-Resolver Answer Comparison Engine.
Compares DNS responses across heterogeneous resolvers, identifies answer divergences,
TTL variances, and classifies response discrepancies.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from reconx.core.dns.models import (
    AnswerComparisonClassification,
    DNSRecordType,
    DNSResponseCode,
    NormalizedDNSRecord,
    ResolverComparison,
)

logger = logging.getLogger("reconx.core.dns.comparison")


class AnswerComparisonEngine:
    """Analyzes and classifies answer divergences across distinct DNS resolvers."""

    @staticmethod
    def compare_answers(
        target: str,
        record_type: DNSRecordType,
        resolver_results: dict[str, list[NormalizedDNSRecord]],
        resolver_errors: dict[str, str] | None = None,
    ) -> ResolverComparison:
        """
        Compare answer sets and TTLs across multiple resolvers.
        """
        errors = resolver_errors or {}
        answers_by_resolver: dict[str, list[str]] = {}
        ttls_by_resolver: dict[str, int] = {}
        rcodes_by_resolver: dict[str, str] = {}

        for res, recs in resolver_results.items():
            vals = sorted(list({r.record_value for r in recs}))
            answers_by_resolver[res] = vals
            ttls_by_resolver[res] = min([r.ttl for r in recs]) if recs else 0
            rcodes_by_resolver[res] = recs[0].response_code.value if recs else (
                "ERROR" if res in errors else "NODATA"
            )

        discrepancy_details: list[str] = []
        has_discrepancy = False
        classification = AnswerComparisonClassification.IDENTICAL

        # Check for resolver errors
        if errors:
            classification = AnswerComparisonClassification.RESOLVER_FAILURE
            has_discrepancy = True
            for res, err in errors.items():
                discrepancy_details.append(f"Resolver {res} encountered error: {err}")

        # Check answer set equality
        unique_answer_sets = {tuple(v) for v in answers_by_resolver.values()}
        if len(unique_answer_sets) > 1:
            has_discrepancy = True
            classification = AnswerComparisonClassification.DIFFERENT_ANSWERS

            # Check if one is a subset (partial answers)
            sets_list = [set(v) for v in answers_by_resolver.values() if len(v) > 0]
            if len(sets_list) > 1:
                is_subset = False
                for i in range(len(sets_list)):
                    for j in range(len(sets_list)):
                        if i != j and sets_list[i].issubset(sets_list[j]) and sets_list[i] != sets_list[j]:
                            is_subset = True
                            break
                if is_subset:
                    classification = AnswerComparisonClassification.PARTIAL_ANSWERS

            for res, ans in answers_by_resolver.items():
                discrepancy_details.append(f"Resolver {res} answered: {ans}")

        # Check RCODE consistency
        unique_rcodes = set(rcodes_by_resolver.values())
        if len(unique_rcodes) > 1:
            has_discrepancy = True
            classification = AnswerComparisonClassification.DIFFERENT_RCODES
            discrepancy_details.append(
                f"RCODE mismatch across resolvers: {rcodes_by_resolver}"
            )

        # Check TTL variations
        valid_ttls = [ttl for ttl in ttls_by_resolver.values() if ttl > 0]
        if len(set(valid_ttls)) > 1 and not has_discrepancy:
            # Different TTLs but identical answers
            has_discrepancy = True
            classification = AnswerComparisonClassification.DIFFERENT_TTLS
            discrepancy_details.append(
                f"TTL variations detected: {ttls_by_resolver}"
            )

        return ResolverComparison(
            target=target,
            record_type=record_type,
            resolver_answers=answers_by_resolver,
            resolver_ttls=ttls_by_resolver,
            has_discrepancy=has_discrepancy,
            discrepancy_details=discrepancy_details,
            queried_at=datetime.now(timezone.utc),
        )


comparison_engine = AnswerComparisonEngine()
