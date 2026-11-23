"""ReconX Stage 29 — Virtual Host Candidate Management.

Collects, normalizes, deduplicates, and validates virtual host candidates from
discovered subdomains, TLS certificates, HTTP intelligence, crawl logs, web archives,
wordlists, and user input, strictly enforcing authorization scope and anti-SSRF rules.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

from reconx.core.vhost.models import (
    VirtualHostCandidate,
    VirtualHostCandidateSource,
    VirtualHostDiscoveryConfig,
)

logger = logging.getLogger("reconx.core.vhost.candidates")

HOSTNAME_REGEX = re.compile(
    r"^(?!-)[a-zA-Z0-9-]{1,63}(?<!-)(\.[a-zA-Z0-9-]{1,63})*\.?$"
)

COMMON_VHOST_PREFIXES = [
    "admin", "api", "app", "auth", "backend", "beta", "cdn", "cloud", "corp",
    "dashboard", "demo", "dev", "developer", "gateway", "idp", "internal",
    "login", "mail", "portal", "qa", "secure", "sso", "stage", "staging",
    "static", "test", "uat", "vpn", "webmail", "wiki", "ws"
]


class VirtualHostCandidateManager:
    """Manages candidate hostnames for virtual host discovery and correlation."""

    def __init__(self, config: Optional[VirtualHostDiscoveryConfig] = None):
        self.config = config or VirtualHostDiscoveryConfig()
        self.authorized_domains: Set[str] = {
            d.lower().strip() for d in self.config.authorized_domains if d.strip()
        }
        if self.config.target_host:
            # Extract root / apex domain from target_host if available
            host = self.config.target_host.lower().strip()
            parts = host.split(".")
            if len(parts) >= 2:
                base_domain = ".".join(parts[-2:])
                self.authorized_domains.add(base_domain)
            self.authorized_domains.add(host)

    @staticmethod
    def normalize_hostname(candidate: str) -> Optional[str]:
        """Normalize candidate string into a clean lowercase FQDN without trailing dot."""
        if not candidate:
            return None

        clean = candidate.strip().lower()
        # If it looks like a URL, extract netloc/hostname
        if "://" in clean:
            try:
                parsed = urlparse(clean)
                clean = (parsed.hostname or "").lower()
            except Exception:
                pass

        # Strip port if present
        if ":" in clean:
            clean = clean.split(":")[0]

        # Strip trailing dot
        clean = clean.rstrip(".")

        # Reject if empty, contains whitespace or forbidden characters (CRLF / control chars)
        if not clean or any(c in clean for c in (" ", "\r", "\n", "\t", "\0", "\\", "/", "@")):
            return None

        # Validate against RFC hostname regex
        if not HOSTNAME_REGEX.match(clean):
            return None

        return clean

    def is_in_scope(self, hostname: str) -> bool:
        """Check if hostname is within authorized reconnaissance scope."""
        if not self.authorized_domains:
            # If no explicit domain constraints provided, default to True for user-provided candidates
            return True

        norm = hostname.lower().rstrip(".")
        for auth_domain in self.authorized_domains:
            auth_clean = auth_domain.lower().rstrip(".")
            if norm == auth_clean or norm.endswith(f".{auth_clean}"):
                return True
        return False

    def build_candidates_from_prefixes(self, base_domain: str, prefixes: Optional[List[str]] = None) -> List[VirtualHostCandidate]:
        """Generate candidate hostnames by prepending common prefixes to a base domain."""
        norm_base = self.normalize_hostname(base_domain)
        if not norm_base:
            return []

        wordlist = prefixes or COMMON_VHOST_PREFIXES
        candidates: List[VirtualHostCandidate] = []
        for p in wordlist:
            prefix_clean = p.strip().lower()
            if not prefix_clean:
                continue
            vhost_name = f"{prefix_clean}.{norm_base}"
            in_scope = self.is_in_scope(vhost_name)
            candidates.append(
                VirtualHostCandidate(
                    hostname=vhost_name,
                    source=VirtualHostCandidateSource.WORDLIST,
                    in_scope=in_scope,
                    scheme="http",
                )
            )
        return candidates

    def collect_candidates(
        self,
        explicit_candidates: Optional[List[str]] = None,
        base_domain: Optional[str] = None,
        include_common_prefixes: bool = False,
        cross_stage_sources: Optional[Dict[str, List[str]]] = None,
    ) -> List[VirtualHostCandidate]:
        """Collect, normalize, deduplicate, and scope-validate candidate hostnames."""
        seen: Set[str] = set()
        results: List[VirtualHostCandidate] = []

        def add_candidate(hostname: str, source: VirtualHostCandidateSource, meta: Optional[Dict[str, Any]] = None):
            norm = self.normalize_hostname(hostname)
            if not norm or norm in seen:
                return
            seen.add(norm)
            in_scope = self.is_in_scope(norm)
            results.append(
                VirtualHostCandidate(
                    hostname=norm,
                    source=source,
                    in_scope=in_scope,
                    metadata=meta or {},
                )
            )

        # 1. Config candidates
        for c in self.config.candidates:
            add_candidate(c, VirtualHostCandidateSource.MANUAL_INPUT)

        # 2. Explicit candidates
        if explicit_candidates:
            for c in explicit_candidates:
                add_candidate(c, VirtualHostCandidateSource.MANUAL_INPUT)

        # 3. Base domain prefix generation
        effective_base = base_domain or self.config.target_host
        if effective_base and include_common_prefixes:
            prefix_cands = self.build_candidates_from_prefixes(effective_base)
            for pc in prefix_cands:
                add_candidate(pc.hostname, pc.source)

        # 4. Ingest from cross-stage sources
        if cross_stage_sources:
            for stage_name, hostnames in cross_stage_sources.items():
                source_enum = VirtualHostCandidateSource.SUBDOMAIN_DISCOVERY
                if "cert" in stage_name.lower():
                    source_enum = VirtualHostCandidateSource.CERTIFICATE_SAN
                elif "http" in stage_name.lower():
                    source_enum = VirtualHostCandidateSource.HTTP_INTELLIGENCE
                elif "crawl" in stage_name.lower():
                    source_enum = VirtualHostCandidateSource.CRAWL_DISCOVERY
                elif "archive" in stage_name.lower():
                    source_enum = VirtualHostCandidateSource.ARCHIVE_DISCOVERY
                elif "content" in stage_name.lower():
                    source_enum = VirtualHostCandidateSource.CONTENT_DISCOVERY

                for h in hostnames:
                    add_candidate(h, source_enum, meta={"source_stage": stage_name})

        # Cap at max_candidates if specified
        if self.config.max_candidates > 0 and len(results) > self.config.max_candidates:
            results = results[:self.config.max_candidates]

        logger.info(f"Collected {len(results)} normalized virtual host candidates (unique={len(seen)})")
        return results
