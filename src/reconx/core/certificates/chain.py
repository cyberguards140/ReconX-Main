"""
ReconX Stage 17 — Certificate Chain & Hierarchy Analyzer.
Analyzes trust paths, intermediate certificates, chain ordering, missing intermediates,
and self-signed root certificate boundaries.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.certificates.models import CertificateRecord

logger = logging.getLogger("reconx.core.certificates.chain")


class CertificateChainAnalyzer:
    """Analyzes certificate chains, trust hierarchies, and intermediate dependencies."""

    def analyze_chain(
        self,
        chain: Sequence[CertificateRecord],
    ) -> dict[str, Any]:
        """
        Evaluate full certificate chain ordering, intermediate completeness, and expiry.
        """
        if not chain:
            return {
                "chain_length": 0,
                "is_complete": False,
                "has_self_signed_root": False,
                "has_expired_intermediates": False,
                "missing_intermediates": True,
                "chain_order_valid": False,
                "observations": ["No certificates provided in chain."],
            }

        leaf = chain[0]
        intermediates = list(chain[1:])
        observations: list[str] = []

        has_self_signed = any(c.is_self_signed for c in chain)
        has_expired = any(c.is_expired for c in chain)

        if has_expired:
            observations.append("One or more certificates in the trust chain have expired.")

        # Check chain ordering: chain[i].issuer_dn should match chain[i+1].subject_dn
        chain_order_valid = True
        missing_intermediates = False

        for i in range(len(chain) - 1):
            curr = chain[i]
            next_cert = chain[i + 1]
            if curr.issuer_dn != next_cert.subject_dn:
                chain_order_valid = False
                observations.append(
                    f"Chain ordering mismatch at depth {i}: '{curr.issuer_cn}' does not match next subject '{next_cert.subject_cn}'."
                )

        # If last cert is not self-signed, root is missing from server-supplied chain
        last_cert = chain[-1]
        if not last_cert.is_self_signed and len(chain) == 1:
            missing_intermediates = True
            observations.append("Only leaf certificate supplied; intermediates omitted by server.")

        return {
            "chain_length": len(chain),
            "leaf_subject_cn": leaf.subject_cn,
            "leaf_issuer_cn": leaf.issuer_cn,
            "has_self_signed_root": has_self_signed,
            "has_expired_intermediates": has_expired,
            "missing_intermediates": missing_intermediates,
            "chain_order_valid": chain_order_valid,
            "observations": observations,
        }


# Global singleton instance
chain_analyzer = CertificateChainAnalyzer()
