"""
ReconX Stage 14 — IP Address Normalization & Classification Service.
Provides standards-compliant parsing, RFC-classified scope tagging, IPv6 compression/expansion,
and safe handling of IPv4-mapped addresses.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Optional

from reconx.core.network.models import (
    IPScopeCategory,
    IPVersion,
    NormalizedIPAddress,
)

logger = logging.getLogger("reconx.core.network.normalizer")

# Special IPv4 / IPv6 blocks for classification
CGNAT_NET = ipaddress.IPv4Network("100.64.0.0/10")
BENCHMARKING_NET = ipaddress.IPv4Network("198.18.0.0/15")
DOC_V4_1 = ipaddress.IPv4Network("192.0.2.0/24")
DOC_V4_2 = ipaddress.IPv4Network("198.51.100.0/24")
DOC_V4_3 = ipaddress.IPv4Network("203.0.113.0/24")
DOC_V6 = ipaddress.IPv6Network("2001:db8::/32")


class IPNormalizer:
    """Authoritative normalizer and scope classifier for IPv4 and IPv6 addresses."""

    @staticmethod
    def normalize(ip_str: str) -> NormalizedIPAddress:
        """
        Parse, normalize, and classify an IP address string.
        """
        raw = ip_str or ""
        clean = raw.strip().strip("[]").strip()

        if not clean:
            return NormalizedIPAddress(
                raw_input=raw,
                canonical_ip="",
                version=IPVersion.IPV4,
                is_valid=False,
                classification=IPScopeCategory.UNKNOWN,
                is_public=False,
                validation_error="IP address string is empty",
            )

        try:
            ip_obj = ipaddress.ip_address(clean)
        except ValueError as exc:
            return NormalizedIPAddress(
                raw_input=raw,
                canonical_ip=clean,
                version=IPVersion.IPV4,
                is_valid=False,
                classification=IPScopeCategory.UNKNOWN,
                is_public=False,
                validation_error=f"Invalid IP address format: {exc}",
            )

        version = IPVersion.IPV4 if ip_obj.version == 4 else IPVersion.IPV6
        canonical_ip = str(ip_obj)

        # Classification
        classification = IPScopeCategory.PUBLIC

        if ip_obj.is_loopback:
            classification = IPScopeCategory.LOOPBACK
        elif ip_obj.is_link_local:
            classification = IPScopeCategory.LINK_LOCAL
        elif ip_obj.is_multicast:
            classification = IPScopeCategory.MULTICAST
        elif ip_obj.is_unspecified:
            classification = IPScopeCategory.UNSPECIFIED
        elif version == IPVersion.IPV4 and ip_obj in CGNAT_NET:
            classification = IPScopeCategory.SHARED_CGNAT
        elif version == IPVersion.IPV4 and ip_obj in BENCHMARKING_NET:
            classification = IPScopeCategory.BENCHMARKING
        elif version == IPVersion.IPV4 and (ip_obj in DOC_V4_1 or ip_obj in DOC_V4_2 or ip_obj in DOC_V4_3):
            classification = IPScopeCategory.DOCUMENTATION
        elif version == IPVersion.IPV6 and ip_obj in DOC_V6:
            classification = IPScopeCategory.DOCUMENTATION
        elif ip_obj.is_private:
            classification = IPScopeCategory.PRIVATE
        elif ip_obj.is_reserved:
            classification = IPScopeCategory.RESERVED

        is_public = (classification == IPScopeCategory.PUBLIC)
        is_private = (classification == IPScopeCategory.PRIVATE)
        is_loopback = (classification == IPScopeCategory.LOOPBACK)
        is_multicast = (classification == IPScopeCategory.MULTICAST)
        is_link_local = (classification == IPScopeCategory.LINK_LOCAL)
        is_reserved = (classification in (IPScopeCategory.RESERVED, IPScopeCategory.UNSPECIFIED, IPScopeCategory.DOCUMENTATION, IPScopeCategory.BENCHMARKING))

        compressed = ""
        expanded = ""
        if version == IPVersion.IPV6:
            compressed = ip_obj.compressed
            expanded = ip_obj.exploded

        # PTR representation
        ptr_record = ip_obj.reverse_pointer

        return NormalizedIPAddress(
            raw_input=raw,
            canonical_ip=canonical_ip,
            version=version,
            is_valid=True,
            classification=classification,
            is_public=is_public,
            is_private=is_private,
            is_loopback=is_loopback,
            is_multicast=is_multicast,
            is_link_local=is_link_local,
            is_reserved=is_reserved,
            compressed=compressed,
            expanded=expanded,
            ptr_record=ptr_record,
            integer_value=int(ip_obj),
            validation_error=None,
        )


ip_normalizer = IPNormalizer()
