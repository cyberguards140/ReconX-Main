"""
ReconX Stage 20 — Explainable Version Confidence & Disclosure Evaluator.
Computes deterministic confidence tiers, numerical scores, and disclosure states
based on evidence provenance, protocol verification, and header masking.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.versions.models import (
    NormalizedVersion,
    VersionConfidence,
    VersionDisclosureState,
)

logger = logging.getLogger("reconx.core.versions.confidence")


class VersionConfidenceEvaluator:
    """Calculates explainable confidence ratings and disclosure states for version observations."""

    @classmethod
    def evaluate(
        cls,
        product: Optional[str],
        version: Optional[str],
        normalized_version: Optional[NormalizedVersion],
        banner: Optional[str],
        detection_method: str = "native_banner",
        is_masked: bool = False,
    ) -> tuple[VersionConfidence, float, VersionDisclosureState, str]:
        """
        Evaluate evidence and return (confidence_enum, score, disclosure_state, rationale).
        """
        if not product or product.lower() in ("unknown", "unknown product"):
            return (
                VersionConfidence.UNKNOWN,
                0.10,
                VersionDisclosureState.UNKNOWN,
                "Insufficient evidence to determine service product or version.",
            )

        # Product is known, check version
        if not version or version.lower() in ("unknown", "none", ""):
            # Version is masked or suppressed
            return (
                VersionConfidence.HIGH if is_masked else VersionConfidence.MEDIUM,
                0.85 if is_masked else 0.60,
                VersionDisclosureState.MASKED,
                f"Product '{product}' confirmed from server response, but specific software version is suppressed or masked.",
            )

        # Both product and version are present
        has_semantic = normalized_version.is_semantic if normalized_version else False
        has_distro = bool(normalized_version.distribution_suffix) if normalized_version else False

        if detection_method in ("protocol_handshake", "banner_parsed", "native_banner"):
            if has_semantic or has_distro or (normalized_version and normalized_version.major is not None):
                return (
                    VersionConfidence.CONFIRMED,
                    1.00,
                    VersionDisclosureState.EXPLICIT,
                    f"Explicit version '{version}' directly disclosed in authoritative server response banner.",
                )
            return (
                VersionConfidence.HIGH,
                0.85,
                VersionDisclosureState.EXPLICIT,
                f"Version '{version}' disclosed in server banner without strict semantic packaging.",
            )

        if detection_method == "nmap_sv":
            return (
                VersionConfidence.CONFIRMED,
                1.00,
                VersionDisclosureState.EXPLICIT,
                f"High-fidelity version '{version}' verified by Nmap service engine probe.",
            )

        if detection_method == "header_analysis":
            return (
                VersionConfidence.HIGH,
                0.85,
                VersionDisclosureState.EXPLICIT,
                f"Version '{version}' identified from HTTP response header analysis.",
            )

        return (
            VersionConfidence.MEDIUM,
            0.60,
            VersionDisclosureState.INFERRED,
            f"Version '{version}' inferred from preliminary evidence.",
        )
