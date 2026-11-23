"""
ReconX Stage 17 — Subject Alternative Name (SAN) Intelligence & Scope Enforcement.
Extracts, normalizes, and classifies SAN entries. Crucially enforces the boundary that
discovered SANs enrich the intelligence graph but never automatically expand active scan scope.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Sequence

from reconx.core.certificates.models import SANEntry, SANRelationship, SANType
from reconx.core.domain.normalizer import domain_normalizer

logger = logging.getLogger("reconx.core.certificates.san")


class SANIntelligenceAnalyzer:
    """Classifies SAN domain relationships while enforcing strict reconnaissance scope boundaries."""

    def classify_san(self, raw_value: str, target_domain: str) -> SANEntry:
        """
        Classify a single SAN entry against the target investigated domain.
        """
        val_clean = raw_value.strip().lower().rstrip(".")
        clean_target = target_domain.strip().lower().rstrip(".")

        # Check for IP SAN
        try:
            ipaddress.ip_address(val_clean)
            return SANEntry(
                san_type=SANType.IP,
                value=raw_value,
                normalized_value=val_clean,
                relationship=SANRelationship.IP_SAN,
                is_in_authorized_scope=False,
            )
        except ValueError:
            pass

        # Check for Wildcard
        is_wildcard = val_clean.startswith("*.")
        effective_domain = val_clean[2:] if is_wildcard else val_clean

        # Validate syntax using domain_normalizer
        norm = domain_normalizer.normalize(effective_domain)
        if not norm.is_valid_syntax:
            return SANEntry(
                san_type=SANType.DNS,
                value=raw_value,
                normalized_value=effective_domain,
                is_wildcard=is_wildcard,
                relationship=SANRelationship.INVALID_SYNTAX,
                is_in_authorized_scope=False,
            )

        # Relationship evaluation
        if is_wildcard:
            if effective_domain == clean_target or clean_target.endswith(f".{effective_domain}"):
                rel = SANRelationship.WILDCARD_COVERAGE
            else:
                rel = SANRelationship.UNKNOWN_EXTERNAL
        elif effective_domain == clean_target:
            rel = SANRelationship.EXACT_MATCH
        elif effective_domain.endswith(f".{clean_target}"):
            rel = SANRelationship.SUBDOMAIN
        else:
            rel = SANRelationship.UNKNOWN_EXTERNAL

        return SANEntry(
            san_type=SANType.DNS,
            value=raw_value,
            normalized_value=effective_domain,
            is_wildcard=is_wildcard,
            relationship=rel,
            is_in_authorized_scope=False,  # Enforce strict boundary: NEVER auto-authorize!
        )

    def extract_from_names(self, names: Sequence[str], target_domain: str) -> list[SANEntry]:
        """
        Deduplicate and classify a list of candidate names.
        """
        seen: set[str] = set()
        results: list[SANEntry] = []

        for name in names:
            clean = name.strip().lower().rstrip(".")
            if not clean or clean in seen:
                continue
            seen.add(clean)
            results.append(self.classify_san(clean, target_domain))

        return results


# Global singleton instance
san_analyzer = SANIntelligenceAnalyzer()
