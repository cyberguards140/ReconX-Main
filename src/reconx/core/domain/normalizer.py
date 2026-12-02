"""
ReconX Stage 9 — Public Suffix List (PSL) Aware Domain Normalization Engine.
Implements RFC 1035 / RFC 3490 normalization, offline Public Suffix List decomposition,
IDN/Punycode bidirectional mapping, and label validation.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import urlparse
import idna
try:
    import tldextract
except ImportError:
    tldextract = None

from reconx.core.domain.models import DomainInfo

logger = logging.getLogger("reconx.core.domain.normalizer")


class DomainNormalizer:
    """Authoritative, offline-capable Public Suffix List normalizer and validator."""

    LABEL_REGEX = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?$")
    _MULTI_LABEL_PUBLIC_SUFFIXES = frozenset({
        "co.uk", "org.uk", "gov.uk", "ac.uk", "net.uk",
        "com.au", "net.au", "org.au", "edu.au",
        "co.jp", "ne.jp", "or.jp", "co.nz", "com.br", "co.in", "com.cn", "co.za",
    })

    def __init__(self, cache_dir: str | None = None) -> None:
        """Initialize TLDExtract with offline bundled data and optional cache dir."""
        if tldextract is None:
            logger.warning("tldextract unavailable; using built-in offline suffix fallback")
            self._extractor = None
            return
        try:
            # Use bundled suffix list (no network fetch)
            self._extractor = tldextract.TLDExtract(
                cache_dir=cache_dir or "/tmp/reconx_tld_cache",
                suffix_list_urls=(),
                fallback_to_snapshot=True,
            )
        except Exception as exc:
            logger.warning(f"Failed to initialize offline tldextract, using default: {exc}")
            self._extractor = tldextract.TLDExtract(cache_dir=cache_dir)

    @classmethod
    def _fallback_extract(cls, canonical_ascii: str) -> tuple[str, str, str, str]:
        """Extract (subdomain, domain_label, suffix, root_domain) without tldextract."""
        parts = [p for p in canonical_ascii.split(".") if p]
        if len(parts) < 2:
            return "", canonical_ascii, "", canonical_ascii
        if len(parts) >= 3 and ".".join(parts[-2:]) in cls._MULTI_LABEL_PUBLIC_SUFFIXES:
            suffix = ".".join(parts[-2:])
            domain_label = parts[-3]
            subdomain = ".".join(parts[:-3])
            root_domain = f"{domain_label}.{suffix}"
            return subdomain, domain_label, suffix, root_domain
        suffix = parts[-1]
        domain_label = parts[-2]
        subdomain = ".".join(parts[:-2])
        root_domain = f"{domain_label}.{suffix}"
        return subdomain, domain_label, suffix, root_domain

    def extract_hostname(self, input_val: str) -> str:
        """Extract clean hostname from raw input (handling URLs, ports, trailing dots, whitespace)."""
        raw = (input_val or "").strip()
        if not raw:
            return ""

        # Handle URL formatting
        if "://" in raw or raw.startswith("//"):
            try:
                parsed = urlparse(raw if "://" in raw else f"http:{raw}")
                if parsed.hostname:
                    raw = parsed.hostname
            except Exception:
                pass

        # Handle user:pass@host or host:port without scheme
        if "@" in raw:
            raw = raw.split("@")[-1]
        if "/" in raw:
            raw = raw.split("/")[0]
        if ":" in raw and not raw.startswith("["):
            # Check if it is a port (e.g. example.com:8080)
            parts = raw.split(":")
            if len(parts) == 2 and parts[1].isdigit():
                raw = parts[0]

        # Strip surrounding brackets, whitespace, and trailing dot
        raw = raw.strip("[]").strip().lower().rstrip(".")
        return raw

    def normalize(self, input_val: str) -> DomainInfo:
        """
        Perform complete RFC-compliant and PSL-aware normalization.
        
        Produces canonical DomainInfo containing unicode, punycode, root domain,
        subdomain, and syntax validation status.
        """
        raw_clean = self.extract_hostname(input_val)
        if not raw_clean:
            return DomainInfo(
                raw_input=str(input_val or ""),
                normalized_domain="",
                punycode="",
                unicode="",
                root_domain="",
                subdomain="",
                domain="",
                suffix="",
                is_root=False,
                is_valid_syntax=False,
                labels=[],
                labels_count=0,
                total_length=0,
            )

        # Handle wildcard prefix if present (e.g. *.example.com)
        has_wildcard_prefix = False
        target_name = raw_clean
        if target_name.startswith("*."):
            has_wildcard_prefix = True
            target_name = target_name[2:]

        # IDN / Punycode conversion
        is_punycode = "xn--" in target_name
        try:
            if is_punycode:
                unicode_name = idna.decode(target_name)
                punycode_name = target_name
            else:
                punycode_name = idna.encode(target_name).decode("ascii")
                unicode_name = target_name
        except Exception:
            # Fallback for non-compliant strings
            unicode_name = target_name
            punycode_name = target_name

        canonical_ascii = punycode_name.lower().rstrip(".")

        # Syntactic checks on canonical ASCII representation
        is_valid_syntax = self.validate_syntax(canonical_ascii)

        # PSL extraction
        if self._extractor is not None:
            ext = self._extractor(canonical_ascii)
            subdomain = ext.subdomain
            domain_label = ext.domain
            suffix = ext.suffix
            root_domain = getattr(ext, "top_domain_under_public_suffix", None) or ext.registered_domain
        else:
            subdomain, domain_label, suffix, root_domain = self._fallback_extract(canonical_ascii)

        # If PSL did not identify a registered domain (e.g. single label or invalid), infer fallback
        if not root_domain:
            subdomain, domain_label, suffix, root_domain = self._fallback_extract(canonical_ascii)

        if has_wildcard_prefix:
            subdomain = f"*.{subdomain}" if subdomain else "*"

        # Determine if this domain itself is a root domain
        is_root = (canonical_ascii == root_domain) or (not subdomain)

        labels = [lbl for lbl in canonical_ascii.split(".") if lbl]

        return DomainInfo(
            raw_input=str(input_val),
            normalized_domain=canonical_ascii,
            punycode=punycode_name,
            unicode=unicode_name,
            root_domain=root_domain,
            subdomain=subdomain,
            domain=domain_label,
            suffix=suffix,
            is_root=is_root,
            is_valid_syntax=is_valid_syntax,
            labels=labels,
            labels_count=len(labels),
            total_length=len(canonical_ascii),
        )

    @classmethod
    def validate_syntax(cls, fqdn: str) -> bool:
        """
        Verify RFC 1035 / RFC 1123 syntactic rules:
        - Total length between 1 and 253 characters
        - Contains at least 1 label (or 2 for FQDNs)
        - Each label between 1 and 63 characters
        - Labels match [a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?
        - No consecutive dots
        """
        clean = (fqdn or "").strip().rstrip(".")
        if not clean or len(clean) > 253:
            return False

        if ".." in clean or clean.startswith(".") or clean.endswith("."):
            return False

        labels = clean.split(".")
        if len(labels) < 2:
            # Single label like 'localhost'
            return bool(cls.LABEL_REGEX.match(clean))

        for label in labels:
            if not label or len(label) > 63:
                return False
            # Allow single-char alphanumeric label or regex match
            if len(label) == 1:
                if not label.isalnum():
                    return False
            elif not cls.LABEL_REGEX.match(label):
                return False

        # TLD cannot be purely numeric
        tld = labels[-1]
        if tld.isdigit():
            return False

        return True


# Global singleton instance
domain_normalizer = DomainNormalizer()
