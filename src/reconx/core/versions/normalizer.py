"""
ReconX Stage 20 — Version Normalization & Product Mapping Framework.
Provides robust parsing for semantic and non-semantic version strings,
OS distribution extraction, vendor standardization, and version family lineage.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from reconx.core.versions.models import NormalizedVersion

logger = logging.getLogger("reconx.core.versions.normalizer")


class VersionNormalizer:
    """Parses and standardizes arbitrary software version strings, vendors, and OS hints."""

    PRODUCT_CANONICAL_MAP: dict[str, tuple[str, str]] = {
        "nginx": ("NGINX", "F5 / NGINX"),
        "apache": ("Apache HTTP Server", "Apache Software Foundation"),
        "httpd": ("Apache HTTP Server", "Apache Software Foundation"),
        "apache-httpd": ("Apache HTTP Server", "Apache Software Foundation"),
        "openssh": ("OpenSSH", "OpenBSD Project"),
        "dropbear": ("Dropbear SSH", "Matt Johnston"),
        "mysql": ("MySQL", "Oracle Corporation"),
        "mariadb": ("MariaDB", "MariaDB Foundation"),
        "postgresql": ("PostgreSQL", "PostgreSQL Global Development Group"),
        "postgres": ("PostgreSQL", "PostgreSQL Global Development Group"),
        "mssql": ("Microsoft SQL Server", "Microsoft Corporation"),
        "microsoft sql server": ("Microsoft SQL Server", "Microsoft Corporation"),
        "redis": ("Redis", "Redis Ltd"),
        "mongodb": ("MongoDB", "MongoDB Inc."),
        "elasticsearch": ("Elasticsearch", "Elastic"),
        "opensearch": ("OpenSearch", "OpenSearch Project / AWS"),
        "microsoft-iis": ("Microsoft IIS", "Microsoft Corporation"),
        "iis": ("Microsoft IIS", "Microsoft Corporation"),
        "caddy": ("Caddy", "Caddy Web Server"),
        "lighttpd": ("Lighttpd", "Jan Kneschke"),
        "gunicorn": ("Gunicorn", "Python Software Foundation"),
        "uvicorn": ("Uvicorn", "Encode OSS"),
        "postfix": ("Postfix", "Wietse Venema"),
        "exim": ("Exim", "University of Cambridge"),
        "sendmail": ("Sendmail", "Proofpoint / Sendmail Consortium"),
        "dovecot": ("Dovecot", "Dovecot Oy"),
        "vsftpd": ("vsftpd", "Chris Evans"),
        "proftpd": ("ProFTPD", "ProFTPD Project"),
        "pure-ftpd": ("Pure-FTPd", "Pure-FTPd Team"),
        "filezilla": ("FileZilla Server", "Tim Kosse"),
        "k8s_api": ("Kubernetes API Server", "Cloud Native Computing Foundation (CNCF)"),
        "kubernetes": ("Kubernetes API Server", "Cloud Native Computing Foundation (CNCF)"),
        "mosquitto": ("Eclipse Mosquitto", "Eclipse Foundation"),
        "rabbitmq": ("RabbitMQ", "VMware / Broadcom"),
        "traefik": ("Traefik", "Traefik Labs"),
        "envoy": ("Envoy Proxy", "CNCF / Envoy Project"),
        "cloudflare": ("Cloudflare Edge Proxy", "Cloudflare, Inc."),
    }

    @classmethod
    def normalize_product(cls, raw_product: Optional[str]) -> tuple[str, Optional[str]]:
        """Normalize product name and identify vendor."""
        if not raw_product or not str(raw_product).strip():
            return "Unknown Product", None
        clean = raw_product.strip().lower()
        if clean in cls.PRODUCT_CANONICAL_MAP:
            return cls.PRODUCT_CANONICAL_MAP[clean]

        for key, (canon_prod, canon_vend) in cls.PRODUCT_CANONICAL_MAP.items():
            if key in clean:
                return canon_prod, canon_vend

        # Fallback capitalization
        return raw_product.strip().title(), None

    @classmethod
    def normalize_version(cls, raw_version: str, product_hint: Optional[str] = None) -> NormalizedVersion:
        """
        Parse raw version string into structured semantic components,
        release tags, and distribution suffixes. Never discards original raw version.
        """
        clean = (raw_version or "").strip()
        if not clean:
            return NormalizedVersion(
                raw_version=raw_version,
                is_semantic=False,
                formatted="unknown",
            )

        # Strip leading v or version
        v_stripped = re.sub(r"^(?:version|ver|v)\s*[:\-_]?\s*", "", clean, flags=re.IGNORECASE)

        # 1. Distro suffix extraction (e.g. 8.9p1 Ubuntu-3ubuntu0.10, 2.4.52 (Debian))
        distro_suffix: Optional[str] = None
        release: Optional[str] = None
        build: Optional[str] = None

        # Check for trailing distribution tokens in parentheses or space-separated
        distro_match = re.search(r"[\s\(\[]([A-Za-z0-9_\-\.~]*(?:ubuntu|debian|el\d|fc\d|alpine|arch|rhel|centos|freebsd|openbsd)[A-Za-z0-9_\-\.~]*)[\)\]]?", v_stripped, re.I)
        if distro_match:
            distro_suffix = distro_match.group(1).strip()
            v_stripped = v_stripped[:distro_match.start()].strip()

        # Check for OpenSSH style patch release: e.g. 8.9p1
        p_match = re.search(r"(\d+\.\d+)(p\d+)", v_stripped, re.I)
        if p_match:
            base_ver = p_match.group(1)
            release = p_match.group(2)
            v_stripped = base_ver

        # Check for pre-release (rc, beta, alpha)
        rc_match = re.search(r"[-_.]?(rc\d*|beta\d*|alpha\d*|dev\d*)", v_stripped, re.I)
        if rc_match:
            release = rc_match.group(1)
            v_stripped = v_stripped[:rc_match.start()].strip()

        # Check for build number
        build_match = re.search(r"\+([a-zA-Z0-9_\-\.]+)", v_stripped)
        if build_match:
            build = build_match.group(1)
            v_stripped = v_stripped[:build_match.start()].strip()

        # 2. Extract numeric version parts: X.Y.Z
        num_match = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?", v_stripped)
        major: Optional[int] = None
        minor: Optional[int] = None
        patch: Optional[int] = None
        is_semantic = False

        if num_match:
            major = int(num_match.group(1)) if num_match.group(1) is not None else None
            minor = int(num_match.group(2)) if num_match.group(2) is not None else None
            patch = int(num_match.group(3)) if num_match.group(3) is not None else None
            is_semantic = major is not None and minor is not None and patch is not None

        # Build clean formatted string
        parts = []
        if major is not None:
            parts.append(str(major))
            if minor is not None:
                parts.append(f".{minor}")
                if patch is not None:
                    parts.append(f".{patch}")
        base_formatted = "".join(parts) if parts else v_stripped
        if release:
            base_formatted += f"-{release}" if not release.startswith("p") else release
        if distro_suffix:
            base_formatted += f" ({distro_suffix})"

        return NormalizedVersion(
            raw_version=clean,
            major=major,
            minor=minor,
            patch=patch,
            build=build,
            release=release,
            distribution_suffix=distro_suffix,
            is_semantic=is_semantic,
            formatted=base_formatted or clean,
        )

    @classmethod
    def infer_os_from_banner(
        cls,
        banner: Optional[str],
        headers: Optional[dict[str, str]] = None,
    ) -> tuple[Optional[str], Optional[str]]:
        """
        Extract operating system hint and family naturally exposed in banner/headers.
        Strictly read-only; never claims confirmation without explicit banner text.
        """
        combined = (banner or "") + " "
        if headers:
            for k, v in headers.items():
                if k.lower() in ("server", "x-powered-by", "via"):
                    combined += f"{v} "

        low = combined.lower()

        if "ubuntu" in low:
            return "Ubuntu Linux", "Linux"
        if "debian" in low:
            return "Debian GNU/Linux", "Linux"
        if "centos" in low:
            return "CentOS Linux", "Linux"
        if "red hat" in low or "rhel" in low or "el8" in low or "el9" in low:
            return "Red Hat Enterprise Linux", "Linux"
        if "fedora" in low:
            return "Fedora Linux", "Linux"
        if "alpine" in low:
            return "Alpine Linux", "Linux"
        if "arch" in low:
            return "Arch Linux", "Linux"
        if "freebsd" in low:
            return "FreeBSD", "Unix"
        if "openbsd" in low:
            return "OpenBSD", "Unix"
        if "windows" in low or "microsoft-iis" in low or "win32" in low or "win64" in low:
            return "Windows Server", "Windows"
        if "darwin" in low or "macos" in low or "mac os" in low:
            return "macOS / Darwin", "macOS"

        return None, None

    @classmethod
    def determine_version_family(
        cls,
        product: str,
        normalized: Optional[NormalizedVersion],
    ) -> Optional[str]:
        """Derive standard version family lineage (e.g. Apache 2.4.x, OpenSSH 8.x)."""
        if not normalized or normalized.major is None:
            return None
        if normalized.minor is not None:
            return f"{product} {normalized.major}.{normalized.minor}.x"
        return f"{product} {normalized.major}.x"
