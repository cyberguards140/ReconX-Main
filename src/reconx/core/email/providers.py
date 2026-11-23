"""
ReconX Stage 16 — Mail Provider Signature Catalogue & Identification.
Maintains curated signatures for major email hosting, security filtering,
outbound delivery, and routing gateway providers.
"""

from __future__ import annotations

import re
from typing import Sequence

from reconx.core.email.models import MailProviderSignature, MailProviderType

# Curated catalog of recognized email service operators
DEFAULT_MAIL_PROVIDERS: list[MailProviderSignature] = [
    MailProviderSignature(
        provider_id="google-workspace",
        name="Google Workspace (Gmail)",
        provider_type=MailProviderType.HOSTED_MAILBOX,
        mx_patterns=[
            r".*google\.com$",
            r".*googlemail\.com$",
            r"^aspmx.*\.google\.com$",
        ],
        spf_include_patterns=[
            r"_spf\.google\.com",
            r".*google\.com",
        ],
        description="Google Workspace enterprise email and consumer Gmail routing infrastructure.",
    ),
    MailProviderSignature(
        provider_id="microsoft-365",
        name="Microsoft 365 (Exchange Online)",
        provider_type=MailProviderType.HOSTED_MAILBOX,
        mx_patterns=[
            r".*outlook\.com$",
            r".*mail\.protection\.outlook\.com$",
            r".*office365\.com$",
        ],
        spf_include_patterns=[
            r"spf\.protection\.outlook\.com",
            r".*office365\.com",
        ],
        description="Microsoft 365 and Exchange Online inbound and hosted mailbox services.",
    ),
    MailProviderSignature(
        provider_id="proofpoint",
        name="Proofpoint Enterprise Email Protection",
        provider_type=MailProviderType.INBOUND_FILTER,
        mx_patterns=[
            r".*pphosted\.com$",
            r".*proofpoint\.com$",
        ],
        spf_include_patterns=[
            r"_spf\.pphosted\.com",
            r".*proofpoint\.com",
        ],
        description="Proofpoint enterprise inbound secure email gateway and threat filtering.",
    ),
    MailProviderSignature(
        provider_id="mimecast",
        name="Mimecast Secure Email Gateway",
        provider_type=MailProviderType.INBOUND_FILTER,
        mx_patterns=[
            r".*mimecast\.com$",
        ],
        spf_include_patterns=[
            r"_netblocks\.mimecast\.com",
            r".*mimecast\.com",
        ],
        description="Mimecast cloud cybersecurity gateway and email archiving service.",
    ),
    MailProviderSignature(
        provider_id="amazon-ses",
        name="Amazon Simple Email Service (SES)",
        provider_type=MailProviderType.OUTBOUND_RELAY,
        mx_patterns=[
            r".*amazonses\.com$",
            r"^feedback-smtp\..*\.amazonses\.com$",
        ],
        spf_include_patterns=[
            r"amazonses\.com",
        ],
        description="AWS Amazon SES scalable inbound and outbound email delivery service.",
    ),
    MailProviderSignature(
        provider_id="cloudflare-email-routing",
        name="Cloudflare Email Routing",
        provider_type=MailProviderType.ROUTING_GATEWAY,
        mx_patterns=[
            r".*mx\.cloudflare\.net$",
            r".*route.*\.mx\.cloudflare\.net$",
        ],
        spf_include_patterns=[
            r"_spf\.mx\.cloudflare\.net",
        ],
        description="Cloudflare Email Routing lightweight privacy and forwarding proxy gateway.",
    ),
    MailProviderSignature(
        provider_id="fastmail",
        name="Fastmail",
        provider_type=MailProviderType.HOSTED_MAILBOX,
        mx_patterns=[
            r".*messagingengine\.com$",
            r".*fastmail\.com$",
        ],
        spf_include_patterns=[
            r"spf\.messagingengine\.com",
        ],
        description="Fastmail privacy-centric hosted email and messaging service.",
    ),
    MailProviderSignature(
        provider_id="proton-mail",
        name="Proton Mail",
        provider_type=MailProviderType.HOSTED_MAILBOX,
        mx_patterns=[
            r".*protonmail\.ch$",
            r".*proton\.me$",
        ],
        spf_include_patterns=[
            r"_spf\.protonmail\.ch",
        ],
        description="Proton Mail end-to-end encrypted email hosting infrastructure.",
    ),
    MailProviderSignature(
        provider_id="zoho-mail",
        name="Zoho Mail",
        provider_type=MailProviderType.HOSTED_MAILBOX,
        mx_patterns=[
            r".*zoho\.com$",
            r".*zoho\.eu$",
            r".*transmail\.net$",
        ],
        spf_include_patterns=[
            r"zoho\.com",
            r"transmail\.net",
        ],
        description="Zoho Workplace business email hosting and transactional relay.",
    ),
    MailProviderSignature(
        provider_id="sendgrid",
        name="SendGrid (Twilio)",
        provider_type=MailProviderType.OUTBOUND_RELAY,
        mx_patterns=[
            r".*sendgrid\.net$",
        ],
        spf_include_patterns=[
            r"sendgrid\.net",
        ],
        description="Twilio SendGrid transactional and marketing email delivery infrastructure.",
    ),
    MailProviderSignature(
        provider_id="mailgun",
        name="Mailgun (Sinch)",
        provider_type=MailProviderType.OUTBOUND_RELAY,
        mx_patterns=[
            r".*mailgun\.org$",
        ],
        spf_include_patterns=[
            r"mailgun\.org",
        ],
        description="Mailgun developer email API and SMTP relay delivery platform.",
    ),
    MailProviderSignature(
        provider_id="barracuda",
        name="Barracuda Networks Email Security Gateway",
        provider_type=MailProviderType.INBOUND_FILTER,
        mx_patterns=[
            r".*barracudanetworks\.com$",
            r".*ess\.barracuda\.com$",
        ],
        spf_include_patterns=[
            r"barracudanetworks\.com",
        ],
        description="Barracuda cloud-based inbound spam and malware email protection.",
    ),
]


class MailProviderCatalogue:
    """Catalog lookup and pattern matching engine for email providers."""

    def __init__(self, signatures: Sequence[MailProviderSignature] | None = None) -> None:
        self._signatures = list(signatures or DEFAULT_MAIL_PROVIDERS)
        self._mx_compiled = [
            (sig, [re.compile(p, re.IGNORECASE) for p in sig.mx_patterns])
            for sig in self._signatures
        ]
        self._spf_compiled = [
            (sig, [re.compile(p, re.IGNORECASE) for p in sig.spf_include_patterns])
            for sig in self._signatures
        ]

    def list_signatures(self) -> list[MailProviderSignature]:
        """Return all registered mail provider signatures."""
        return list(self._signatures)

    def identify_by_mx(self, hostname: str) -> MailProviderSignature | None:
        """Match an MX hostname against provider signatures."""
        clean = hostname.strip().lower().rstrip(".")
        for sig, regexes in self._mx_compiled:
            for rgx in regexes:
                if rgx.match(clean) or rgx.search(clean):
                    return sig
        return None

    def identify_by_spf_include(self, include_domain: str) -> MailProviderSignature | None:
        """Match an SPF include domain against provider signatures."""
        clean = include_domain.strip().lower().rstrip(".")
        for sig, regexes in self._spf_compiled:
            for rgx in regexes:
                if rgx.match(clean) or rgx.search(clean):
                    return sig
        return None

    def identify_all(
        self,
        mx_hosts: Sequence[str] = (),
        spf_includes: Sequence[str] = (),
    ) -> list[MailProviderSignature]:
        """Identify all unique mail providers observed across MX hosts and SPF includes."""
        matched: dict[str, MailProviderSignature] = {}

        for host in mx_hosts:
            sig = self.identify_by_mx(host)
            if sig and sig.provider_id not in matched:
                matched[sig.provider_id] = sig

        for inc in spf_includes:
            sig = self.identify_by_spf_include(inc)
            if sig and sig.provider_id not in matched:
                matched[sig.provider_id] = sig

        return list(matched.values())


# Global singleton instance
mail_provider_catalogue = MailProviderCatalogue()
