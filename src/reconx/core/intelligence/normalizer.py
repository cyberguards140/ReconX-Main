import hashlib
import ipaddress
import re
from typing import Any, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


class ReconNormalizer:
    """Robust, deterministic normalization and canonicalization engine for reconnaissance intelligence."""

    # Public suffix list common multi-part TLD patterns
    MULTI_PART_TLDS = {
        "co.uk", "org.uk", "gov.uk", "ac.uk",
        "co.nz", "net.nz", "org.nz",
        "com.au", "net.au", "org.au", "edu.au",
        "co.jp", "ne.jp", "ac.jp",
        "com.br", "net.br", "org.br",
        "com.sg", "edu.sg",
        "co.in", "net.in", "org.in", "gen.in", "firm.in", "ind.in",
    }

    @classmethod
    def normalize_domain(cls, domain: str) -> str:
        """Canonicalize domain or subdomain string to lowercase, stripped FQDN."""
        if not domain or not isinstance(domain, str):
            return ""
        clean = domain.strip().lower().rstrip(".")
        # Strip scheme if accidentally passed
        if clean.startswith("http://"):
            clean = clean[7:]
        elif clean.startswith("https://"):
            clean = clean[8:]
        # Strip path or port if present
        clean = clean.split("/")[0].split(":")[0].strip()
        return clean

    @classmethod
    def extract_root_domain(cls, fqdn: str) -> str:
        """Extract root domain from FQDN honoring multi-part TLDs."""
        norm = cls.normalize_domain(fqdn)
        if not norm:
            return ""
        parts = norm.split(".")
        if len(parts) <= 2:
            return norm

        # Check multi-part TLD
        last_two = ".".join(parts[-2:])
        if last_two in cls.MULTI_PART_TLDS:
            if len(parts) >= 3:
                return ".".join(parts[-3:])
            return norm

        return ".".join(parts[-2:])

    @classmethod
    def normalize_ip(cls, ip_str: str) -> str | None:
        """Canonicalize IPv4 or IPv6 address."""
        if not ip_str or not isinstance(ip_str, str):
            return None
        clean = ip_str.strip().strip("[]")
        try:
            ip_obj = ipaddress.ip_address(clean)
            return str(ip_obj)
        except ValueError:
            return None

    @classmethod
    def normalize_cidr(cls, cidr_str: str) -> str | None:
        """Validate and canonicalize CIDR range."""
        if not cidr_str or not isinstance(cidr_str, str):
            return None
        try:
            net = ipaddress.ip_network(cidr_str.strip(), strict=False)
            return str(net)
        except ValueError:
            return None

    @classmethod
    def normalize_url(cls, url: str) -> str:
        """Normalize URL: scheme lowercased, default ports removed, trailing slashes normalized, query params sorted."""
        if not url or not isinstance(url, str):
            return ""
        clean = url.strip()
        if not re.match(r"^https?://", clean, re.IGNORECASE):
            clean = f"http://{clean}"

        parsed = urlparse(clean)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()

        # Remove default ports
        if scheme == "http" and netloc.endswith(":80"):
            netloc = netloc[:-3]
        elif scheme == "https" and netloc.endswith(":443"):
            netloc = netloc[:-4]

        # Normalize path
        path = parsed.path or "/"
        # Collapse redundant consecutive slashes
        path = re.sub(r"/+", "/", path)
        if path != "/" and path.endswith("/"):
            path = path[:-1]

        # Sort query parameters deterministically
        query_parts = parse_qsl(parsed.query, keep_blank_values=True)
        sorted_query = urlencode(sorted(query_parts))

        return urlunparse((scheme, netloc, path, "", sorted_query, ""))

    @classmethod
    def parse_endpoint(cls, url: str, method: str = "GET") -> dict[str, Any]:
        """Extract canonical origin, path, parameters and endpoint ID."""
        norm_url = cls.normalize_url(url)
        parsed = urlparse(norm_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        query_params = [k for k, _ in parse_qsl(parsed.query, keep_blank_values=True)]
        clean_method = method.upper() if method else "GET"

        return {
            "origin": origin,
            "hostname": parsed.hostname or "",
            "port": parsed.port or (443 if parsed.scheme == "https" else 80),
            "scheme": parsed.scheme,
            "path": parsed.path or "/",
            "method": clean_method,
            "parameters": sorted(list(set(query_params))),
            "normalized_url": norm_url,
        }

    @classmethod
    def normalize_service(cls, host: str, port: int, protocol: str = "tcp", service_name: str | None = None) -> dict[str, Any]:
        """Normalize port and service definition."""
        clean_host = cls.normalize_domain(host) or cls.normalize_ip(host) or str(host).strip()
        clean_proto = (protocol or "tcp").lower()
        port_num = int(port) if port is not None else 80
        s_name = (service_name or "").lower().strip()
        if not s_name:
            if port_num in (80, 8080, 8000, 8888):
                s_name = "http"
            elif port_num in (443, 8443):
                s_name = "https"
            elif port_num == 22:
                s_name = "ssh"
            elif port_num == 53:
                s_name = "dns"
            elif port_num == 25:
                s_name = "smtp"
            elif port_num == 3306:
                s_name = "mysql"
            elif port_num == 5432:
                s_name = "postgresql"
            elif port_num == 6379:
                s_name = "redis"
            else:
                s_name = "unknown"

        return {
            "host": clean_host,
            "port": port_num,
            "protocol": clean_proto,
            "service": s_name,
            "canonical_id": f"service:{clean_host}:{port_num}:{clean_proto}",
        }

    @classmethod
    def parse_technology(cls, raw_tech: str) -> dict[str, str | None]:
        """Split technology and version banner into clean components (e.g. 'nginx/1.18.0' -> name: 'nginx', version: '1.18.0')."""
        if not raw_tech or not isinstance(raw_tech, str):
            return {"name": "unknown", "version": None}
        cleaned = raw_tech.strip()
        parts = re.split(r"[/:\s]+", cleaned, maxsplit=1)
        name = parts[0].strip()
        version = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
        # Clean version if it starts with 'v'
        if version and version.lower().startswith("v") and len(version) > 1 and version[1].isdigit():
            version = version[1:]
        return {"name": name, "version": version}

    @classmethod
    def generate_finding_fingerprint(cls, tool_id: str, title: str, severity: str, target: str) -> str:
        """Create deterministic fingerprint for vulnerability finding deduplication."""
        seed = f"{tool_id.lower().strip()}:{title.lower().strip()}:{severity.lower().strip()}:{target.lower().strip()}"
        return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]
