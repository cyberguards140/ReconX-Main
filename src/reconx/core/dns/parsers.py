"""
ReconX Stage 12 — DNS Record Parsers & Normalization Engine.
Parses, decodes, and structures DNS response rdata into normalized representations
for all supported standard and extended record types, including SPF, DMARC, and CAA policies.
"""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Any

from reconx.core.dns.models import (
    DNSRecordType,
    DNSResponseCode,
    NormalizedDNSRecord,
)

logger = logging.getLogger("reconx.core.dns.parsers")


class DNSRecordParser:
    """Parses raw dnspython rdata objects and wire text into structured records."""

    @staticmethod
    def generate_record_id(query_name: str, rtype: str, rvalue: str) -> str:
        """Deterministic fingerprint ID for DNS record deduplication and provenance."""
        raw_key = f"{query_name.strip().lower()}:{rtype.strip().upper()}:{rvalue.strip()}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:16]

    @classmethod
    def parse_rdata(
        cls,
        query_name: str,
        normalized_domain: str,
        rtype: DNSRecordType,
        rdata_obj: Any,
        ttl: int = 300,
        resolver: str = "system",
        duration_ms: float = 0.0,
        is_authoritative: bool = False,
        source: str = "native_resolver",
    ) -> NormalizedDNSRecord:
        """
        Normalize arbitrary dnspython rdata or string into a structured NormalizedDNSRecord.
        """
        raw_val = str(rdata_obj).strip().strip('"')
        parsed_fields: dict[str, Any] = {}

        # 1. Core Records
        if rtype == DNSRecordType.A:
            parsed_fields["ip"] = raw_val
        elif rtype == DNSRecordType.AAAA:
            parsed_fields["ip"] = raw_val
        elif rtype == DNSRecordType.CNAME:
            target = str(getattr(rdata_obj, "target", raw_val)).rstrip(".")
            parsed_fields["target"] = target
            raw_val = target
        elif rtype == DNSRecordType.NS:
            target = str(getattr(rdata_obj, "target", raw_val)).rstrip(".")
            parsed_fields["nameserver"] = target
            raw_val = target
        elif rtype == DNSRecordType.PTR:
            target = str(getattr(rdata_obj, "target", raw_val)).rstrip(".")
            parsed_fields["ptr"] = target
            raw_val = target
        elif rtype == DNSRecordType.MX:
            pref = getattr(rdata_obj, "preference", None)
            exchange = getattr(rdata_obj, "exchange", None)
            if pref is not None and exchange is not None:
                parsed_fields["preference"] = int(pref)
                parsed_fields["exchange"] = str(exchange).rstrip(".")
                raw_val = f"{pref} {str(exchange).rstrip('.')}"
            else:
                parts = raw_val.split()
                if len(parts) >= 2 and parts[0].isdigit():
                    parsed_fields["preference"] = int(parts[0])
                    parsed_fields["exchange"] = parts[1].rstrip(".")
        elif rtype == DNSRecordType.SOA:
            mname = getattr(rdata_obj, "mname", None)
            rname = getattr(rdata_obj, "rname", None)
            serial = getattr(rdata_obj, "serial", None)
            refresh = getattr(rdata_obj, "refresh", None)
            retry = getattr(rdata_obj, "retry", None)
            expire = getattr(rdata_obj, "expire", None)
            minimum = getattr(rdata_obj, "minimum", None)
            if mname and rname:
                parsed_fields.update({
                    "primary_ns": str(mname).rstrip("."),
                    "admin_email": str(rname).rstrip(".").replace(".", "@", 1),
                    "serial": int(serial or 0),
                    "refresh": int(refresh or 0),
                    "retry": int(retry or 0),
                    "expire": int(expire or 0),
                    "minimum_ttl": int(minimum or 0),
                })
        elif rtype == DNSRecordType.TXT:
            # Multi-segment strings handling
            strings = getattr(rdata_obj, "strings", None)
            if strings:
                text_content = "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in strings)
                raw_val = text_content
            parsed_fields["text"] = raw_val
            if raw_val.startswith("v=spf1"):
                parsed_fields["txt_type"] = "SPF"
                parsed_fields["spf_data"] = cls.parse_spf_text(raw_val)
            elif raw_val.startswith("v=DMARC1"):
                parsed_fields["txt_type"] = "DMARC"
                parsed_fields["dmarc_data"] = cls.parse_dmarc_text(raw_val)
        elif rtype == DNSRecordType.CAA:
            flags = getattr(rdata_obj, "flags", None)
            tag = getattr(rdata_obj, "tag", None)
            val = getattr(rdata_obj, "value", None)
            if flags is not None and tag and val is not None:
                tag_str = tag.decode("utf-8", errors="replace") if isinstance(tag, bytes) else str(tag)
                val_str = val.decode("utf-8", errors="replace") if isinstance(val, bytes) else str(val).strip('"')
                parsed_fields["flags"] = int(flags)
                parsed_fields["tag"] = tag_str
                parsed_fields["value"] = val_str
                raw_val = f"{flags} {tag_str} \"{val_str}\""
            else:
                parts = raw_val.split(None, 2)
                if len(parts) >= 3 and parts[0].isdigit():
                    parsed_fields["flags"] = int(parts[0])
                    parsed_fields["tag"] = parts[1]
                    parsed_fields["value"] = parts[2].strip('"')

        # 2. Extended Records
        elif rtype == DNSRecordType.SRV:
            prio = getattr(rdata_obj, "priority", None)
            weight = getattr(rdata_obj, "weight", None)
            port = getattr(rdata_obj, "port", None)
            target = getattr(rdata_obj, "target", None)
            if prio is not None and port is not None:
                parsed_fields["priority"] = int(prio)
                parsed_fields["weight"] = int(weight or 0)
                parsed_fields["port"] = int(port)
                parsed_fields["target"] = str(target).rstrip(".")
                raw_val = f"{prio} {weight} {port} {str(target).rstrip('.')}"
            else:
                parts = raw_val.split()
                if len(parts) >= 4 and parts[0].isdigit():
                    parsed_fields["priority"] = int(parts[0])
                    parsed_fields["weight"] = int(parts[1])
                    parsed_fields["port"] = int(parts[2])
                    parsed_fields["target"] = parts[3].rstrip(".")
        elif rtype == DNSRecordType.DNSKEY:
            flags = getattr(rdata_obj, "flags", None)
            protocol = getattr(rdata_obj, "protocol", None)
            algorithm = getattr(rdata_obj, "algorithm", None)
            key = getattr(rdata_obj, "key", None)
            if flags is not None and algorithm is not None:
                parsed_fields["flags"] = int(flags)
                parsed_fields["protocol"] = int(protocol or 3)
                parsed_fields["algorithm"] = int(algorithm)
                parsed_fields["is_sep_ksk"] = bool(int(flags) & 1)
                parsed_fields["is_zone_key"] = bool(int(flags) & 256)
            else:
                parts = raw_val.split(None, 3)
                if len(parts) >= 3 and parts[0].isdigit():
                    parsed_fields["flags"] = int(parts[0])
                    parsed_fields["protocol"] = int(parts[1])
                    parsed_fields["algorithm"] = int(parts[2])
                    parsed_fields["is_sep_ksk"] = bool(int(parts[0]) & 1)
                    parsed_fields["is_zone_key"] = bool(int(parts[0]) & 256)
        elif rtype == DNSRecordType.DS:
            key_tag = getattr(rdata_obj, "key_tag", None)
            algorithm = getattr(rdata_obj, "algorithm", None)
            digest_type = getattr(rdata_obj, "digest_type", None)
            if key_tag is not None and algorithm is not None:
                parsed_fields["key_tag"] = int(key_tag)
                parsed_fields["algorithm"] = int(algorithm)
                parsed_fields["digest_type"] = int(digest_type or 1)
            else:
                parts = raw_val.split(None, 3)
                if len(parts) >= 3 and parts[0].isdigit():
                    parsed_fields["key_tag"] = int(parts[0])
                    parsed_fields["algorithm"] = int(parts[1])
                    parsed_fields["digest_type"] = int(parts[2])
        elif rtype in (DNSRecordType.HTTPS, DNSRecordType.SVCB):
            priority = getattr(rdata_obj, "priority", None)
            target = getattr(rdata_obj, "target", None)
            if priority is not None:
                parsed_fields["priority"] = int(priority)
                parsed_fields["target"] = str(target).rstrip(".")
            else:
                parts = raw_val.split(None, 2)
                if len(parts) >= 1 and parts[0].isdigit():
                    parsed_fields["priority"] = int(parts[0])
                    if len(parts) >= 2:
                        parsed_fields["target"] = parts[1].rstrip(".")
        elif rtype == DNSRecordType.TLSA:
            usage = getattr(rdata_obj, "usage", None)
            selector = getattr(rdata_obj, "selector", None)
            mtype = getattr(rdata_obj, "mtype", None)
            if usage is not None:
                parsed_fields["usage"] = int(usage)
                parsed_fields["selector"] = int(selector or 0)
                parsed_fields["matching_type"] = int(mtype or 0)
            else:
                parts = raw_val.split(None, 3)
                if len(parts) >= 3 and parts[0].isdigit():
                    parsed_fields["usage"] = int(parts[0])
                    parsed_fields["selector"] = int(parts[1])
                    parsed_fields["matching_type"] = int(parts[2])
        elif rtype == DNSRecordType.SSHFP:
            algorithm = getattr(rdata_obj, "algorithm", None)
            fp_type = getattr(rdata_obj, "fp_type", None)
            if algorithm is not None:
                parsed_fields["algorithm"] = int(algorithm)
                parsed_fields["fp_type"] = int(fp_type or 1)
            else:
                parts = raw_val.split(None, 2)
                if len(parts) >= 2 and parts[0].isdigit():
                    parsed_fields["algorithm"] = int(parts[0])
                    parsed_fields["fp_type"] = int(parts[1])
        elif rtype == DNSRecordType.URI:
            priority = getattr(rdata_obj, "priority", None)
            weight = getattr(rdata_obj, "weight", None)
            target = getattr(rdata_obj, "target", None)
            if priority is not None:
                parsed_fields["priority"] = int(priority)
                parsed_fields["weight"] = int(weight or 0)
                parsed_fields["target"] = str(target).strip('"')
            else:
                parts = raw_val.split(None, 2)
                if len(parts) >= 3 and parts[0].isdigit():
                    parsed_fields["priority"] = int(parts[0])
                    parsed_fields["weight"] = int(parts[1])
                    parsed_fields["target"] = parts[2].strip('"')

        rec_id = cls.generate_record_id(query_name, rtype.value, raw_val)

        return NormalizedDNSRecord(
            record_id=rec_id,
            query_name=query_name.strip().lower().rstrip("."),
            normalized_domain=normalized_domain.strip().lower().rstrip("."),
            record_type=rtype,
            record_value=raw_val,
            ttl=int(ttl),
            record_class="IN",
            raw_data={"raw_string": raw_val},
            parsed_fields=parsed_fields,
            resolver=resolver,
            response_code=DNSResponseCode.NOERROR,
            duration_ms=duration_ms,
            source=source,
            is_authoritative=is_authoritative,
        )

    @classmethod
    def parse_spf_text(cls, text: str) -> dict[str, Any]:
        """Parse SPF mechanism strings safely."""
        mechanisms = text.split()
        data: dict[str, Any] = {
            "version": "spf1",
            "all_qualifier": None,
            "mechanisms": [],
            "includes": [],
            "ip4": [],
            "ip6": [],
        }
        for item in mechanisms[1:]:
            item_clean = item.strip()
            data["mechanisms"].append(item_clean)
            if item_clean.endswith("all"):
                data["all_qualifier"] = item_clean[0] if item_clean[0] in ("+", "-", "~", "?") else "+"
            elif item_clean.startswith("include:"):
                data["includes"].append(item_clean[8:])
            elif item_clean.startswith("ip4:"):
                data["ip4"].append(item_clean[4:])
            elif item_clean.startswith("ip6:"):
                data["ip6"].append(item_clean[4:])
        return data

    @classmethod
    def parse_dmarc_text(cls, text: str) -> dict[str, Any]:
        """Parse DMARC policy tags safely."""
        tags: dict[str, Any] = {}
        parts = text.split(";")
        for part in parts:
            if "=" in part:
                k, v = part.split("=", 1)
                k_clean = k.strip().lower()
                v_clean = v.strip()
                tags[k_clean] = v_clean
        return {
            "policy": tags.get("p", "none"),
            "subdomain_policy": tags.get("sp"),
            "percentage": int(tags.get("pct", 100)) if str(tags.get("pct", "")).isdigit() else 100,
            "rua": [a.strip() for a in tags.get("rua", "").split(",") if a.strip()],
            "ruf": [f.strip() for f in tags.get("ruf", "").split(",") if f.strip()],
            "adkim": tags.get("adkim", "r"),
            "aspf": tags.get("aspf", "r"),
        }


# Global singleton instance
dns_parser = DNSRecordParser()
