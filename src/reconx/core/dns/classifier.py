"""
ReconX Stage 13 — DNS Response Status & Error Classification Engine.
Ensures rigorous distinction between authoritative non-existence (NXDOMAIN),
empty answers (NODATA), server failures (SERVFAIL), and network timeouts.
"""

from __future__ import annotations

import logging
from typing import Any

from reconx.core.dns.models import DNSResolutionStatus, DNSResponseCode

logger = logging.getLogger("reconx.core.dns.classifier")


class DNSResponseClassifier:
    """Classifies raw DNS answers and exceptions into unambiguous status states."""

    @staticmethod
    def classify(
        rcode: DNSResponseCode | str,
        answer_count: int = 0,
        exception: Exception | None = None,
    ) -> DNSResolutionStatus:
        """
        Derives an authoritative DNSResolutionStatus based on RCODE, answer count, and exceptions.
        """
        if exception is not None:
            return DNSResponseClassifier.classify_exception(exception)

        clean_rcode = str(rcode.value if isinstance(rcode, DNSResponseCode) else rcode).upper()

        if clean_rcode == "NOERROR":
            if answer_count > 0:
                return DNSResolutionStatus.NOERROR_WITH_ANSWERS
            return DNSResolutionStatus.NODATA

        if clean_rcode == "NXDOMAIN":
            return DNSResolutionStatus.NXDOMAIN
        if clean_rcode == "SERVFAIL":
            return DNSResolutionStatus.SERVFAIL
        if clean_rcode == "REFUSED":
            return DNSResolutionStatus.REFUSED
        if clean_rcode == "FORMERR":
            return DNSResolutionStatus.FORMERR
        if clean_rcode == "NOTIMP":
            return DNSResolutionStatus.NOTIMP
        if clean_rcode == "TIMEOUT":
            return DNSResolutionStatus.TIMEOUT

        return DNSResolutionStatus.UNKNOWN

    @staticmethod
    def classify_exception(exc: Exception) -> DNSResolutionStatus:
        """Translates Python and dnspython exceptions into DNSResolutionStatus."""
        exc_name = type(exc).__name__
        exc_str = str(exc).lower()

        if "NXDOMAIN" in exc_name or "nxdomain" in exc_str:
            return DNSResolutionStatus.NXDOMAIN
        if "NoAnswer" in exc_name or "no answer" in exc_str:
            return DNSResolutionStatus.NODATA
        if "Timeout" in exc_name or "timed out" in exc_str:
            return DNSResolutionStatus.TIMEOUT
        if "NoNameservers" in exc_name or "servfail" in exc_str:
            return DNSResolutionStatus.SERVFAIL
        if "Connection" in exc_name or "refused" in exc_str:
            return DNSResolutionStatus.CONNECTION_FAILURE
        if "FormError" in exc_name or "format" in exc_str:
            return DNSResolutionStatus.FORMERR
        if "ValidationFailure" in exc_name or "dnssec" in exc_str:
            return DNSResolutionStatus.DNSSEC_FAILED

        return DNSResolutionStatus.RESOLVER_UNAVAILABLE

    @staticmethod
    def proves_nonexistence(status: DNSResolutionStatus) -> bool:
        """
        Determines whether a status definitively proves the domain does not exist.
        ONLY NXDOMAIN proves nonexistence. Timeouts, SERVFAIL, NODATA do not.
        """
        return status == DNSResolutionStatus.NXDOMAIN

    @staticmethod
    def is_retryable(status: DNSResolutionStatus) -> bool:
        """Determines whether a status represents a transient, retryable failure."""
        return status in (
            DNSResolutionStatus.TIMEOUT,
            DNSResolutionStatus.SERVFAIL,
            DNSResolutionStatus.CONNECTION_FAILURE,
            DNSResolutionStatus.RESOLVER_UNAVAILABLE,
        )


dns_classifier = DNSResponseClassifier()
