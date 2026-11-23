"""
ReconX Stage 17 — Certificate Authority (CA) Registry & Issuer Intelligence.
Maintains curated signatures for recognized Certificate Authorities, intermediate issuers,
and distinguishes issuers from hosting providers and application owners.
"""

from __future__ import annotations

import re
from typing import Sequence

from reconx.core.certificates.models import CertificateAuthoritySignature

DEFAULT_CA_SIGNATURES: list[CertificateAuthoritySignature] = [
    CertificateAuthoritySignature(
        ca_id="lets-encrypt",
        organization="Let's Encrypt",
        common_name="R3 / ISRG Root X1",
        dn_patterns=[
            r".*Let's Encrypt.*",
            r".*ISRG Root X[1-2].*",
            r"^R[3-4]$",
            r"^E[1-2]$",
        ],
        website="https://letsencrypt.org",
        is_trusted_public_ca=True,
        description="Free, automated, open certificate authority provided by the Internet Security Research Group (ISRG).",
    ),
    CertificateAuthoritySignature(
        ca_id="digicert",
        organization="DigiCert Inc",
        common_name="DigiCert Global Root CA",
        dn_patterns=[
            r".*DigiCert.*",
        ],
        website="https://www.digicert.com",
        is_trusted_public_ca=True,
        description="Global commercial certificate authority providing enterprise TLS/SSL, code signing, and PKI solutions.",
    ),
    CertificateAuthoritySignature(
        ca_id="sectigo",
        organization="Sectigo Limited",
        common_name="Sectigo RSA Domain Validation",
        dn_patterns=[
            r".*Sectigo.*",
            r".*COMODO.*",
        ],
        website="https://sectigo.com",
        is_trusted_public_ca=True,
        description="Commercial certificate authority formerly known as Comodo CA, providing web security and certificate lifecycle solutions.",
    ),
    CertificateAuthoritySignature(
        ca_id="google-trust-services",
        organization="Google Trust Services LLC",
        common_name="GTS CA 1C3 / GTS Root R1",
        dn_patterns=[
            r".*Google Trust Services.*",
            r"^GTS.*",
        ],
        website="https://pki.goog",
        is_trusted_public_ca=True,
        description="Google's public and private certificate authority infrastructure powering Google services and automated ACME issuance.",
    ),
    CertificateAuthoritySignature(
        ca_id="amazon-trust-services",
        organization="Amazon",
        common_name="Amazon Root CA 1 / Amazon RSA 2048 M01",
        dn_patterns=[
            r".*Amazon Root CA.*",
            r".*Amazon RSA.*",
            r".*Starfield Services.*",
        ],
        website="https://www.amazontrust.com",
        is_trusted_public_ca=True,
        description="AWS Certificate Manager (ACM) public certificate authority providing automated TLS certificates for AWS infrastructure.",
    ),
    CertificateAuthoritySignature(
        ca_id="globalsign",
        organization="GlobalSign nv-sa",
        common_name="GlobalSign Root CA",
        dn_patterns=[
            r".*GlobalSign.*",
            r".*AlphaSSL.*",
        ],
        website="https://www.globalsign.com",
        is_trusted_public_ca=True,
        description="Global accredited certificate authority offering cloud-based identity and security solutions.",
    ),
    CertificateAuthoritySignature(
        ca_id="entrust",
        organization="Entrust, Inc.",
        common_name="Entrust Root Certification Authority",
        dn_patterns=[
            r".*Entrust.*",
        ],
        website="https://www.entrust.com",
        is_trusted_public_ca=True,
        description="Global cybersecurity and identity verification certificate authority providing trusted credentials.",
    ),
    CertificateAuthoritySignature(
        ca_id="cloudflare",
        organization="Cloudflare, Inc.",
        common_name="Cloudflare Inc ECC CA-3",
        dn_patterns=[
            r".*Cloudflare.*",
        ],
        website="https://www.cloudflare.com",
        is_trusted_public_ca=True,
        description="Cloudflare managed intermediate certificate authority used for universal edge SSL/TLS certificates.",
    ),
    CertificateAuthoritySignature(
        ca_id="zerossl",
        organization="ZeroSSL",
        common_name="ZeroSSL RSA Domain Secure Site CA",
        dn_patterns=[
            r".*ZeroSSL.*",
        ],
        website="https://zerossl.com",
        is_trusted_public_ca=True,
        description="Free and commercial automated SSL certificate provider supporting ACME integration.",
    ),
]


class CertificateAuthorityRegistry:
    """Registry and pattern matching engine for Certificate Authorities."""

    def __init__(self, signatures: Sequence[CertificateAuthoritySignature] | None = None) -> None:
        self._signatures = list(signatures or DEFAULT_CA_SIGNATURES)
        self._compiled = [
            (sig, [re.compile(p, re.IGNORECASE) for p in sig.dn_patterns])
            for sig in self._signatures
        ]

    def list_cas(self) -> list[CertificateAuthoritySignature]:
        """Return all registered Certificate Authority signatures."""
        return list(self._signatures)

    def identify_ca(self, issuer_dn: str, issuer_cn: str | None = None) -> CertificateAuthoritySignature | None:
        """
        Match an issuer DN or CN against registered CA signatures.
        """
        candidates = [issuer_dn]
        if issuer_cn:
            candidates.append(issuer_cn)

        for sig, regexes in self._compiled:
            for text in candidates:
                for rgx in regexes:
                    if rgx.search(text):
                        return sig
        return None


# Global singleton instance
ca_registry = CertificateAuthorityRegistry()
