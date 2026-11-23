"""
ReconX Stage 13 — Hostname Normalization & Scope Enforcement.
Handles IDN/Punycode, label syntax validation, length limits, and strict
scope authorization without suffix confusion.
"""

from __future__ import annotations

import idna
import re
from typing import Optional

from reconx.core.dns.models import NormalizedHostname
from reconx.core.domain.normalizer import domain_normalizer

LABEL_REGEX = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$", re.IGNORECASE)


class HostnameNormalizer:
    """Authoritative normalization and validation for DNS hostnames."""

    @staticmethod
    def normalize(hostname: str, authorized_roots: list[str] | None = None) -> NormalizedHostname:
        """
        Normalize, validate, and check scope for a hostname.
        Supports FQDNs, IDN/punycode, trailing-dot removal, and syntax enforcement.
        """
        raw_input = hostname or ""
        clean = raw_input.strip()

        # Remove trailing dot if present for canonical representation
        if clean.endswith("."):
            clean = clean[:-1]

        clean = clean.lower()

        if not clean:
            return NormalizedHostname(
                raw_input=raw_input,
                normalized="",
                punycode="",
                unicode="",
                root_domain="",
                is_valid_syntax=False,
                in_scope=False,
                validation_error="Hostname is empty",
            )

        # Handle IDN / Punycode
        try:
            # If input is already punycode (e.g. xn--...) or unicode, normalize both
            punycode = idna.encode(clean).decode("ascii")
            unicode_name = idna.decode(punycode)
        except Exception as e:
            punycode = clean
            unicode_name = clean
            return NormalizedHostname(
                raw_input=raw_input,
                normalized=clean,
                punycode=punycode,
                unicode=unicode_name,
                root_domain="",
                is_valid_syntax=False,
                in_scope=False,
                validation_error=f"IDN encoding/decoding failed: {e}",
            )

        # Length validation
        if len(punycode) > 253:
            return NormalizedHostname(
                raw_input=raw_input,
                normalized=clean,
                punycode=punycode,
                unicode=unicode_name,
                root_domain="",
                is_valid_syntax=False,
                in_scope=False,
                validation_error=f"Total hostname length exceeds 253 characters ({len(punycode)})",
            )

        labels = punycode.split(".")
        if not labels or any(len(lbl) == 0 for lbl in labels):
            return NormalizedHostname(
                raw_input=raw_input,
                normalized=clean,
                punycode=punycode,
                unicode=unicode_name,
                root_domain="",
                is_valid_syntax=False,
                in_scope=False,
                validation_error="Hostname contains empty DNS labels",
            )

        for lbl in labels:
            if len(lbl) > 63:
                return NormalizedHostname(
                    raw_input=raw_input,
                    normalized=clean,
                    punycode=punycode,
                    unicode=unicode_name,
                    root_domain="",
                    is_valid_syntax=False,
                    in_scope=False,
                    validation_error=f"DNS label exceeds 63 characters: {lbl[:20]}...",
                )
            # Validate label syntax (letters, digits, hyphens, not starting/ending with hyphen)
            if not LABEL_REGEX.match(lbl):
                return NormalizedHostname(
                    raw_input=raw_input,
                    normalized=clean,
                    punycode=punycode,
                    unicode=unicode_name,
                    root_domain="",
                    is_valid_syntax=False,
                    in_scope=False,
                    validation_error=f"Invalid characters in DNS label: {lbl}",
                )

        # Extract root domain and subdomain via DomainNormalizer
        domain_info = domain_normalizer.normalize(punycode)
        root_domain = domain_info.root_domain or clean
        subdomain = domain_info.subdomain if domain_info.subdomain else None

        # Scope validation
        in_scope = True
        if authorized_roots:
            in_scope = HostnameNormalizer.is_in_scope(punycode, authorized_roots)

        return NormalizedHostname(
            raw_input=raw_input,
            normalized=clean,
            punycode=punycode,
            unicode=unicode_name,
            root_domain=root_domain,
            subdomain=subdomain,
            is_valid_syntax=True,
            in_scope=in_scope,
            labels=labels,
            validation_error=None if in_scope else "Hostname outside authorized target scope",
        )

    @staticmethod
    def is_in_scope(hostname: str, authorized_roots: list[str]) -> bool:
        """
        Strict scope verification preventing suffix-spoofing and scope confusion.
        E.g.:
          - 'example.test' IN scope of ['example.test'] -> True
          - 'sub.example.test' IN scope of ['example.test'] -> True
          - 'example.test.attacker.invalid' IN scope of ['example.test'] -> False
          - 'notexample.test' IN scope of ['example.test'] -> False
        """
        clean_host = (hostname or "").strip().rstrip(".").lower()
        if not clean_host or not authorized_roots:
            return False

        for root in authorized_roots:
            clean_root = (root or "").strip().rstrip(".").lower()
            if not clean_root:
                continue
            if clean_host == clean_root:
                return True
            # Must end with dot + root to prevent notexample.test or prefix confusion
            if clean_host.endswith("." + clean_root):
                return True

        return False


hostname_normalizer = HostnameNormalizer()
