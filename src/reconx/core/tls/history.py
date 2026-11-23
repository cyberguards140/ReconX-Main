"""
ReconX Stage 21 — Historical TLS Configuration Comparison & Temporal Drift Engine.
Tracks longitudinal changes in TLS endpoints, protocol versions, negotiated ciphers,
certificate renewals, certificate expirations, chain modifications, and ALPN negotiation.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Dict, List, Optional

from reconx.core.tls.models import (
    HostTLSDossier,
    TLSComparison,
    TLSObservation,
)

logger = logging.getLogger("reconx.core.tls.history")


class TLSHistoryTracker:
    """Tracks and compares TLS intelligence observations over time."""

    def __init__(self) -> None:
        self._history_store: Dict[str, List[HostTLSDossier]] = {}

    def record_dossier(self, dossier: HostTLSDossier) -> None:
        """Store host dossier in history."""
        target = dossier.target.lower().strip()
        if target not in self._history_store:
            self._history_store[target] = []
        self._history_store[target].append(dossier)

    def get_history(self, target: str) -> List[HostTLSDossier]:
        """Retrieve historical dossiers for a target."""
        return self._history_store.get(target.lower().strip(), [])

    def compare_observations(
        self,
        baseline: TLSObservation,
        current: TLSObservation,
    ) -> TLSComparison:
        """
        Compute granular transition state between two endpoint observations.
        """
        endpoint = f"{current.target_host}:{current.port}"
        changes: dict[str, any] = {}

        # 1. Protocol changed
        if baseline.negotiated_protocol != current.negotiated_protocol:
            changes["protocol"] = {
                "previous": baseline.negotiated_protocol,
                "current": current.negotiated_protocol,
            }

        # 2. Cipher changed
        if baseline.negotiated_cipher != current.negotiated_cipher:
            changes["cipher"] = {
                "previous": baseline.negotiated_cipher,
                "current": current.negotiated_cipher,
            }

        # 3. Certificate renewed or changed
        b_fp = baseline.leaf_certificate.fingerprint_sha256 if baseline.leaf_certificate else None
        c_fp = current.leaf_certificate.fingerprint_sha256 if current.leaf_certificate else None
        if b_fp and c_fp and b_fp != c_fp:
            changes["certificate"] = {
                "previous_fingerprint": b_fp,
                "current_fingerprint": c_fp,
                "previous_expiry": baseline.leaf_certificate.not_after.isoformat() if baseline.leaf_certificate else None,
                "current_expiry": current.leaf_certificate.not_after.isoformat() if current.leaf_certificate else None,
            }

        # 4. Expiry state changed
        b_exp = baseline.leaf_certificate.is_expired if baseline.leaf_certificate else False
        c_exp = current.leaf_certificate.is_expired if current.leaf_certificate else False
        if not b_exp and c_exp:
            changes["expired"] = True

        # 5. ALPN changed
        b_alpn = baseline.alpn_result.negotiated if baseline.alpn_result else None
        c_alpn = current.alpn_result.negotiated if current.alpn_result else None
        if b_alpn != c_alpn:
            changes["alpn"] = {
                "previous": b_alpn,
                "current": c_alpn,
            }

        # Classify primary transition
        if "expired" in changes:
            ttype = "CERT_EXPIRED"
            details = "Certificate transitioned from valid to expired"
        elif "certificate" in changes:
            ttype = "CERT_RENEWED"
            details = f"Certificate replaced (New fingerprint: {c_fp[:16]}...)"
        elif "protocol" in changes:
            ttype = "TLS_VERSION_CHANGED"
            details = f"Protocol changed from {baseline.negotiated_protocol} to {current.negotiated_protocol}"
        elif "cipher" in changes:
            ttype = "CIPHER_CHANGED"
            details = f"Cipher suite changed from {baseline.negotiated_cipher} to {current.negotiated_cipher}"
        elif "alpn" in changes:
            ttype = "ALPN_CHANGED"
            details = f"Negotiated ALPN protocol changed from {b_alpn} to {c_alpn}"
        else:
            ttype = "UNCHANGED"
            details = "No cryptographic or certificate configuration changes detected"

        return TLSComparison(
            endpoint=endpoint,
            transition_type=ttype,
            previous_observed_at=baseline.observed_at,
            current_observed_at=current.observed_at,
            changes=changes,
            details=details,
        )


tls_history_tracker = TLSHistoryTracker()
