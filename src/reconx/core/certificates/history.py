"""
ReconX Stage 17 — Historical Certificate Intelligence & Drift Detection.
Tracks temporal changes in certificate deployment, key rotations, issuer migrations,
and renewal lifecycles across investigated targets.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.certificates.models import (
    CertificateChangeRecord,
    CertificateDossier,
    CertificateRecord,
)

logger = logging.getLogger("reconx.core.certificates.history")


class CertificateHistoryManager:
    """Manages historical certificate snapshots and detects deployment configuration drift."""

    def __init__(self) -> None:
        self._history_cache: dict[str, list[CertificateDossier]] = {}

    def record_snapshot(self, dossier: CertificateDossier) -> list[CertificateChangeRecord]:
        """
        Record a new certificate dossier snapshot and return detected configuration drift records.
        """
        clean_target = dossier.target.strip().lower().rstrip(".")
        previous_snapshots = self._history_cache.get(clean_target, [])

        changes: list[CertificateChangeRecord] = []
        if previous_snapshots and dossier.active_certificate:
            last_dossier = previous_snapshots[-1]
            if last_dossier.active_certificate:
                changes = self.compare_certificates(
                    target=clean_target,
                    old_cert=last_dossier.active_certificate,
                    new_cert=dossier.active_certificate,
                )

        if clean_target not in self._history_cache:
            self._history_cache[clean_target] = []
        self._history_cache[clean_target].append(dossier)

        return changes

    def get_history(self, target: str) -> list[CertificateDossier]:
        """Retrieve historical certificate snapshots for a target."""
        clean_target = target.strip().lower().rstrip(".")
        return list(self._history_cache.get(clean_target, []))

    def compare_certificates(
        self,
        target: str,
        old_cert: CertificateRecord,
        new_cert: CertificateRecord,
    ) -> list[CertificateChangeRecord]:
        """
        Compare two active certificates for the same endpoint and detect configuration drift.
        """
        changes: list[CertificateChangeRecord] = []

        if old_cert.fingerprint_sha256 == new_cert.fingerprint_sha256:
            return []

        # 1. Certificate Renewal
        if new_cert.not_after > old_cert.not_after and (
            old_cert.subject_cn == new_cert.subject_cn
        ):
            changes.append(
                CertificateChangeRecord(
                    target=target,
                    change_type="CERTIFICATE_RENEWED",
                    previous_fingerprint=old_cert.fingerprint_sha256,
                    new_fingerprint=new_cert.fingerprint_sha256,
                    details={
                        "old_not_after": old_cert.not_after.isoformat(),
                        "new_not_after": new_cert.not_after.isoformat(),
                        "days_extended": (new_cert.not_after - old_cert.not_after).days,
                    },
                )
            )

        # 2. Issuer Migration
        if old_cert.issuer_dn != new_cert.issuer_dn:
            changes.append(
                CertificateChangeRecord(
                    target=target,
                    change_type="ISSUER_CHANGED",
                    previous_fingerprint=old_cert.fingerprint_sha256,
                    new_fingerprint=new_cert.fingerprint_sha256,
                    details={
                        "previous_issuer": old_cert.issuer_cn or old_cert.issuer_dn,
                        "new_issuer": new_cert.issuer_cn or new_cert.issuer_dn,
                    },
                )
            )

        # 3. Public Key Rotation
        if (
            old_cert.public_key_bits != new_cert.public_key_bits
            or old_cert.public_key_algorithm != new_cert.public_key_algorithm
        ):
            changes.append(
                CertificateChangeRecord(
                    target=target,
                    change_type="KEY_SPECIFICATION_CHANGED",
                    previous_fingerprint=old_cert.fingerprint_sha256,
                    new_fingerprint=new_cert.fingerprint_sha256,
                    details={
                        "previous_alg": old_cert.public_key_algorithm,
                        "previous_bits": old_cert.public_key_bits,
                        "new_alg": new_cert.public_key_algorithm,
                        "new_bits": new_cert.public_key_bits,
                    },
                )
            )

        # 4. SAN Entries Modification
        old_sans = {s.normalized_value for s in old_cert.san_entries}
        new_sans = {s.normalized_value for s in new_cert.san_entries}
        added_sans = new_sans - old_sans
        removed_sans = old_sans - new_sans

        if added_sans or removed_sans:
            changes.append(
                CertificateChangeRecord(
                    target=target,
                    change_type="SAN_ENTRIES_MODIFIED",
                    previous_fingerprint=old_cert.fingerprint_sha256,
                    new_fingerprint=new_cert.fingerprint_sha256,
                    details={
                        "added_sans": sorted(list(added_sans)),
                        "removed_sans": sorted(list(removed_sans)),
                    },
                )
            )

        return changes


# Global singleton instance
cert_history_manager = CertificateHistoryManager()
