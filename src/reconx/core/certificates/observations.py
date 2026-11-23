"""
ReconX Stage 17 — Certificate Observation & Findings Engine.
Produces factual, evidence-grounded security observations and defects across the 4 standard
severity tiers (INFORMATIONAL, CONFIGURATION_OBSERVATION, POTENTIAL_WEAKNESS, CONFIRMED_DEFECT).
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.certificates.models import (
    CertificateObservation,
    CertificateRecord,
    FindingSeverity,
    TLSHandshakeTelemetry,
)

logger = logging.getLogger("reconx.core.certificates.observations")


class CertificateObservationEngine:
    """Evaluates certificates and TLS handshakes to generate structured technical findings."""

    def evaluate(
        self,
        target: str,
        cert: CertificateRecord | None,
        telemetry: TLSHandshakeTelemetry | None,
        chain_info: dict[str, Any] | None = None,
        expiry_threshold_days: int = 30,
    ) -> list[CertificateObservation]:
        """
        Produce structured observations based on certificate and TLS handshake properties.
        """
        clean_target = target.strip().lower().rstrip(".")
        findings: list[CertificateObservation] = []

        if not cert and not telemetry:
            return findings

        # 1. TLS Handshake Verification Outcome
        if telemetry:
            if not telemetry.verification_success:
                findings.append(
                    CertificateObservation(
                        observation_id=f"OBS-CERT-VERIFY-FAILED-{clean_target}",
                        title="TLS Certificate Verification Failed",
                        severity=FindingSeverity.CONFIRMED_DEFECT,
                        affected_asset=f"{clean_target}:{telemetry.port}",
                        description=f"TLS handshake failed certificate validation: {telemetry.verification_error}",
                        technical_evidence=f"Endpoint {telemetry.target_ip}:{telemetry.port}, error: {telemetry.verification_error}",
                        remediation_guidance="Ensure a valid, untrusted-warning-free certificate issued by a recognized CA is installed.",
                    )
                )

        if not cert:
            return findings

        # 2. Expiry Observations
        if cert.is_expired:
            findings.append(
                CertificateObservation(
                    observation_id=f"OBS-CERT-EXPIRED-{clean_target}",
                    title="Active Certificate Has Expired",
                    severity=FindingSeverity.CONFIRMED_DEFECT,
                    affected_asset=clean_target,
                    description=f"The certificate expired on {cert.not_after.strftime('%Y-%m-%d %H:%M:%S UTC')}.",
                    technical_evidence=f"SHA-256: {cert.fingerprint_sha256}, NotAfter: {cert.not_after.isoformat()}",
                    remediation_guidance="Renew and deploy an active certificate immediately to restore secure client access.",
                )
            )
        elif cert.days_until_expiry <= expiry_threshold_days:
            sev = FindingSeverity.CONFIRMED_DEFECT if cert.days_until_expiry <= 7 else FindingSeverity.POTENTIAL_WEAKNESS
            findings.append(
                CertificateObservation(
                    observation_id=f"OBS-CERT-EXPIRING-SOON-{clean_target}",
                    title=f"Certificate Expiring Soon ({cert.days_until_expiry} days remaining)",
                    severity=sev,
                    affected_asset=clean_target,
                    description=f"The certificate will expire on {cert.not_after.strftime('%Y-%m-%d')} ({cert.days_until_expiry} days left).",
                    technical_evidence=f"Expires at: {cert.not_after.isoformat()} (Threshold: {expiry_threshold_days} days)",
                    remediation_guidance="Initiate certificate renewal cycle before expiration to avoid service interruption.",
                )
            )

        # 3. Cryptographic Strength
        if cert.public_key_bits and cert.public_key_bits < 2048 and cert.public_key_algorithm == "RSA":
            findings.append(
                CertificateObservation(
                    observation_id=f"OBS-CERT-WEAK-KEY-{clean_target}",
                    title=f"Weak RSA Public Key Size ({cert.public_key_bits}-bit)",
                    severity=FindingSeverity.POTENTIAL_WEAKNESS,
                    affected_asset=clean_target,
                    description=f"Certificate uses a {cert.public_key_bits}-bit RSA key, below modern 2048-bit standards.",
                    technical_evidence=f"Key Alg: {cert.public_key_algorithm}, Bits: {cert.public_key_bits}",
                    remediation_guidance="Upgrade private key and certificate to at least 2048-bit RSA or 256-bit ECDSA.",
                )
            )

        if "sha1" in cert.signature_algorithm.lower() or "md5" in cert.signature_algorithm.lower():
            findings.append(
                CertificateObservation(
                    observation_id=f"OBS-CERT-WEAK-SIG-{clean_target}",
                    title=f"Deprecated Signature Algorithm ({cert.signature_algorithm})",
                    severity=FindingSeverity.CONFIRMED_DEFECT,
                    affected_asset=clean_target,
                    description=f"Certificate is signed with weak algorithm '{cert.signature_algorithm}', susceptible to collision attacks.",
                    technical_evidence=f"Signature algorithm: {cert.signature_algorithm}",
                    remediation_guidance="Reissue certificate using SHA-256 or SHA-384 signature algorithms.",
                )
            )

        # 4. Self-Signed Certificate
        if cert.is_self_signed:
            findings.append(
                CertificateObservation(
                    observation_id=f"OBS-CERT-SELF-SIGNED-{clean_target}",
                    title="Self-Signed Certificate In Use",
                    severity=FindingSeverity.CONFIGURATION_OBSERVATION,
                    affected_asset=clean_target,
                    description="Certificate Subject DN matches Issuer DN, indicating a self-signed identity.",
                    technical_evidence=f"Subject: {cert.subject_dn} == Issuer: {cert.issuer_dn}",
                    remediation_guidance="Deploy a certificate issued by an accredited public or internal enterprise CA.",
                )
            )

        # 5. Incomplete Chain / Missing Intermediates
        if chain_info and chain_info.get("missing_intermediates"):
            findings.append(
                CertificateObservation(
                    observation_id=f"OBS-CERT-INCOMPLETE-CHAIN-{clean_target}",
                    title="Incomplete Certificate Chain (Missing Intermediates)",
                    severity=FindingSeverity.POTENTIAL_WEAKNESS,
                    affected_asset=clean_target,
                    description="Server only supplied leaf certificate; intermediate CA certificates were omitted.",
                    technical_evidence=f"Leaf Issuer: {cert.issuer_cn}, chain length: {chain_info.get('chain_length', 1)}",
                    remediation_guidance="Configure web server to bundle complete fullchain.pem including intermediate certificates.",
                )
            )

        return findings


# Global singleton instance
observation_engine = CertificateObservationEngine()
