"""
Deterministic Identity Resolution and Canonicalization Engine for Stage 7.
Enforces rigorous entity identity keys across heterogeneous reconnaissance sources.
"""

from dataclasses import dataclass
import hashlib
import ipaddress
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from reconx.core.intelligence.enums import AssetType


@dataclass(frozen=True)
class CanonicalIdentity:
    """Immutable identity tuple for a canonical reconnaissance entity."""
    canonical_id: str
    asset_type: AssetType
    canonical_value: str
    normalized_value: str
    display_value: str


class Canonicalizer:
    """Authoritative entity canonicalization standards for ReconX."""

    @classmethod
    def canonicalize_domain(cls, domain: str) -> str:
        """Canonicalize domain/subdomain: lowercase, strip dot/scheme/path, IDN decode."""
        if not domain or not isinstance(domain, str):
            return ""
        clean = domain.strip().lower().rstrip(".")
        if clean.startswith("http://"):
            clean = clean[7:]
        elif clean.startswith("https://"):
            clean = clean[8:]
        clean = clean.split("/")[0].split(":")[0].strip()

        # Handle IDN / Punycode
        try:
            if clean.startswith("xn--") or ".xn--" in clean:
                clean = clean.encode("ascii").decode("idna").lower()
        except Exception:
            pass

        return clean

    @classmethod
    def canonicalize_ipv4(cls, ip_str: str) -> str:
        """Parse and canonicalize standard IPv4 address."""
        clean = ip_str.strip().strip("[]")
        # Check if IPv4-mapped IPv6 (::ffff:192.0.2.1)
        if clean.lower().startswith("::ffff:") and "." in clean:
            clean = clean[7:]
        obj = ipaddress.IPv4Address(clean)
        return str(obj)

    @classmethod
    def canonicalize_ipv6(cls, ip_str: str) -> str:
        """Canonicalize IPv6 address to strict RFC 5952 representation."""
        clean = ip_str.strip().strip("[]")
        obj = ipaddress.IPv6Address(clean)
        return obj.compressed.lower()

    @classmethod
    def canonicalize_ip(cls, ip_str: str) -> tuple[AssetType, str]:
        """Detect and canonicalize either IPv4 or IPv6."""
        clean = ip_str.strip().strip("[]")
        try:
            if ":" in clean and "." not in clean:
                return AssetType.IPV6, cls.canonicalize_ipv6(clean)
            elif clean.lower().startswith("::ffff:") and "." in clean:
                return AssetType.IPV4, cls.canonicalize_ipv4(clean)
            return AssetType.IPV4, cls.canonicalize_ipv4(clean)
        except ValueError:
            # Fallback
            return AssetType.IPV4, clean.lower()

    @classmethod
    def canonicalize_cidr(cls, cidr_str: str) -> str:
        """Validate and canonicalize CIDR network range."""
        net = ipaddress.ip_network(cidr_str.strip(), strict=False)
        return str(net).lower()

    @classmethod
    def canonicalize_asn(cls, asn_val: str | int) -> str:
        """Canonicalize Autonomous System Number: AS<num>."""
        s = str(asn_val).strip().upper()
        digits = re.sub(r"[^\d]", "", s)
        if digits:
            return f"AS{digits}"
        return s

    @classmethod
    def canonicalize_url(cls, url: str) -> str:
        """
        Normalize URL without collapsing distinct paths or query params.
        HTTP and HTTPS remain strictly distinct.
        """
        clean = url.strip()
        if not re.match(r"^https?://", clean, re.IGNORECASE):
            clean = f"http://{clean}"

        parsed = urlparse(clean)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()

        # Strip standard default ports
        if scheme == "http" and netloc.endswith(":80"):
            netloc = netloc[:-3]
        elif scheme == "https" and netloc.endswith(":443"):
            netloc = netloc[:-4]

        # Normalize path while preserving distinct directory boundaries
        path = parsed.path or "/"
        path = re.sub(r"/+", "/", path)
        if path != "/" and path.endswith("/"):
            path = path[:-1]

        # Deterministically sort query parameters
        query_parts = parse_qsl(parsed.query, keep_blank_values=True)
        sorted_query = urlencode(sorted(query_parts))

        return urlunparse((scheme, netloc, path, "", sorted_query, ""))

    @classmethod
    def infer_asset_type(cls, val: str) -> AssetType:
        """Infer canonical AssetType from raw value structure."""
        s = (val or "").strip()
        if not s:
            return AssetType.DOMAIN
        if s.upper().startswith("AS") and s[2:].isdigit():
            return AssetType.ASN
        if "/" in s and not s.startswith("http://") and not s.startswith("https://"):
            try:
                ipaddress.ip_network(s, strict=False)
                return AssetType.CIDR
            except ValueError:
                pass
        if s.startswith("http://") or s.startswith("https://"):
            return AssetType.URL
        try:
            ipaddress.ip_address(s.strip("[]"))
            if ":" in s:
                return AssetType.IPV6
            return AssetType.IPV4
        except ValueError:
            pass
        if "." in s and not s.endswith(".js"):
            return AssetType.DOMAIN
        if s.endswith(".js"):
            return AssetType.JAVASCRIPT
        return AssetType.DOMAIN

    @classmethod
    def canonicalize_port_service(
        cls,
        host: str,
        port: int,
        protocol: str = "tcp",
    ) -> str:
        """Canonicalize service/port endpoint: host:port/proto."""
        clean_host = cls.canonicalize_domain(host) or host.strip().lower()
        clean_proto = (protocol or "tcp").lower().strip()
        return f"{clean_host}:{int(port)}/{clean_proto}"

    @classmethod
    def canonicalize_cert_fingerprint(cls, fp: str) -> str:
        """Canonicalize certificate SHA-256 fingerprint."""
        clean = re.sub(r"[\s:]", "", fp.strip().lower())
        return clean

    @classmethod
    def resolve_identity(
        cls,
        asset_type: AssetType | str,
        value: str,
        **kwargs: Any,
    ) -> CanonicalIdentity:
        """
        Generate deterministic CanonicalIdentity for any reconnaissance entity.
        Returns stable canonical_id URN: <type>:<canonical_value>.
        """
        atype = AssetType.from_str(str(asset_type))
        raw_val = (value or "").strip()

        if atype in (AssetType.DOMAIN, AssetType.SUBDOMAIN, AssetType.NAMESERVER, AssetType.MAIL_SERVER):
            canon = cls.canonicalize_domain(raw_val)
            norm = canon
            disp = canon
            # Distinguish root domains vs subdomains
            parts = canon.split(".")
            if atype == AssetType.DOMAIN and len(parts) > 2 and parts[-2] not in ("co", "org", "gov", "com", "net"):
                atype = AssetType.SUBDOMAIN
        elif atype in (AssetType.IPV4, AssetType.IPV6):
            detected_type, canon = cls.canonicalize_ip(raw_val)
            atype = detected_type
            norm = canon
            disp = canon
        elif atype == AssetType.CIDR:
            canon = cls.canonicalize_cidr(raw_val)
            norm = canon
            disp = canon
        elif atype == AssetType.ASN:
            canon = cls.canonicalize_asn(raw_val)
            norm = canon
            disp = canon
        elif atype in (AssetType.URL, AssetType.ENDPOINT, AssetType.JAVASCRIPT, AssetType.API_ENDPOINT):
            canon = cls.canonicalize_url(raw_val)
            norm = canon
            disp = canon
        elif atype in (AssetType.PORT, AssetType.SERVICE):
            port_num = kwargs.get("port")
            proto = kwargs.get("protocol", "tcp")
            if port_num is not None:
                canon = cls.canonicalize_port_service(raw_val, int(port_num), proto)
            elif ":" in raw_val:
                canon = raw_val.strip().lower()
            else:
                canon = f"{raw_val}:80/tcp"
            norm = canon
            disp = canon
        elif atype == AssetType.CERTIFICATE:
            canon = cls.canonicalize_cert_fingerprint(raw_val)
            norm = canon
            disp = f"SHA256:{canon[:16]}..." if len(canon) >= 16 else canon
        elif atype == AssetType.TECHNOLOGY:
            canon = raw_val.strip().lower()
            norm = canon
            disp = raw_val.strip()
        else:
            canon = raw_val.strip().lower()
            norm = canon
            disp = raw_val.strip()

        # Stable canonical URN identifier
        canonical_id = f"{atype.value.lower()}:{canon}"

        return CanonicalIdentity(
            canonical_id=canonical_id,
            asset_type=atype,
            canonical_value=canon,
            normalized_value=norm,
            display_value=disp,
        )
