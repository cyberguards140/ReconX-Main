"""
ReconX Stage 16 — Email Security Posture Evaluator & Evidence-Based Findings Engine.
Produces actionable, evidence-grounded security findings and calculates comprehensive
defense-in-depth posture scores (0-100) and status classifications.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.email.models import (
    DKIMKeyInfo,
    DMARCPolicyInfo,
    DMARCPolicyMode,
    EmailPostureSummary,
    EmailSecurityFinding,
    FindingSeverity,
    MTASTSMode,
    MTASTSPolicyInfo,
    MXHostInfo,
    SPFPolicyInfo,
    SPFQualifier,
    TLSRPTReportInfo,
)

logger = logging.getLogger("reconx.core.email.posture")


class EmailPostureEvaluator:
    """Calculates email security defense posture score and generates factual findings."""

    def evaluate(
        self,
        domain: str,
        mx_hosts: Sequence[MXHostInfo],
        spf_policy: SPFPolicyInfo | None,
        dmarc_policy: DMARCPolicyInfo | None,
        dkim_keys: Sequence[DKIMKeyInfo],
        mta_sts: MTASTSPolicyInfo | None,
        tls_rpt: TLSRPTReportInfo | None,
    ) -> tuple[EmailPostureSummary, list[EmailSecurityFinding]]:
        """
        Evaluate full email security configuration and produce posture summary with findings.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        findings: list[EmailSecurityFinding] = []

        is_null_mx = any(m.is_null_mx for m in mx_hosts)
        has_mx = len(mx_hosts) > 0 and not is_null_mx

        # 1. Null MX Handling (RFC 7505)
        if is_null_mx:
            findings.append(
                EmailSecurityFinding(
                    finding_id=f"FINDING-EMAIL-NULL-MX-{clean_domain}",
                    title="RFC 7505 Null MX Published",
                    severity=FindingSeverity.INFORMATIONAL,
                    affected_domain=clean_domain,
                    description="Domain publishes an explicit Null MX record indicating it does not accept incoming email.",
                    technical_evidence="MX preference 0 pointing to '.' host.",
                    remediation_guidance="Ensure defensive SPF ('v=spf1 -all') and DMARC ('p=reject') are also published to prevent outbound spoofing.",
                )
            )

        # 2. SPF Evaluation
        has_spf = spf_policy is not None and spf_policy.is_valid
        spf_valid = False
        spf_lookups = 0

        if spf_policy:
            spf_lookups = spf_policy.dns_lookup_count
            spf_valid = spf_policy.is_valid and not spf_policy.has_multiple_records

            if spf_policy.has_multiple_records:
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-SPF-MULTIPLE-{clean_domain}",
                        title="Multiple SPF Records Published (RFC 7208 Violation)",
                        severity=FindingSeverity.CONFIRMED_DEFECT,
                        affected_domain=clean_domain,
                        description="Domain publishes multiple SPF records on apex. Receiving MTAs will evaluate policy as PermError.",
                        technical_evidence=f"Observed multiple SPF TXT records on {clean_domain}.",
                        remediation_guidance="Consolidate all mechanisms into a single authoritative 'v=spf1' record.",
                    )
                )

            if spf_policy.exceeds_10_lookup_limit:
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-SPF-OVERFLOW-{clean_domain}",
                        title="SPF DNS Lookup Limit Exceeded (>10)",
                        severity=FindingSeverity.CONFIRMED_DEFECT,
                        affected_domain=clean_domain,
                        description=(
                            f"SPF policy consumes {spf_lookups} DNS lookups, exceeding the RFC 7208 limit of 10. "
                            "Downstream MTAs will abort evaluation with PermError, dropping or marking messages as untrusted."
                        ),
                        technical_evidence=f"Calculated recursive DNS lookups: {spf_lookups} (Limit: 10).",
                        remediation_guidance="Flatten SPF records using CIDR ip4/ip6 blocks or eliminate redundant includes.",
                    )
                )

            if spf_policy.all_qualifier in (SPFQualifier.PASS, SPFQualifier.NEUTRAL):
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-SPF-PERMISSIVE-{clean_domain}",
                        title="Permissive SPF 'all' Mechanism Qualifier",
                        severity=FindingSeverity.POTENTIAL_WEAKNESS,
                        affected_domain=clean_domain,
                        description=f"SPF record terminates with '{spf_policy.all_qualifier.value}all', permitting unauthorized senders to deliver mail.",
                        technical_evidence=f"Observed SPF record: {spf_policy.raw_record}",
                        remediation_guidance="Change '~all' or '?all' to strict enforcement '-all' or secure soft-fail '~all'.",
                    )
                )
        elif has_mx:
            findings.append(
                EmailSecurityFinding(
                    finding_id=f"FINDING-EMAIL-NO-SPF-{clean_domain}",
                    title="Missing SPF Authentication Record",
                    severity=FindingSeverity.POTENTIAL_WEAKNESS,
                    affected_domain=clean_domain,
                    description="Domain actively routes mail via MX records but publishes no SPF authentication record.",
                    technical_evidence=f"No TXT records matching 'v=spf1' on {clean_domain}.",
                    remediation_guidance="Publish a valid SPF record authorizing official outbound mail relays.",
                )
            )

        # 3. DMARC Evaluation
        has_dmarc = dmarc_policy is not None and dmarc_policy.is_valid
        dmarc_enforced = False
        dmarc_mode = DMARCPolicyMode.UNKNOWN

        if dmarc_policy:
            dmarc_mode = dmarc_policy.policy
            dmarc_enforced = dmarc_mode in (DMARCPolicyMode.QUARANTINE, DMARCPolicyMode.REJECT) and dmarc_policy.percentage == 100

            if not dmarc_policy.is_valid:
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-DMARC-SYNTAX-{clean_domain}",
                        title="Malformed DMARC Policy Record",
                        severity=FindingSeverity.CONFIRMED_DEFECT,
                        affected_domain=clean_domain,
                        description="DMARC record syntax violates RFC 7489 specifications.",
                        technical_evidence="; ".join(dmarc_policy.syntax_errors),
                        remediation_guidance="Ensure record starts with 'v=DMARC1' and contains valid 'p=' policy tag.",
                    )
                )
            elif dmarc_mode == DMARCPolicyMode.NONE:
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-DMARC-NONE-{clean_domain}",
                        title="DMARC Policy Set to Monitoring Only (p=none)",
                        severity=FindingSeverity.CONFIGURATION_OBSERVATION,
                        affected_domain=clean_domain,
                        description="DMARC policy is configured with p=none, offering no rejection or quarantine protection against domain spoofing.",
                        technical_evidence=f"Record: {dmarc_policy.raw_record}",
                        remediation_guidance="Transition DMARC policy from 'none' to 'quarantine' and ultimately 'reject'.",
                    )
                )
        elif has_mx:
            findings.append(
                EmailSecurityFinding(
                    finding_id=f"FINDING-EMAIL-NO-DMARC-{clean_domain}",
                    title="Missing DMARC Enforcement Policy",
                    severity=FindingSeverity.POTENTIAL_WEAKNESS,
                    affected_domain=clean_domain,
                    description="Domain has active MX servers but publishes no DMARC record at _dmarc.",
                    technical_evidence=f"No TXT record found at _dmarc.{clean_domain}.",
                    remediation_guidance="Publish a DMARC policy with reporting (rua) enabled to track domain abuse.",
                )
            )

        # 4. DKIM Evaluation
        valid_dkim_keys = [k for k in dkim_keys if k.is_valid and not k.is_revoked]
        has_dkim = len(valid_dkim_keys) > 0

        for key in dkim_keys:
            if key.is_revoked:
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-DKIM-REVOKED-{key.selector}-{clean_domain}",
                        title=f"Revoked DKIM Selector Key '{key.selector}'",
                        severity=FindingSeverity.CONFIGURATION_OBSERVATION,
                        affected_domain=clean_domain,
                        description=f"DKIM selector '{key.selector}' publishes an empty public key tag 'p=', indicating intentional key revocation.",
                        technical_evidence=f"Host: {key.dns_host}",
                        remediation_guidance="Remove unused revoked selector DNS records after migration.",
                    )
                )
            elif key.key_bits_approx and key.key_bits_approx < 2048:
                findings.append(
                    EmailSecurityFinding(
                        finding_id=f"FINDING-EMAIL-DKIM-WEAK-{key.selector}-{clean_domain}",
                        title=f"Weak DKIM Key Length ({key.key_bits_approx}-bit) on Selector '{key.selector}'",
                        severity=FindingSeverity.POTENTIAL_WEAKNESS,
                        affected_domain=clean_domain,
                        description=f"DKIM selector '{key.selector}' uses a {key.key_bits_approx}-bit RSA key, below current 2048-bit standards.",
                        technical_evidence=f"Host: {key.dns_host}, approximate bit length: {key.key_bits_approx}",
                        remediation_guidance="Upgrade DKIM signing key to at least 2048-bit RSA or Ed25519.",
                    )
                )

        # 5. MTA-STS & TLS-RPT
        has_mta_sts = mta_sts is not None and mta_sts.has_dns_record
        mta_mode = mta_sts.policy_mode if mta_sts else MTASTSMode.UNKNOWN
        has_tls_rpt = tls_rpt is not None and tls_rpt.has_dns_record

        if has_mx and not has_mta_sts:
            findings.append(
                EmailSecurityFinding(
                    finding_id=f"FINDING-EMAIL-MTA-STS-ABSENT-{clean_domain}",
                    title="MTA-STS Transport Security Not Configured",
                    severity=FindingSeverity.CONFIGURATION_OBSERVATION,
                    affected_domain=clean_domain,
                    description="Domain has not deployed MTA Strict Transport Security (RFC 8461) to protect inbound SMTP from downgrade attacks.",
                    technical_evidence=f"No TXT record found at _mta-sts.{clean_domain}.",
                    remediation_guidance="Deploy MTA-STS DNS record and HTTPS policy file to enforce TLS encryption on incoming mail.",
                )
            )

        # 6. Compute Comprehensive Posture Score (0-100)
        score = 0.0

        if is_null_mx:
            score = 95.0
            overall_status = "PROTECTED"
        elif not has_mx and not has_spf and not has_dmarc:
            score = 0.0
            overall_status = "UNCONFIGURED"
        else:
            # SPF Components (max 30 pts)
            if has_spf and spf_valid:
                score += 20.0
                if spf_policy and not spf_policy.exceeds_10_lookup_limit:
                    score += 5.0
                if spf_policy and spf_policy.all_qualifier == SPFQualifier.FAIL:
                    score += 5.0
                elif spf_policy and spf_policy.all_qualifier == SPFQualifier.SOFTFAIL:
                    score += 3.0

            # DMARC Components (max 35 pts)
            if has_dmarc:
                if dmarc_mode == DMARCPolicyMode.REJECT:
                    score += 25.0
                elif dmarc_mode == DMARCPolicyMode.QUARANTINE:
                    score += 18.0
                elif dmarc_mode == DMARCPolicyMode.NONE:
                    score += 8.0

                if dmarc_enforced:
                    score += 5.0
                if dmarc_policy and dmarc_policy.rua_reporting_uris:
                    score += 5.0

            # DKIM Components (max 15 pts)
            if has_dkim:
                score += 10.0
                if any(k.key_bits_approx and k.key_bits_approx >= 2048 for k in valid_dkim_keys):
                    score += 5.0

            # Transport Security (max 20 pts)
            if has_mta_sts:
                if mta_mode == MTASTSMode.ENFORCE:
                    score += 12.0
                elif mta_mode == MTASTSMode.TESTING:
                    score += 7.0
                else:
                    score += 3.0

            if has_tls_rpt:
                score += 8.0

            # Penalties
            if spf_policy and spf_policy.has_multiple_records:
                score -= 25.0
            if spf_policy and spf_policy.exceeds_10_lookup_limit:
                score -= 20.0
            if dmarc_policy and not dmarc_policy.is_valid:
                score -= 20.0
            if has_mx and not has_spf:
                score -= 15.0
            if has_mx and not has_dmarc:
                score -= 15.0

            score = max(0.0, min(100.0, round(score, 1)))

            # Classification
            if any(f.severity == FindingSeverity.CONFIRMED_DEFECT for f in findings):
                overall_status = "DEFECTIVE"
            elif score >= 85.0 and has_spf and dmarc_enforced and has_dkim:
                overall_status = "COMPREHENSIVE"
            elif score >= 65.0 and has_spf and has_dmarc:
                overall_status = "PROTECTED"
            elif score >= 35.0:
                overall_status = "PARTIAL"
            elif has_mx:
                overall_status = "EXPOSED"
            else:
                overall_status = "UNCONFIGURED"

        summary = EmailPostureSummary(
            domain=clean_domain,
            has_mx=has_mx,
            is_null_mx=is_null_mx,
            mx_count=len(mx_hosts),
            has_spf=has_spf,
            spf_valid=spf_valid,
            spf_lookup_count=spf_lookups,
            has_dmarc=has_dmarc,
            dmarc_policy=dmarc_mode,
            dmarc_enforced=dmarc_enforced,
            has_dkim=has_dkim,
            dkim_selectors_found=len(valid_dkim_keys),
            has_mta_sts=has_mta_sts,
            mta_sts_mode=mta_mode,
            has_tls_rpt=has_tls_rpt,
            overall_posture_score=score,
            overall_status=overall_status,
        )

        return summary, findings


# Global singleton instance
email_posture_evaluator = EmailPostureEvaluator()
