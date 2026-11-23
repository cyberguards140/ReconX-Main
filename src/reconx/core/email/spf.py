"""
ReconX Stage 16 — SPF (Sender Policy Framework) RFC 7208 Parser & Lookup Accounting Engine.
Provides rigorous mechanism extraction, recursive include traversal, cycle detection,
void lookup tracking, and strict 10-lookup limit evaluation.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence, Set

import dns.asyncresolver
import dns.resolver

from reconx.core.email.models import SPFMechanism, SPFPolicyInfo, SPFQualifier

logger = logging.getLogger("reconx.core.email.spf")

# Mechanisms that count toward RFC 7208 10-lookup limit
DNS_LOOKUP_MECHANISMS = {"include", "a", "mx", "ptr", "exists", "redirect"}


class SPFAnalyzer:
    """Rigorous RFC 7208 SPF analyzer and lookup accounting engine."""

    def __init__(
        self,
        timeout: float = 3.0,
        nameservers: Sequence[str] | None = None,
        max_depth: int = 5,
    ) -> None:
        self.timeout = timeout
        self.nameservers = list(nameservers) if nameservers else None
        self.max_depth = max_depth

    def _get_resolver(self) -> dns.asyncresolver.Resolver:
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = self.timeout
        resolver.lifetime = self.timeout
        if self.nameservers:
            resolver.nameservers = list(self.nameservers)
        return resolver

    async def analyze(
        self,
        domain: str,
        enable_recursion: bool = True,
    ) -> SPFPolicyInfo:
        """
        Query and evaluate SPF record for domain, including recursive DNS lookup accounting.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        resolver = self._get_resolver()

        # 1. Fetch TXT records from apex domain
        spf_candidates: list[str] = []
        try:
            answers = await resolver.resolve(clean_domain, "TXT")
            for rdata in answers:
                txt = "".join(
                    s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s)
                    for s in getattr(rdata, "strings", [])
                ).strip()
                if txt.lower().startswith("v=spf1"):
                    spf_candidates.append(txt)
                elif "v=spf1" in txt.lower():
                    # Substring match if record has minor spacing defect
                    spf_candidates.append(txt)
        except Exception as exc:
            logger.debug(f"TXT lookup failed for {clean_domain}: {exc}")
            return SPFPolicyInfo(
                raw_record=None,
                is_valid=False,
                syntax_errors=[f"Failed to query TXT records: {exc}"],
            )

        if not spf_candidates:
            return SPFPolicyInfo(
                raw_record=None,
                is_valid=False,
                syntax_errors=["No SPF record found on domain apex."],
            )

        # RFC 7208 Section 3.2: A domain MUST NOT publish more than one SPF record
        has_multiple = len(spf_candidates) > 1
        raw_record = spf_candidates[0]

        policy_info = self.parse_record(raw_record)
        policy_info.has_multiple_records = has_multiple
        if has_multiple:
            policy_info.is_valid = False
            policy_info.syntax_errors.append(
                f"Multiple SPF records published ({len(spf_candidates)}). RFC 7208 Section 3.2 violation."
            )

        # 2. Recursive Include Resolution & Lookup Accounting
        if enable_recursion and policy_info.is_valid:
            lookup_count, void_count, recursive_errors = await self._calculate_recursive_lookups(
                clean_domain, policy_info, resolver
            )
            policy_info.dns_lookup_count = lookup_count
            policy_info.void_lookup_count = void_count
            policy_info.exceeds_10_lookup_limit = lookup_count > 10
            policy_info.syntax_errors.extend(recursive_errors)

        return policy_info

    def parse_record(self, raw_record: str) -> SPFPolicyInfo:
        """Parse raw SPF string into structured mechanisms, qualifiers, and direct lookups."""
        stripped = raw_record.strip()
        parts = stripped.split()
        if not parts:
            return SPFPolicyInfo(
                raw_record=raw_record,
                is_valid=False,
                syntax_errors=["Empty SPF record."],
            )

        version = parts[0]
        if not version.lower().startswith("v=spf1"):
            return SPFPolicyInfo(
                raw_record=raw_record,
                is_valid=False,
                version=version,
                syntax_errors=[f"Invalid SPF prefix '{version}'. Expected 'v=spf1'."],
            )

        mechanisms: list[SPFMechanism] = []
        includes: list[str] = []
        ip4_blocks: list[str] = []
        ip6_blocks: list[str] = []
        redirect_domain: str | None = None
        all_qualifier: SPFQualifier | None = None
        syntax_errors: list[str] = []
        lookup_count = 0

        for token in parts[1:]:
            token_clean = token.strip()
            if not token_clean:
                continue

            # Parse qualifier (+, -, ~, ?)
            qualifier = SPFQualifier.PASS
            body = token_clean
            if body[0] in ("+", "-", "~", "?"):
                q_char = body[0]
                body = body[1:]
                if q_char == "-":
                    qualifier = SPFQualifier.FAIL
                elif q_char == "~":
                    qualifier = SPFQualifier.SOFTFAIL
                elif q_char == "?":
                    qualifier = SPFQualifier.NEUTRAL

            lower_body = body.lower()

            # 1. Mechanism: 'all'
            if lower_body == "all":
                if all_qualifier is not None:
                    syntax_errors.append(f"Duplicate 'all' mechanism found: '{token_clean}'.")
                all_qualifier = qualifier
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="all",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        is_dns_lookup=False,
                    )
                )
                continue

            # 2. Mechanism: 'include:<domain>'
            if lower_body.startswith("include:"):
                target = body[8:].strip()
                if not target:
                    syntax_errors.append("Empty include mechanism target.")
                else:
                    includes.append(target)
                lookup_count += 1
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="include",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=target,
                        is_dns_lookup=True,
                    )
                )
                continue

            # 3. Mechanism: 'redirect=<domain>' modifier
            if lower_body.startswith("redirect="):
                target = body[9:].strip()
                redirect_domain = target
                lookup_count += 1
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="redirect",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=target,
                        is_dns_lookup=True,
                    )
                )
                continue

            # 4. Mechanism: 'ip4:<cidr>'
            if lower_body.startswith("ip4:"):
                cidr = body[4:].strip()
                ip4_blocks.append(cidr)
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="ip4",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=cidr,
                        is_dns_lookup=False,
                    )
                )
                continue

            # 5. Mechanism: 'ip6:<cidr>'
            if lower_body.startswith("ip6:"):
                cidr = body[4:].strip()
                ip6_blocks.append(cidr)
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="ip6",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=cidr,
                        is_dns_lookup=False,
                    )
                )
                continue

            # 6. Mechanism: 'a', 'a:<domain>', 'a/<prefix>'
            if lower_body == "a" or lower_body.startswith("a:") or lower_body.startswith("a/"):
                target = body[2:] if lower_body.startswith("a:") else None
                lookup_count += 1
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="a",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=target,
                        is_dns_lookup=True,
                    )
                )
                continue

            # 7. Mechanism: 'mx', 'mx:<domain>', 'mx/<prefix>'
            if lower_body == "mx" or lower_body.startswith("mx:") or lower_body.startswith("mx/"):
                target = body[3:] if lower_body.startswith("mx:") else None
                lookup_count += 1
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="mx",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=target,
                        is_dns_lookup=True,
                    )
                )
                continue

            # 8. Mechanism: 'ptr', 'ptr:<domain>' (RFC 7208 deprecated)
            if lower_body == "ptr" or lower_body.startswith("ptr:"):
                target = body[4:] if lower_body.startswith("ptr:") else None
                lookup_count += 1
                syntax_errors.append("Deprecated 'ptr' mechanism used (RFC 7208 Section 5.5).")
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="ptr",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=target,
                        is_dns_lookup=True,
                    )
                )
                continue

            # 9. Mechanism: 'exists:<domain>'
            if lower_body.startswith("exists:"):
                target = body[7:].strip()
                lookup_count += 1
                mechanisms.append(
                    SPFMechanism(
                        mechanism_type="exists",
                        qualifier=qualifier,
                        raw_value=token_clean,
                        target_value=target,
                        is_dns_lookup=True,
                    )
                )
                continue

            # Unrecognized mechanism or modifier
            mechanisms.append(
                SPFMechanism(
                    mechanism_type="unknown",
                    qualifier=qualifier,
                    raw_value=token_clean,
                    is_dns_lookup=False,
                )
            )

        return SPFPolicyInfo(
            raw_record=raw_record,
            is_valid=True,
            version=version,
            mechanisms=mechanisms,
            includes=includes,
            ip4_blocks=ip4_blocks,
            ip6_blocks=ip6_blocks,
            redirect_domain=redirect_domain,
            all_qualifier=all_qualifier,
            dns_lookup_count=lookup_count,
            exceeds_10_lookup_limit=lookup_count > 10,
            syntax_errors=syntax_errors,
        )

    async def _calculate_recursive_lookups(
        self,
        initial_domain: str,
        initial_policy: SPFPolicyInfo,
        resolver: dns.asyncresolver.Resolver,
    ) -> tuple[int, int, list[str]]:
        """
        Recursively traverse includes and redirects to compute total DNS lookups and void lookups.
        Guards against cycles and limits traversal depth.
        """
        visited: Set[str] = {initial_domain.lower()}
        total_lookups = 0
        void_lookups = 0
        errors: list[str] = []

        async def _traverse(policy: SPFPolicyInfo, depth: int) -> None:
            nonlocal total_lookups, void_lookups

            for mech in policy.mechanisms:
                if mech.is_dns_lookup:
                    total_lookups += 1

                # If include or redirect, recurse into target domain
                if mech.mechanism_type in ("include", "redirect") and mech.target_value:
                    target_dom = mech.target_value.strip().lower().rstrip(".")
                    if target_dom in visited:
                        errors.append(f"SPF loop/cycle detected on domain '{target_dom}'.")
                        continue
                    if depth >= self.max_depth:
                        errors.append(f"SPF include recursion depth exceeded max limit ({self.max_depth}).")
                        continue

                    visited.add(target_dom)
                    # Query target TXT records
                    try:
                        ans = await resolver.resolve(target_dom, "TXT")
                        target_spfs = [
                            "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", [])).strip()
                            for r in ans
                            if "".join(s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s) for s in getattr(r, "strings", [])).lower().startswith("v=spf1")
                        ]
                        if not target_spfs:
                            void_lookups += 1
                        else:
                            child_policy = self.parse_record(target_spfs[0])
                            await _traverse(child_policy, depth + 1)
                    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                        void_lookups += 1
                    except Exception as e:
                        void_lookups += 1
                        logger.debug(f"Error querying SPF for include {target_dom}: {e}")

        # Start traversal from initial policy's mechanisms
        await _traverse(initial_policy, 1)

        # Initial policy direct lookups were already added in _traverse
        return total_lookups, void_lookups, errors


# Global singleton instance
spf_analyzer = SPFAnalyzer()
