"""
ReconX Stage 21 — Cipher Suite Intelligence & Authoritative Cryptographic Registry.
Maps IANA registry names and OpenSSL cipher names to structured cryptographic definitions,
key exchange types, bulk encryption algorithms, key lengths, AEAD status, and forward secrecy.
"""

from __future__ import annotations

import re
from typing import Dict, Optional

from reconx.core.tls.models import (
    AuthenticationMechanism,
    BulkEncryptionAlgorithm,
    KeyExchangeMechanism,
    TLSCipherSuite,
    TLSVersionEnum,
)


class CipherSuiteRegistry:
    """Authoritative registry and normalization engine for TLS/SSL cipher suites."""

    # Curated authoritative database of widely observed and historical cipher suites
    CIPHER_DATABASE: Dict[str, TLSCipherSuite] = {
        # TLS 1.3 Ciphers (RFC 8446)
        "TLS_AES_128_GCM_SHA256": TLSCipherSuite(
            suite_id="0x1301",
            iana_name="TLS_AES_128_GCM_SHA256",
            openssl_name="TLS_AES_128_GCM_SHA256",
            protocol_version=TLSVersionEnum.TLS_1_3,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.ECDSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_GCM,
            key_bits=128,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "TLS_AES_256_GCM_SHA384": TLSCipherSuite(
            suite_id="0x1302",
            iana_name="TLS_AES_256_GCM_SHA384",
            openssl_name="TLS_AES_256_GCM_SHA384",
            protocol_version=TLSVersionEnum.TLS_1_3,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.ECDSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_256_GCM,
            key_bits=256,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "TLS_CHACHA20_POLY1305_SHA256": TLSCipherSuite(
            suite_id="0x1303",
            iana_name="TLS_CHACHA20_POLY1305_SHA256",
            openssl_name="TLS_CHACHA20_POLY1305_SHA256",
            protocol_version=TLSVersionEnum.TLS_1_3,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.ECDSA,
            bulk_cipher=BulkEncryptionAlgorithm.CHACHA20_POLY1305,
            key_bits=256,
            mode="Poly1305",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),

        # TLS 1.2 Modern AEAD Ciphers
        "ECDHE-ECDSA-AES128-GCM-SHA256": TLSCipherSuite(
            suite_id="0xC02B",
            iana_name="TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256",
            openssl_name="ECDHE-ECDSA-AES128-GCM-SHA256",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.ECDSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_GCM,
            key_bits=128,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "ECDHE-RSA-AES128-GCM-SHA256": TLSCipherSuite(
            suite_id="0xC02F",
            iana_name="TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256",
            openssl_name="ECDHE-RSA-AES128-GCM-SHA256",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_GCM,
            key_bits=128,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "ECDHE-ECDSA-AES256-GCM-SHA384": TLSCipherSuite(
            suite_id="0xC02C",
            iana_name="TLS_ECDHE_ECDSA_WITH_AES_256_GCM_SHA384",
            openssl_name="ECDHE-ECDSA-AES256-GCM-SHA384",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.ECDSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_256_GCM,
            key_bits=256,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "ECDHE-RSA-AES256-GCM-SHA384": TLSCipherSuite(
            suite_id="0xC030",
            iana_name="TLS_ECDHE_RSA_WITH_AES_256_GCM_SHA384",
            openssl_name="ECDHE-RSA-AES256-GCM-SHA384",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_256_GCM,
            key_bits=256,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "ECDHE-ECDSA-CHACHA20-POLY1305": TLSCipherSuite(
            suite_id="0xCCA9",
            iana_name="TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256",
            openssl_name="ECDHE-ECDSA-CHACHA20-POLY1305",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.ECDSA,
            bulk_cipher=BulkEncryptionAlgorithm.CHACHA20_POLY1305,
            key_bits=256,
            mode="Poly1305",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "ECDHE-RSA-CHACHA20-POLY1305": TLSCipherSuite(
            suite_id="0xCCA8",
            iana_name="TLS_ECDHE_RSA_WITH_CHACHA20_POLY1305_SHA256",
            openssl_name="ECDHE-RSA-CHACHA20-POLY1305",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.CHACHA20_POLY1305,
            key_bits=256,
            mode="Poly1305",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "DHE-RSA-AES128-GCM-SHA256": TLSCipherSuite(
            suite_id="0x009E",
            iana_name="TLS_DHE_RSA_WITH_AES_128_GCM_SHA256",
            openssl_name="DHE-RSA-AES128-GCM-SHA256",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.DHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_GCM,
            key_bits=128,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "DHE-RSA-AES256-GCM-SHA384": TLSCipherSuite(
            suite_id="0x009F",
            iana_name="TLS_DHE_RSA_WITH_AES_256_GCM_SHA384",
            openssl_name="DHE-RSA-AES256-GCM-SHA384",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.DHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_256_GCM,
            key_bits=256,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=True,
            is_insecure=False,
        ),

        # Non-PFS Static Key Exchange Ciphers (No Forward Secrecy)
        "AES128-GCM-SHA256": TLSCipherSuite(
            suite_id="0x009C",
            iana_name="TLS_RSA_WITH_AES_128_GCM_SHA256",
            openssl_name="AES128-GCM-SHA256",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_GCM,
            key_bits=128,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=False,
            is_insecure=False,
        ),
        "AES256-GCM-SHA384": TLSCipherSuite(
            suite_id="0x009D",
            iana_name="TLS_RSA_WITH_AES_256_GCM_SHA384",
            openssl_name="AES256-GCM-SHA384",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_256_GCM,
            key_bits=256,
            mode="GCM",
            mac="AEAD",
            is_aead=True,
            has_forward_secrecy=False,
            is_insecure=False,
        ),

        # CBC Mode Ciphers (Legacy TLS 1.0 - 1.2)
        "ECDHE-RSA-AES128-SHA256": TLSCipherSuite(
            suite_id="0xC027",
            iana_name="TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA256",
            openssl_name="ECDHE-RSA-AES128-SHA256",
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_CBC,
            key_bits=128,
            mode="CBC",
            mac="SHA256",
            is_aead=False,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "ECDHE-RSA-AES128-SHA": TLSCipherSuite(
            suite_id="0xC013",
            iana_name="TLS_ECDHE_RSA_WITH_AES_128_CBC_SHA",
            openssl_name="ECDHE-RSA-AES128-SHA",
            protocol_version=TLSVersionEnum.TLS_1_0,
            key_exchange=KeyExchangeMechanism.ECDHE,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_CBC,
            key_bits=128,
            mode="CBC",
            mac="SHA1",
            is_aead=False,
            has_forward_secrecy=True,
            is_insecure=False,
        ),
        "AES128-SHA": TLSCipherSuite(
            suite_id="0x002F",
            iana_name="TLS_RSA_WITH_AES_128_CBC_SHA",
            openssl_name="AES128-SHA",
            protocol_version=TLSVersionEnum.TLS_1_0,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_128_CBC,
            key_bits=128,
            mode="CBC",
            mac="SHA1",
            is_aead=False,
            has_forward_secrecy=False,
            is_insecure=False,
        ),
        "AES256-SHA": TLSCipherSuite(
            suite_id="0x0035",
            iana_name="TLS_RSA_WITH_AES_256_CBC_SHA",
            openssl_name="AES256-SHA",
            protocol_version=TLSVersionEnum.TLS_1_0,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.AES_256_CBC,
            key_bits=256,
            mode="CBC",
            mac="SHA1",
            is_aead=False,
            has_forward_secrecy=False,
            is_insecure=False,
        ),

        # Legacy / Weak Ciphers (Flagged as is_insecure)
        "DES-CBC3-SHA": TLSCipherSuite(
            suite_id="0x000A",
            iana_name="TLS_RSA_WITH_3DES_EDE_CBC_SHA",
            openssl_name="DES-CBC3-SHA",
            protocol_version=TLSVersionEnum.TLS_1_0,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.TRIPLE_DES_EDE_CBC,
            key_bits=168,
            mode="CBC",
            mac="SHA1",
            is_aead=False,
            has_forward_secrecy=False,
            is_insecure=True,
        ),
        "RC4-SHA": TLSCipherSuite(
            suite_id="0x0005",
            iana_name="TLS_RSA_WITH_RC4_128_SHA",
            openssl_name="RC4-SHA",
            protocol_version=TLSVersionEnum.TLS_1_0,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.RC4_128,
            key_bits=128,
            mode="Stream",
            mac="SHA1",
            is_aead=False,
            has_forward_secrecy=False,
            is_insecure=True,
        ),
        "RC4-MD5": TLSCipherSuite(
            suite_id="0x0004",
            iana_name="TLS_RSA_WITH_RC4_128_MD5",
            openssl_name="RC4-MD5",
            protocol_version=TLSVersionEnum.TLS_1_0,
            key_exchange=KeyExchangeMechanism.RSA,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=BulkEncryptionAlgorithm.RC4_128,
            key_bits=128,
            mode="Stream",
            mac="MD5",
            is_aead=False,
            has_forward_secrecy=False,
            is_insecure=True,
        ),
    }

    @classmethod
    def get_by_name(cls, name: str) -> Optional[TLSCipherSuite]:
        """Lookup cipher suite by OpenSSL or IANA name (case-insensitive)."""
        if not name:
            return None
        clean = name.strip()
        # Direct lookup
        if clean in cls.CIPHER_DATABASE:
            return cls.CIPHER_DATABASE[clean]

        clean_upper = clean.upper()
        for suite in cls.CIPHER_DATABASE.values():
            if suite.openssl_name.upper() == clean_upper or suite.iana_name.upper() == clean_upper:
                return suite

        # Fallback heuristic parser for unknown cipher names
        return cls.parse_heuristic(clean)

    @classmethod
    def get_by_id(cls, suite_id: str) -> Optional[TLSCipherSuite]:
        """Lookup by hex suite ID."""
        clean = suite_id.strip().lower()
        for suite in cls.CIPHER_DATABASE.values():
            if suite.suite_id.lower() == clean:
                return suite
        return None

    @classmethod
    def parse_heuristic(cls, cipher_str: str) -> TLSCipherSuite:
        """Dynamically infer cipher suite properties from tokenized name."""
        upper = cipher_str.upper()
        is_aead = "GCM" in upper or "POLY1305" in upper or "CCM" in upper
        has_fs = "ECDHE" in upper or "DHE" in upper or "ED25519" in upper
        is_insecure = any(x in upper for x in ["RC4", "3DES", "DES", "MD5", "NULL", "EXPORT", "ANON"])

        # Key exchange
        kx = KeyExchangeMechanism.UNKNOWN
        if "ECDHE" in upper:
            kx = KeyExchangeMechanism.ECDHE
        elif "DHE" in upper:
            kx = KeyExchangeMechanism.DHE
        elif "RSA" in upper:
            kx = KeyExchangeMechanism.RSA

        # Bulk cipher
        bulk = BulkEncryptionAlgorithm.UNKNOWN
        key_bits = 128
        if "AES_256" in upper or "AES256" in upper:
            bulk = BulkEncryptionAlgorithm.AES_256_GCM if is_aead else BulkEncryptionAlgorithm.AES_256_CBC
            key_bits = 256
        elif "AES_128" in upper or "AES128" in upper:
            bulk = BulkEncryptionAlgorithm.AES_128_GCM if is_aead else BulkEncryptionAlgorithm.AES_128_CBC
            key_bits = 128
        elif "CHACHA20" in upper:
            bulk = BulkEncryptionAlgorithm.CHACHA20_POLY1305
            key_bits = 256
        elif "3DES" in upper or "DES" in upper:
            bulk = BulkEncryptionAlgorithm.TRIPLE_DES_EDE_CBC
            key_bits = 168
        elif "RC4" in upper:
            bulk = BulkEncryptionAlgorithm.RC4_128
            key_bits = 128

        mode = "GCM" if "GCM" in upper else ("Poly1305" if "POLY1305" in upper else ("CBC" if "CBC" in upper else "Unknown"))

        return TLSCipherSuite(
            suite_id="0x0000",
            iana_name=f"TLS_{cipher_str}",
            openssl_name=cipher_str,
            protocol_version=TLSVersionEnum.TLS_1_2,
            key_exchange=kx,
            authentication=AuthenticationMechanism.RSA,
            bulk_cipher=bulk,
            key_bits=key_bits,
            mode=mode,
            mac="AEAD" if is_aead else ("SHA256" if "SHA256" in upper else "SHA1"),
            is_aead=is_aead,
            has_forward_secrecy=has_fs,
            is_insecure=is_insecure,
            source="heuristic_parsed",
        )

    @classmethod
    def list_all(cls) -> list[TLSCipherSuite]:
        """Return all registered cipher suites."""
        return list(cls.CIPHER_DATABASE.values())


cipher_registry = CipherSuiteRegistry()
