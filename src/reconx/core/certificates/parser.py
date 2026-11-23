"""
ReconX Stage 17 — X.509 Certificate Parser & Normalization Engine.
Parses PEM and DER encoded certificates using cryptography.x509, computes authoritative
SHA-256 fingerprints, extracts SAN entries, and calculates validity/expiry metrics.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Sequence

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import dsa, ec, ed25519, ed448, rsa
from cryptography.x509.oid import ExtensionOID, NameOID

from reconx.core.certificates.ca import ca_registry
from reconx.core.certificates.models import (
    CertificateRecord,
    SANEntry,
    SANRelationship,
    SANType,
)

logger = logging.getLogger("reconx.core.certificates.parser")


class CertificateParser:
    """Robust X.509 certificate normalization and parsing engine."""

    @staticmethod
    def _extract_name_attribute(name: x509.Name, oid: x509.ObjectIdentifier) -> str | None:
        """Helper to extract attribute value from x509.Name."""
        attrs = name.get_attributes_for_oid(oid)
        if attrs:
            val = attrs[0].value
            return str(val) if val is not None else None
        return None

    @classmethod
    def parse_x509(
        cls,
        cert: x509.Certificate,
        raw_pem: str | None = None,
        source: str = "TLS",
    ) -> CertificateRecord:
        """Convert a cryptography x509.Certificate instance into a canonical CertificateRecord."""
        # 1. Authoritative Fingerprints
        fp_sha256 = cert.fingerprint(hashes.SHA256()).hex().lower()
        fp_sha1 = cert.fingerprint(hashes.SHA1()).hex().lower()
        fp_md5 = cert.fingerprint(hashes.MD5()).hex().lower()

        # 2. Subject and Issuer Attributes
        subject_dn = cert.subject.rfc4514_string()
        subject_cn = cls._extract_name_attribute(cert.subject, NameOID.COMMON_NAME)

        issuer_dn = cert.issuer.rfc4514_string()
        issuer_cn = cls._extract_name_attribute(cert.issuer, NameOID.COMMON_NAME)
        issuer_org = cls._extract_name_attribute(cert.issuer, NameOID.ORGANIZATION_NAME)

        # Match with CA registry
        ca_sig = ca_registry.identify_ca(issuer_dn, issuer_cn)
        issuer_id = ca_sig.ca_id if ca_sig else None
        if ca_sig and not issuer_org:
            issuer_org = ca_sig.organization

        # 3. Validity Datetimes (Compatible with all cryptography versions)
        if hasattr(cert, "not_valid_before_utc"):
            nb = cert.not_valid_before_utc
        else:
            nb = cert.not_valid_before.replace(tzinfo=timezone.utc)

        if hasattr(cert, "not_valid_after_utc"):
            na = cert.not_valid_after_utc
        else:
            na = cert.not_valid_after.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        duration_days = (na - nb).days
        is_expired = now > na
        is_not_yet_valid = now < nb
        is_currently_valid = nb <= now <= na
        days_until_expiry = (na - now).days if not is_expired else 0

        # 4. Public Key Properties
        pub_key = cert.public_key()
        pub_key_bits: int | None = None
        pub_key_alg = "UNKNOWN"

        if isinstance(pub_key, rsa.RSAPublicKey):
            pub_key_alg = "RSA"
            pub_key_bits = pub_key.key_size
        elif isinstance(pub_key, ec.EllipticCurvePublicKey):
            pub_key_alg = f"EC ({pub_key.curve.name})"
            pub_key_bits = pub_key.curve.key_size
        elif isinstance(pub_key, ed25519.Ed25519PublicKey):
            pub_key_alg = "Ed25519"
            pub_key_bits = 256
        elif isinstance(pub_key, ed448.Ed448PublicKey):
            pub_key_alg = "Ed448"
            pub_key_bits = 448
        elif isinstance(pub_key, dsa.DSAPublicKey):
            pub_key_alg = "DSA"
            pub_key_bits = pub_key.key_size

        # 5. Signature Algorithm
        sig_alg = "unknown"
        try:
            sig_alg = cert.signature_algorithm_oid._name
        except Exception:
            pass

        # 6. Extensions (SANs, Basic Constraints, Key Usages, AIA)
        san_entries: list[SANEntry] = []
        is_ca = False
        chain_depth = 0
        key_usages: list[str] = []
        ext_key_usages: list[str] = []
        ocsp_urls: list[str] = []
        crl_urls: list[str] = []

        try:
            san_ext = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
            for gn in san_ext.value:
                if isinstance(gn, x509.DNSName):
                    val = gn.value
                    clean = val.strip().lower().rstrip(".")
                    is_wildcard = clean.startswith("*.")
                    norm = clean[2:] if is_wildcard else clean
                    san_entries.append(
                        SANEntry(
                            san_type=SANType.DNS,
                            value=val,
                            normalized_value=norm,
                            is_wildcard=is_wildcard,
                            relationship=SANRelationship.WILDCARD_COVERAGE if is_wildcard else SANRelationship.EXACT_MATCH,
                            is_in_authorized_scope=False,
                        )
                    )
                elif isinstance(gn, x509.IPAddress):
                    san_entries.append(
                        SANEntry(
                            san_type=SANType.IP,
                            value=str(gn.value),
                            normalized_value=str(gn.value),
                            relationship=SANRelationship.IP_SAN,
                            is_in_authorized_scope=False,
                        )
                    )
                elif isinstance(gn, x509.RFC822Name):
                    san_entries.append(
                        SANEntry(
                            san_type=SANType.EMAIL,
                            value=str(gn.value),
                            normalized_value=str(gn.value).lower(),
                            relationship=SANRelationship.RELATED_DOMAIN,
                            is_in_authorized_scope=False,
                        )
                    )
                elif isinstance(gn, x509.UniformResourceIdentifier):
                    san_entries.append(
                        SANEntry(
                            san_type=SANType.URI,
                            value=str(gn.value),
                            normalized_value=str(gn.value),
                            relationship=SANRelationship.RELATED_DOMAIN,
                            is_in_authorized_scope=False,
                        )
                    )
        except x509.ExtensionNotFound:
            pass
        except Exception as e:
            logger.debug(f"Failed to extract SAN extension: {e}")

        # Basic Constraints
        try:
            bc_ext = cert.extensions.get_extension_for_oid(ExtensionOID.BASIC_CONSTRAINTS)
            is_ca = bc_ext.value.ca
            chain_depth = bc_ext.value.path_length or 0
        except x509.ExtensionNotFound:
            pass

        # Authority Information Access (AIA)
        try:
            aia_ext = cert.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS)
            for desc in aia_ext.value:
                if desc.access_method == x509.AuthorityInformationAccessOID.OCSP:
                    if isinstance(desc.access_location, x509.UniformResourceIdentifier):
                        ocsp_urls.append(desc.access_location.value)
        except x509.ExtensionNotFound:
            pass

        # CRL Distribution Points
        try:
            crl_ext = cert.extensions.get_extension_for_oid(ExtensionOID.CRL_DISTRIBUTION_POINTS)
            for dp in crl_ext.value:
                if dp.full_name:
                    for name in dp.full_name:
                        if isinstance(name, x509.UniformResourceIdentifier):
                            crl_urls.append(name.value)
        except x509.ExtensionNotFound:
            pass

        # Self-signed determination
        is_self_signed = cert.subject == cert.issuer

        return CertificateRecord(
            fingerprint_sha256=fp_sha256,
            fingerprint_sha1=fp_sha1,
            fingerprint_md5=fp_md5,
            serial_number=hex(cert.serial_number)[2:].upper(),
            subject_dn=subject_dn,
            subject_cn=subject_cn,
            issuer_dn=issuer_dn,
            issuer_cn=issuer_cn,
            issuer_org=issuer_org,
            issuer_id=issuer_id,
            san_entries=san_entries,
            not_before=nb,
            not_after=na,
            validity_duration_days=duration_days,
            is_currently_valid=is_currently_valid,
            is_expired=is_expired,
            is_not_yet_valid=is_not_yet_valid,
            days_until_expiry=days_until_expiry,
            signature_algorithm=sig_alg,
            public_key_algorithm=pub_key_alg,
            public_key_bits=pub_key_bits,
            key_usage=key_usages,
            extended_key_usage=ext_key_usages,
            is_self_signed=is_self_signed,
            is_ca=is_ca,
            chain_depth=chain_depth,
            ocsp_urls=ocsp_urls,
            crl_urls=crl_urls,
            raw_pem=raw_pem,
            sources=[source],
        )

    @classmethod
    def parse_pem(cls, pem_data: str | bytes, source: str = "PEM") -> CertificateRecord:
        """Parse PEM-encoded certificate string or bytes."""
        if isinstance(pem_data, str):
            pem_bytes = pem_data.encode("utf-8")
            pem_str = pem_data
        else:
            pem_bytes = pem_data
            pem_str = pem_data.decode("utf-8", errors="replace")

        cert = x509.load_pem_x509_certificate(pem_bytes)
        return cls.parse_x509(cert, raw_pem=pem_str, source=source)

    @classmethod
    def parse_der(cls, der_bytes: bytes, source: str = "DER") -> CertificateRecord:
        """Parse DER-encoded binary certificate bytes."""
        cert = x509.load_der_x509_certificate(der_bytes)
        return cls.parse_x509(cert, raw_pem=None, source=source)


# Global singleton instance
certificate_parser = CertificateParser()
