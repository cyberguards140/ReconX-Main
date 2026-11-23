"""
Authoritative enumerations and controlled registries for Stage 7
Unified Reconnaissance Intelligence Data Model & Provenance Architecture.
"""

from enum import Enum
from typing import Any


class AssetType(str, Enum):
    """Controlled, extensible registry of canonical reconnaissance asset types."""
    DOMAIN = "DOMAIN"
    SUBDOMAIN = "SUBDOMAIN"
    IPV4 = "IPV4"
    IPV6 = "IPV6"
    CIDR = "CIDR"
    ASN = "ASN"
    DNS_RECORD = "DNS_RECORD"
    NAMESERVER = "NAMESERVER"
    MAIL_SERVER = "MAIL_SERVER"
    URL = "URL"
    ENDPOINT = "ENDPOINT"
    SERVICE = "SERVICE"
    PORT = "PORT"
    CERTIFICATE = "CERTIFICATE"
    TECHNOLOGY = "TECHNOLOGY"
    JAVASCRIPT = "JAVASCRIPT"
    API_ENDPOINT = "API_ENDPOINT"
    PARAMETER = "PARAMETER"
    CLOUD_RESOURCE = "CLOUD_RESOURCE"
    ORGANIZATION = "ORGANIZATION"

    @classmethod
    def from_str(cls, val: Any) -> "AssetType":
        """Resolve arbitrary string or AssetType to canonical AssetType with alias handling."""
        if isinstance(val, cls):
            return val
        s = str(val or "").strip()
        if "." in s and (s.startswith("AssetType.") or s.startswith("assettype.")):
            s = s.split(".")[-1]
        cleaned = s.upper()
        aliases = {
            "IP": cls.IPV4,
            "HOST": cls.DOMAIN,
            "HOSTNAME": cls.DOMAIN,
            "FQDN": cls.SUBDOMAIN,
            "PATH": cls.ENDPOINT,
            "ROUTE": cls.ENDPOINT,
            "SCRIPT": cls.JAVASCRIPT,
            "JS": cls.JAVASCRIPT,
            "API": cls.API_ENDPOINT,
            "TECH": cls.TECHNOLOGY,
            "CERT": cls.CERTIFICATE,
            "TLS": cls.CERTIFICATE,
            "NETBLOCK": cls.CIDR,
            "NETWORK": cls.CIDR,
            "AS": cls.ASN,
            "AUTONOMOUS_SYSTEM": cls.ASN,
            "NS": cls.NAMESERVER,
            "MX": cls.MAIL_SERVER,
        }
        if cleaned in aliases:
            return aliases[cleaned]
        for member in cls:
            if member.value == cleaned:
                return member
        return cls.DOMAIN


class ObservationType(str, Enum):
    """Controlled registry of observation categories."""
    # DNS Observations
    DNS_A = "dns.a"
    DNS_AAAA = "dns.aaaa"
    DNS_CNAME = "dns.cname"
    DNS_MX = "dns.mx"
    DNS_TXT = "dns.txt"
    DNS_NS = "dns.ns"
    DNS_SOA = "dns.soa"
    DNS_PTR = "dns.ptr"

    # HTTP & Web Observations
    HTTP_RESPONSE = "http.response"
    HTTP_HEADER = "http.header"
    HTTP_REDIRECT = "http.redirect"
    HTTP_CERTIFICATE = "http.tls_cert"

    # Service & Network Observations
    PORT_OPEN = "service.port_open"
    SERVICE_BANNER = "service.banner"
    SERVICE_VERSION = "service.version"

    # Technology & Software Observations
    TECH_DETECTED = "technology.detected"
    FRAMEWORK_DETECTED = "technology.framework"
    SERVER_DETECTED = "technology.server"

    # TLS & Security Observations
    TLS_CERTIFICATE = "tls.certificate"
    TLS_SAN = "tls.san"
    EMAIL_SECURITY_SPF = "email.spf"
    EMAIL_SECURITY_DMARC = "email.dmarc"
    EMAIL_SECURITY_DKIM = "email.dkim"

    # Crawling & Endpoint Discovery Observations
    URL_DISCOVERED = "crawling.url"
    ENDPOINT_DISCOVERED = "crawling.endpoint"
    JS_REFERENCE = "javascript.reference"
    API_SCHEMA = "api.schema"
    PARAMETER_DISCOVERED = "crawling.parameter"

    # Infrastructure Observations
    ASN_OBSERVED = "infrastructure.asn"
    CLOUD_PROVIDER = "infrastructure.cloud"
    GENERIC_OBSERVATION = "observation.generic"


class RelationshipType(str, Enum):
    """Authoritative semantic relationship types between assets."""
    RESOLVES_TO = "RESOLVES_TO"
    SUBDOMAIN_OF = "SUBDOMAIN_OF"
    PARENT_OF = "PARENT_OF"
    HOSTS = "HOSTS"
    RUNS_SERVICE = "RUNS_SERVICE"
    EXPOSES = "EXPOSES"
    USES_TECHNOLOGY = "USES_TECHNOLOGY"
    HAS_MX = "HAS_MX"
    HAS_NS = "HAS_NS"
    CERT_COVERS = "CERT_COVERS"
    PART_OF_ASN = "PART_OF_ASN"
    PART_OF_CIDR = "PART_OF_CIDR"
    REFERENCES_JS = "REFERENCES_JS"
    REFERENCES_API = "REFERENCES_API"
    REDIRECTS_TO = "REDIRECTS_TO"
    CONTAINS_ENDPOINT = "CONTAINS_ENDPOINT"
    BELONGS_TO_ORG = "BELONGS_TO_ORG"


class AssetStatus(str, Enum):
    """Lifecycle status of an intelligence asset."""
    DISCOVERED = "DISCOVERED"
    ACTIVE = "ACTIVE"
    UNCHANGED = "UNCHANGED"
    CHANGED = "CHANGED"
    STALE = "STALE"
    REAPPEARED = "REAPPEARED"
    RETIRED = "RETIRED"


class ConfidenceLevel(str, Enum):
    """Confidence scoring indicator."""
    CONFIRMED = "CONFIRMED"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFERRED = "INFERRED"

    @property
    def score(self) -> float:
        mapping = {
            ConfidenceLevel.CONFIRMED: 1.0,
            ConfidenceLevel.HIGH: 0.85,
            ConfidenceLevel.MEDIUM: 0.60,
            ConfidenceLevel.LOW: 0.35,
            ConfidenceLevel.INFERRED: 0.20,
        }
        return mapping.get(self, 0.5)
