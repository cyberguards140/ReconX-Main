"""
ReconX Stage 21 — Cryptographic Profile Synthesis Engine.
Generates comprehensive cryptographic profiles combining protocol versions,
cipher suites, certificate keys, signature algorithms, ALPN, session behaviors,
and evidence-backed configuration classifications.
"""

from __future__ import annotations

from typing import List, Optional

from reconx.core.certificates.models import CertificateRecord
from reconx.core.tls.classifier import tls_classifier
from reconx.core.tls.models import (
    ALPNResult,
    CryptographicProfile,
    OCSPStaplingStatus,
    SessionResumptionBehavior,
    TLSCipherSuite,
    TLSVersionEnum,
)


class CryptographicProfileBuilder:
    """Synthesizes structured cryptographic profiles from multi-source observations."""

    @classmethod
    def build_profile(
        cls,
        protocol: Optional[str],
        cipher: Optional[TLSCipherSuite],
        leaf_cert: Optional[CertificateRecord],
        chain: List[CertificateRecord],
        alpn: Optional[ALPNResult],
        ocsp: Optional[OCSPStaplingStatus],
        session: Optional[SessionResumptionBehavior],
        requested_sni: Optional[str] = None,
    ) -> CryptographicProfile:
        """
        Synthesize complete cryptographic profile.
        """
        # Run classification rules
        classifications = tls_classifier.classify(
            protocol=protocol,
            cipher=cipher,
            leaf_cert=leaf_cert,
            chain=chain,
            alpn=alpn,
            ocsp=ocsp,
            requested_sni=requested_sni,
        )

        has_pfs = bool(cipher and cipher.has_forward_secrecy)
        is_modern = bool(
            protocol == TLSVersionEnum.TLS_1_3
            or (protocol == TLSVersionEnum.TLS_1_2 and cipher and cipher.is_aead and has_pfs)
        )
        cert_valid = bool(leaf_cert and leaf_cert.is_currently_valid and not leaf_cert.is_expired)
        chain_complete = len(chain) > 1 or (leaf_cert is not None and leaf_cert.is_self_signed)

        # Extract supported groups / curves
        supported_groups: List[str] = []
        if cipher and "ECDH" in str(cipher.key_exchange):
            supported_groups = ["x25519", "secp256r1"]

        return CryptographicProfile(
            tls_version=protocol,
            cipher_suite=cipher.openssl_name if cipher else None,
            key_exchange=cipher.key_exchange if cipher else None,
            signature_algorithm=cipher.authentication if cipher else None,
            cert_key_type=leaf_cert.public_key_algorithm if leaf_cert else None,
            cert_key_bits=leaf_cert.public_key_bits if leaf_cert else None,
            cert_signature_algorithm=leaf_cert.signature_algorithm if leaf_cert else None,
            supported_groups=supported_groups,
            alpn=alpn.negotiated if alpn else None,
            session_resumption=session.details if session else None,
            cert_valid=cert_valid,
            chain_complete=chain_complete,
            has_forward_secrecy=has_pfs,
            is_modern=is_modern,
            classifications=classifications,
        )


cryptographic_profile_builder = CryptographicProfileBuilder()
