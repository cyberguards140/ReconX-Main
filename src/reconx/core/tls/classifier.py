"""
ReconX Stage 21 — TLS Configuration Classification Rules.
Deterministic, transparent, evidence-backed evaluation rules assessing cryptographic
modernity, protocol posture, key strengths, chain completeness, and identity binding.
Strictly observational; never infers exploitability or generates synthetic CVEs.
"""

from __future__ import annotations

import logging
from typing import List, Optional

from reconx.core.certificates.models import CertificateRecord
from reconx.core.tls.models import (
    ALPNResult,
    OCSPStaplingStatus,
    TLSCipherSuite,
    TLSConfigurationClassification,
    TLSVersionEnum,
)

logger = logging.getLogger("reconx.core.tls.classifier")


class TLSConfigurationClassifier:
    """Evaluates observations against transparent, deterministic cryptographic rules."""

    @classmethod
    def classify(
        cls,
        protocol: Optional[str],
        cipher: Optional[TLSCipherSuite],
        leaf_cert: Optional[CertificateRecord],
        chain: List[CertificateRecord],
        alpn: Optional[ALPNResult],
        ocsp: Optional[OCSPStaplingStatus],
        requested_sni: Optional[str] = None,
    ) -> List[TLSConfigurationClassification]:
        """
        Evaluate full cryptographic and certificate evidence against 12 rules.
        """
        results: List[TLSConfigurationClassification] = []

        # TLS-RULE-001: Modern TLS Protocol Observed
        if protocol == TLSVersionEnum.TLS_1_3 or (
            protocol == TLSVersionEnum.TLS_1_2 and cipher and cipher.is_aead and cipher.has_forward_secrecy
        ):
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-001",
                    rule_name="Modern TLS Configuration Observed",
                    classification_type="MODERN_TLS",
                    severity="INFORMATIONAL",
                    severity_rationale="Service negotiates modern TLS protocol (TLS 1.3 or TLS 1.2 with AEAD and Forward Secrecy)",
                    evidence=f"Protocol: {protocol}, Cipher: {cipher.openssl_name if cipher else 'Unknown'}",
                    limitations="Reflects negotiated parameters for this probe; server may still support legacy fallback",
                )
            )

        # TLS-RULE-002: Legacy Protocol Negotiated
        if protocol in (TLSVersionEnum.TLS_1_0, TLSVersionEnum.TLS_1_1, TLSVersionEnum.SSL_3_0, TLSVersionEnum.SSL_2_0):
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-002",
                    rule_name="Legacy Protocol Negotiated",
                    classification_type="LEGACY_PROTOCOL",
                    severity="OBSERVATION",
                    severity_rationale=f"Service accepted deprecated protocol version ({protocol})",
                    evidence=f"Negotiated Protocol: {protocol}",
                    limitations="Endpoint may support newer versions when requested by modern clients",
                )
            )

        # TLS-RULE-003: Weak Cipher Suite Observed
        if cipher and cipher.is_insecure:
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-003",
                    rule_name="Weak Cipher Suite Observed",
                    classification_type="WEAK_CIPHER",
                    severity="WEAKNESS",
                    severity_rationale="Negotiated cipher suite utilizes deprecated algorithms (e.g. 3DES, RC4, or CBC/MD5)",
                    evidence=f"Cipher: {cipher.openssl_name} (Bulk: {cipher.bulk_cipher}, Mode: {cipher.mode})",
                    limitations="Client preference vector may influence cipher selection",
                )
            )

        # TLS-RULE-004: Weak Public Key
        if leaf_cert and leaf_cert.public_key_bits:
            algo = (leaf_cert.public_key_algorithm or "").upper()
            bits = leaf_cert.public_key_bits
            if ("RSA" in algo and bits < 2048) or ("EC" in algo and bits < 224):
                results.append(
                    TLSConfigurationClassification(
                        rule_id="TLS-RULE-004",
                        rule_name="Weak Certificate Key Size",
                        classification_type="WEAK_KEY",
                        severity="WEAKNESS",
                        severity_rationale=f"Certificate uses key length below modern standards ({algo} {bits}-bit)",
                        evidence=f"Algorithm: {algo}, Key Bits: {bits}",
                        limitations="Key size reflects server leaf certificate",
                    )
                )

        # TLS-RULE-005: Weak Signature Algorithm
        if leaf_cert and leaf_cert.signature_algorithm:
            sig = leaf_cert.signature_algorithm.lower()
            if "sha1" in sig or "md5" in sig:
                results.append(
                    TLSConfigurationClassification(
                        rule_id="TLS-RULE-005",
                        rule_name="Weak Signature Algorithm Indicator",
                        classification_type="WEAK_SIGNATURE",
                        severity="WEAKNESS",
                        severity_rationale=f"Certificate signed with collision-vulnerable hash ({leaf_cert.signature_algorithm})",
                        evidence=f"Signature Algorithm: {leaf_cert.signature_algorithm}",
                        limitations="Applies to leaf certificate; root CA signatures may differ",
                    )
                )

        # TLS-RULE-006: Incomplete Certificate Chain
        if len(chain) == 1 and not (leaf_cert and leaf_cert.is_self_signed):
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-006",
                    rule_name="Incomplete Certificate Chain",
                    classification_type="INCOMPLETE_CHAIN",
                    severity="OBSERVATION",
                    severity_rationale="Server provided only leaf certificate without intermediate CA certificates",
                    evidence=f"Chain depth received: {len(chain)}",
                    limitations="Clients with intermediate caching (AIA) may still validate successfully",
                )
            )

        # TLS-RULE-007: Certificate Expired or Not Yet Valid
        if leaf_cert:
            if leaf_cert.is_expired:
                results.append(
                    TLSConfigurationClassification(
                        rule_id="TLS-RULE-007",
                        rule_name="Certificate Expired",
                        classification_type="CERT_EXPIRED",
                        severity="DEFECT",
                        severity_rationale="Certificate validity not_after date is in the past",
                        evidence=f"Expiry: {leaf_cert.not_after.isoformat()}",
                        limitations="System clock accuracy required for verification",
                    )
                )
            elif leaf_cert.is_not_yet_valid:
                results.append(
                    TLSConfigurationClassification(
                        rule_id="TLS-RULE-007",
                        rule_name="Certificate Not Yet Valid",
                        classification_type="CERT_NOT_YET_VALID",
                        severity="DEFECT",
                        severity_rationale="Certificate validity not_before date is in the future",
                        evidence=f"Not Before: {leaf_cert.not_before.isoformat()}",
                        limitations="System clock accuracy required for verification",
                    )
                )

        # TLS-RULE-008: Certificate Identity Mismatch
        if leaf_cert and requested_sni:
            clean_sni = requested_sni.lower().strip().rstrip(".")
            san_values = [s.normalized_value.lower().rstrip(".") for s in leaf_cert.san_entries]
            cn_val = (leaf_cert.subject_cn or "").lower().rstrip(".")

            matches = False
            if clean_sni == cn_val or clean_sni in san_values:
                matches = True
            else:
                for san in san_values:
                    if san.startswith("*.") and clean_sni.endswith(san[1:]):
                        matches = True
                        break

            if not matches:
                results.append(
                    TLSConfigurationClassification(
                        rule_id="TLS-RULE-008",
                        rule_name="Certificate Identity Mismatch",
                        classification_type="IDENTITY_MISMATCH",
                        severity="OBSERVATION",
                        severity_rationale=f"Requested hostname ({requested_sni}) not listed in Subject CN ({leaf_cert.subject_cn}) or SANs",
                        evidence=f"Requested: {requested_sni}, CN: {leaf_cert.subject_cn}, SANs: {san_values[:5]}",
                        limitations="Endpoint may require specific SNI or default virtual host was served",
                    )
                )

        # TLS-RULE-009: Self-Signed Certificate Observed
        if leaf_cert and leaf_cert.is_self_signed:
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-009",
                    rule_name="Self-Signed Certificate Observed",
                    classification_type="SELF_SIGNED",
                    severity="OBSERVATION",
                    severity_rationale="Certificate subject and issuer are identical and signature self-verifies",
                    evidence=f"Subject: {leaf_cert.subject_dn}, Issuer: {leaf_cert.issuer_dn}",
                    limitations="Appropriate for test environments or private PKI",
                )
            )

        # TLS-RULE-010: Modern HTTP/2 ALPN Negotiated
        if alpn and alpn.negotiated == "h2":
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-010",
                    rule_name="Modern HTTP/2 ALPN Negotiated",
                    classification_type="MODERN_ALPN",
                    severity="INFORMATIONAL",
                    severity_rationale="Server successfully negotiated HTTP/2 (h2) protocol via ALPN",
                    evidence=f"Negotiated ALPN: {alpn.negotiated}",
                    limitations="Indicates application transport capability",
                )
            )

        # TLS-RULE-011: OCSP Stapling Validated
        if ocsp and ocsp.is_stapled and ocsp.status == "GOOD":
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-011",
                    rule_name="OCSP Stapling Validated",
                    classification_type="OCSP_STAPLED",
                    severity="INFORMATIONAL",
                    severity_rationale="Server delivered a valid stapled OCSP response confirming certificate status",
                    evidence=f"OCSP Status: {ocsp.status}, Size: {ocsp.raw_response_bytes} bytes",
                    limitations="Valid only for the duration of the OCSP this_update/next_update window",
                )
            )

        # TLS-RULE-012: Forward Secrecy Confirmed
        if cipher and cipher.has_forward_secrecy:
            results.append(
                TLSConfigurationClassification(
                    rule_id="TLS-RULE-012",
                    rule_name="Forward Secrecy Confirmed",
                    classification_type="FORWARD_SECRECY_CONFIRMED",
                    severity="INFORMATIONAL",
                    severity_rationale="Negotiated cipher suite provides Ephemeral Diffie-Hellman forward secrecy (PFS)",
                    evidence=f"Key Exchange: {cipher.key_exchange}",
                    limitations="Protects past session confidentiality against private key compromise",
                )
            )

        return results


tls_classifier = TLSConfigurationClassifier()
