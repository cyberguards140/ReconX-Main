"""ReconX Stage 25 — Scope and Authorization Validator.

Enforces strict reconnaissance boundaries, preventing SSRF against internal/cloud networks
and distinguishing same-origin, same-host, approved subdomain, and external targets.
"""

from __future__ import annotations

import logging
from typing import Optional, Set
from urllib.parse import urlsplit

from reconx.core.crawler.models import CrawlConfig, ScopeDecision, ScopeRuleType
from reconx.core.http.security import HttpSecurityValidator

logger = logging.getLogger("reconx.core.crawler.scope")


class ScopeValidator:
    """Enforces target authorization boundaries and anti-SSRF policies."""

    def __init__(self, config: CrawlConfig):
        self.config = config
        self.target = config.target
        self.scope_type = config.scope_type
        self.allow_private = config.allow_private

        # Parse seed target
        target_norm = HttpSecurityValidator.normalize_target_url(self.target)
        parsed = urlsplit(target_norm)
        self.target_scheme = (parsed.scheme or "https").lower()
        self.target_hostname = (parsed.hostname or "").lower()
        self.target_port = parsed.port or (443 if self.target_scheme == "https" else 80)
        self.target_origin = f"{self.target_scheme}://{self.target_hostname}:{self.target_port}"

        # Build allowed host set
        self.allowed_hosts: Set[str] = {h.lower().strip() for h in config.allowed_hosts}
        self.allowed_hosts.add(self.target_hostname)

        # Registrable domain extraction hint (base domain)
        parts = self.target_hostname.split(".")
        if len(parts) >= 2:
            self.target_domain = ".".join(parts[-2:])
        else:
            self.target_domain = self.target_hostname

    def is_ssrf_safe(self, hostname_or_ip: str) -> bool:
        """Check if target host conforms to public scope / anti-SSRF boundaries."""
        if self.allow_private:
            return True
        test_url = f"https://{hostname_or_ip}" if not hostname_or_ip.startswith("http") else hostname_or_ip
        try:
            is_safe, _, _ = HttpSecurityValidator.validate_scope(test_url, allow_private=False)
            return is_safe
        except Exception as e:
            logger.debug(f"SSRF validation exception for {hostname_or_ip}: {e}")
            return False

    def evaluate(self, candidate_url: str) -> tuple[bool, ScopeDecision]:
        """Evaluate candidate URL against configured crawl scope rules.
        
        Returns:
            Tuple of (is_in_scope: bool, decision: ScopeDecision).
        """
        if not candidate_url or not candidate_url.strip():
            return False, ScopeDecision.UNKNOWN

        parsed = urlsplit(candidate_url.strip())
        cand_scheme = (parsed.scheme or "").lower()
        cand_hostname = (parsed.hostname or "").lower()

        if not cand_hostname:
            return False, ScopeDecision.UNKNOWN

        # Scheme check
        if cand_scheme not in self.config.allowed_schemes:
            return False, ScopeDecision.OUT_OF_SCOPE

        cand_port = parsed.port or (443 if cand_scheme == "https" else 80)
        cand_origin = f"{cand_scheme}://{cand_hostname}:{cand_port}"

        # Anti-SSRF check
        if not self.is_ssrf_safe(cand_hostname):
            logger.warning(f"Crawl scope blocked restricted/private IP or cloud metadata: {cand_hostname}")
            return False, ScopeDecision.PRIVATE_ADDRESS

        # Decision classification
        is_same_host = (cand_hostname == self.target_hostname)
        is_same_origin = (cand_origin == self.target_origin)
        is_approved_subdomain = (
            cand_hostname.endswith(f".{self.target_domain}") or
            cand_hostname in self.allowed_hosts
        )

        if self.scope_type == ScopeRuleType.EXACT_ORIGIN:
            if is_same_origin:
                return True, ScopeDecision.SAME_ORIGIN
            return False, ScopeDecision.OUT_OF_SCOPE

        elif self.scope_type == ScopeRuleType.EXACT_HOSTNAME:
            if is_same_host:
                return True, ScopeDecision.SAME_HOSTNAME
            return False, ScopeDecision.OUT_OF_SCOPE

        elif self.scope_type == ScopeRuleType.DOMAIN_AND_APPROVED_SUBDOMAINS:
            if is_same_host:
                return True, ScopeDecision.SAME_HOSTNAME
            elif is_approved_subdomain:
                return True, ScopeDecision.APPROVED_SUBDOMAIN
            return False, ScopeDecision.EXTERNAL_DOMAIN

        elif self.scope_type == ScopeRuleType.HOSTNAME_ALLOWLIST:
            if cand_hostname in self.allowed_hosts:
                return True, ScopeDecision.IN_SCOPE
            return False, ScopeDecision.OUT_OF_SCOPE

        elif self.scope_type == ScopeRuleType.URL_ALLOWLIST:
            # Check if URL prefix matches any allowed host/path
            if is_same_host or cand_hostname in self.allowed_hosts:
                return True, ScopeDecision.IN_SCOPE
            return False, ScopeDecision.OUT_OF_SCOPE

        return False, ScopeDecision.OUT_OF_SCOPE
