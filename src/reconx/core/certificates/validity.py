"""
ReconX Stage 17 — Certificate Validity & Expiry Monitoring Engine.
Audits certificate lifespans, calculates remaining validity days against configurable
thresholds (90, 60, 30, 14, 7 days), and detects renewals and replacements.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Sequence

from reconx.core.certificates.models import CertificateRecord

logger = logging.getLogger("reconx.core.certificates.validity")


class CertificateValidityMonitor:
    """Audits certificate validity intervals, expiration risk, and renewal lifecycle."""

    DEFAULT_THRESHOLDS = [7, 14, 30, 60, 90]

    def audit_validity(self, cert: CertificateRecord, threshold_days: int = 30) -> dict[str, Any]:
        """
        Evaluate certificate validity against the specified threshold.
        """
        now = datetime.now(timezone.utc)
        is_expired = now > cert.not_after
        is_not_yet_valid = now < cert.not_before
        days_left = (cert.not_after - now).days if not is_expired else 0

        # Classify expiry urgency tier
        if is_expired:
            tier = "EXPIRED"
        elif days_left <= 7:
            tier = "CRITICAL_7_DAYS"
        elif days_left <= 14:
            tier = "URGENT_14_DAYS"
        elif days_left <= 30:
            tier = "WARNING_30_DAYS"
        elif days_left <= 90:
            tier = "WATCH_90_DAYS"
        else:
            tier = "HEALTHY"

        is_expiring_soon = not is_expired and days_left <= threshold_days

        return {
            "fingerprint_sha256": cert.fingerprint_sha256,
            "subject_cn": cert.subject_cn,
            "not_before": cert.not_before,
            "not_after": cert.not_after,
            "days_until_expiry": days_left,
            "is_expired": is_expired,
            "is_not_yet_valid": is_not_yet_valid,
            "is_currently_valid": not is_expired and not is_not_yet_valid,
            "is_expiring_soon": is_expiring_soon,
            "expiry_tier": tier,
            "threshold_days_evaluated": threshold_days,
        }

    def detect_renewal(
        self,
        old_cert: CertificateRecord,
        new_cert: CertificateRecord,
    ) -> bool:
        """
        Determine if new_cert is a renewal or replacement for old_cert.
        Criteria: Same Subject CN (or matching SANs) and new_cert has a later not_after.
        """
        if old_cert.fingerprint_sha256 == new_cert.fingerprint_sha256:
            return False

        same_subject = (
            old_cert.subject_cn
            and new_cert.subject_cn
            and old_cert.subject_cn.lower() == new_cert.subject_cn.lower()
        )
        old_sans = {s.normalized_value for s in old_cert.san_entries}
        new_sans = {s.normalized_value for s in new_cert.san_entries}
        shared_sans = bool(old_sans & new_sans)

        is_later = new_cert.not_after > old_cert.not_after

        return (same_subject or shared_sans) and is_later


# Global singleton instance
validity_monitor = CertificateValidityMonitor()
