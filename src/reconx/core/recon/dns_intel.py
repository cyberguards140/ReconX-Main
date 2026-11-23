"""ReconX Domain & Infrastructure Intelligence Subsystem.

Collects root domains, subdomains, DNS records (A, AAAA, CNAME, MX, NS, TXT, SOA, CAA, PTR),
IP addresses, CIDRs, ASN network ownership observations, WHOIS/RDAP data, and TLS cert details.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
import ssl
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("reconx.core.recon.dns_intel")


class DNSIntelligenceEngine:
    """Performs deep DNS and infrastructure enumeration for authorized targets."""

    STANDARD_RECORD_TYPES = ("A", "AAAA", "CNAME", "MX", "NS", "TXT", "SOA", "CAA")

    @staticmethod
    def is_valid_domain(domain: str) -> bool:
        """Validate FQDN syntax."""
        if not domain or len(domain) > 255:
            return False
        clean = domain.rstrip(".")
        regex = r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,}$"
        return bool(re.match(regex, clean))

    @classmethod
    async def resolve_all_records(
        cls,
        domain: str,
        nameservers: list[str] | None = None,
        timeout: float = 3.0,
    ) -> dict[str, Any]:
        """Query all standard DNS record types concurrently."""
        clean_domain = domain.strip().lower().rstrip(".")
        results: dict[str, Any] = {
            "domain": clean_domain,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "records": {},
            "ips": [],
            "cnames": [],
            "nameservers": [],
            "mail_exchangers": [],
            "txt_entries": [],
            "soa": None,
            "caa": [],
        }

        # Try dnspython first if available, else fallback to socket
        try:
            import dns.asyncresolver
            import dns.resolver

            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = timeout
            resolver.lifetime = timeout
            if nameservers:
                resolver.nameservers = nameservers

            tasks = [
                cls._query_dns_record(resolver, clean_domain, rtype)
                for rtype in cls.STANDARD_RECORD_TYPES
            ]
            record_results = await asyncio.gather(*tasks, return_exceptions=True)

            for rtype, res in zip(cls.STANDARD_RECORD_TYPES, record_results):
                if isinstance(res, list) and res:
                    results["records"][rtype] = res
                    if rtype in ("A", "AAAA"):
                        results["ips"].extend(res)
                    elif rtype == "CNAME":
                        results["cnames"].extend(res)
                    elif rtype == "NS":
                        results["nameservers"].extend(res)
                    elif rtype == "MX":
                        results["mail_exchangers"].extend(res)
                    elif rtype == "TXT":
                        results["txt_entries"].extend(res)
                    elif rtype == "SOA" and res:
                        results["soa"] = res[0]
                    elif rtype == "CAA":
                        results["caa"].extend(res)

        except ImportError:
            # Fallback to standard library socket getaddrinfo
            loop = asyncio.get_running_loop()
            try:
                addr_infos = await loop.run_in_executor(
                    None, lambda: socket.getaddrinfo(clean_domain, None)
                )
                ips = list({sa[0] for *_, sa in addr_infos})
                results["records"]["A"] = [ip for ip in ips if ":" not in ip]
                results["records"]["AAAA"] = [ip for ip in ips if ":" in ip]
                results["ips"] = ips
            except Exception as e:
                logger.debug(f"Socket resolution failed for {clean_domain}: {e}")

        # Deduplicate IPs
        results["ips"] = sorted(list(set(results["ips"])))
        return results

    @staticmethod
    async def _query_dns_record(resolver: Any, domain: str, rtype: str) -> list[str]:
        try:
            answers = await resolver.resolve(domain, rtype)
            values = []
            for rdata in answers:
                val = rdata.to_text().strip('"')
                if rtype == "MX":
                    # e.g. "10 mail.example.com."
                    parts = val.split()
                    val = parts[-1].rstrip(".") if parts else val
                elif rtype in ("CNAME", "NS"):
                    val = val.rstrip(".")
                values.append(val)
            return values
        except Exception:
            return []

    @classmethod
    async def reverse_dns_lookup(cls, ip: str) -> list[str]:
        """Perform reverse DNS (PTR) resolution for an IP address."""
        clean_ip = ip.strip("[]").strip()
        loop = asyncio.get_running_loop()
        try:
            host_entry = await loop.run_in_executor(
                None, lambda: socket.gethostbyaddr(clean_ip)
            )
            names = [host_entry[0]] + list(host_entry[1])
            return sorted(list(set(n.rstrip(".") for n in names if n)))
        except Exception:
            return []

    @classmethod
    async def extract_asn_info(cls, ip: str) -> dict[str, Any]:
        """Extract approximate ASN and network ownership details for public IP."""
        clean_ip = ip.strip("[]").strip()
        try:
            ip_obj = ipaddress.ip_address(clean_ip)
            if ip_obj.is_private or ip_obj.is_loopback:
                return {
                    "ip": clean_ip,
                    "is_private": True,
                    "asn": "PRIVATE",
                    "asn_org": "Private / RFC1918 Internal Network",
                    "prefix": f"{clean_ip}/32",
                }
        except ValueError:
            return {"ip": clean_ip, "error": "Invalid IP address"}

        # Perform Team Cymru DNS-based ASN lookup: rev_ip.origin.asn.cymru.com
        asn_data = {
            "ip": clean_ip,
            "is_private": False,
            "asn": None,
            "asn_org": None,
            "prefix": None,
            "country": None,
        }

        try:
            import dns.asyncresolver

            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = 2.0
            resolver.lifetime = 2.0

            if ":" in clean_ip:
                # IPv6 reverse nibble format
                nibbles = "".join(reversed(ip_obj.exploded.replace(":", "")))
                query = f"{'.'.join(nibbles)}.origin6.asn.cymru.com"
            else:
                octets = clean_ip.split(".")
                query = f"{octets[3]}.{octets[2]}.{octets[1]}.{octets[0]}.origin.asn.cymru.com"

            answers = await resolver.resolve(query, "TXT")
            for rdata in answers:
                txt = rdata.to_text().strip('"')
                parts = [p.strip() for p in txt.split("|")]
                if len(parts) >= 3:
                    asn_data["asn"] = f"AS{parts[0]}"
                    asn_data["prefix"] = parts[1]
                    asn_data["country"] = parts[2]
                break

            # If ASN resolved, query AS name: AS{num}.asn.cymru.com
            if asn_data["asn"]:
                as_num = asn_data["asn"].replace("AS", "")
                name_answers = await resolver.resolve(f"AS{as_num}.asn.cymru.com", "TXT")
                for rdata in name_answers:
                    txt = rdata.to_text().strip('"')
                    parts = [p.strip() for p in txt.split("|")]
                    if len(parts) >= 5:
                        asn_data["asn_org"] = parts[4]
                    break
        except Exception as e:
            logger.debug(f"ASN lookup failed for {clean_ip}: {e}")

        return asn_data

    @classmethod
    async def fetch_tls_cert_details(
        cls,
        host: str,
        port: int = 443,
        timeout: float = 3.0,
    ) -> dict[str, Any]:
        """Connect via TLS and inspect x509 certificate subject, issuer, and SANs."""
        loop = asyncio.get_running_loop()

        def _get_cert() -> dict[str, Any]:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            with socket.create_connection((host, port), timeout=timeout) as sock:
                with context.wrap_socket(sock, server_hostname=host) as ssock:
                    cert = ssock.getpeercert(binary_form=False) or {}
                    cipher = ssock.cipher()
                    version = ssock.version()
                    return {
                        "subject": dict(x[0] for x in cert.get("subject", ())),
                        "issuer": dict(x[0] for x in cert.get("issuer", ())),
                        "notBefore": cert.get("notBefore"),
                        "notAfter": cert.get("notAfter"),
                        "subjectAltName": [val for typ, val in cert.get("subjectAltName", ()) if typ == "DNS"],
                        "cipher": cipher[0] if cipher else None,
                        "tls_version": version,
                    }

        try:
            return await loop.run_in_executor(None, _get_cert)
        except Exception as e:
            return {"host": host, "port": port, "error": str(e)}

    @classmethod
    async def whois_lookup(cls, domain: str, timeout: float = 5.0) -> dict[str, Any]:
        """Perform non-intrusive domain registration / WHOIS query via standard WHOIS protocol."""
        clean_domain = domain.strip().lower().rstrip(".")
        loop = asyncio.get_running_loop()

        def _socket_whois(query_domain: str, server: str = "whois.iana.org") -> str:
            with socket.create_connection((server, 43), timeout=timeout) as s:
                s.sendall(f"{query_domain}\r\n".encode("utf-8"))
                response = b""
                while True:
                    data = s.recv(4096)
                    if not data:
                        break
                    response += data
                return response.decode("utf-8", errors="replace")

        try:
            # Query IANA first to find authoritative registrar whois server
            iana_resp = await loop.run_in_executor(None, lambda: _socket_whois(clean_domain, "whois.iana.org"))
            refer_server = None
            for line in iana_resp.splitlines():
                if line.lower().startswith("refer:") or line.lower().startswith("whois:"):
                    parts = line.split(":", 1)
                    if len(parts) > 1 and parts[1].strip():
                        refer_server = parts[1].strip()
                        break

            target_server = refer_server or "whois.verisign-grs.com"
            raw_whois = await loop.run_in_executor(None, lambda: _socket_whois(clean_domain, target_server))

            # Parse common fields
            registrar = None
            creation_date = None
            expiry_date = None
            nameservers = []
            for line in raw_whois.splitlines():
                line_lower = line.lower()
                if "registrar:" in line_lower and not registrar:
                    registrar = line.split(":", 1)[1].strip()
                elif ("creation date:" in line_lower or "created:" in line_lower) and not creation_date:
                    creation_date = line.split(":", 1)[1].strip()
                elif (
                    "expiry date:" in line_lower
                    or "registry expiry date:" in line_lower
                    or "expiration date:" in line_lower
                ) and not expiry_date:
                    expiry_date = line.split(":", 1)[1].strip()
                elif "name server:" in line_lower:
                    ns_val = line.split(":", 1)[1].strip().lower().rstrip(".")
                    if ns_val and ns_val not in nameservers:
                        nameservers.append(ns_val)

            return {
                "domain": clean_domain,
                "server": target_server,
                "registrar": registrar,
                "creation_date": creation_date,
                "expiry_date": expiry_date,
                "nameservers": nameservers,
                "raw_text": raw_whois[:2048] if raw_whois else None,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.debug(f"WHOIS lookup failed for {clean_domain}: {e}")
            return {
                "domain": clean_domain,
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    @classmethod
    def generate_subdomain_permutations(
        cls,
        domain: str,
        known_subdomains: list[str] | None = None,
        custom_words: list[str] | None = None,
        limit: int = 200,
    ) -> list[str]:
        """Generate targeted subdomain permutations and alterations (e.g. dev-, -staging, -api)."""
        clean_domain = domain.strip().lower().rstrip(".")
        base_words = custom_words or [
            "dev", "devel", "stage", "staging", "prod", "production", "test", "testing",
            "qa", "uat", "api", "internal", "corp", "admin", "portal", "vpn", "mail",
            "app", "gateway", "auth", "login", "sso", "demo", "beta", "v1", "v2",
        ]
        separators = ["-", ""]
        candidates: set[str] = set()

        # 1. Base domain prefix mutations: dev.example.com, api.example.com
        for w in base_words:
            candidates.add(f"{w}.{clean_domain}")

        # 2. Known subdomains prefix / suffix mutations
        if known_subdomains:
            for sub in known_subdomains:
                sub_clean = sub.strip().lower().rstrip(".")
                if sub_clean.endswith(f".{clean_domain}"):
                    sub_prefix = sub_clean[: -len(f".{clean_domain}")]
                    for w in base_words:
                        for sep in separators:
                            candidates.add(f"{w}{sep}{sub_prefix}.{clean_domain}")
                            candidates.add(f"{sub_prefix}{sep}{w}.{clean_domain}")

        # 3. Numeric permutations: api1, api2, dev01
        for prefix in ["api", "dev", "app", "node", "server", "web"]:
            for num in ["1", "2", "01", "02"]:
                candidates.add(f"{prefix}{num}.{clean_domain}")

        return sorted(list(candidates))[:limit]
