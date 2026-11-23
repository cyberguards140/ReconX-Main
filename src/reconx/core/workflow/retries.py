"""
Failure Classification, Retry Policy & Recovery Management for Stage 8.
Enforces safe, bounded retry backoffs and prevents retrying non-retryable scope/parameter errors.
"""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Any

from reconx.core.workflow.models import FailureClass

logger = logging.getLogger("reconx.core.workflow.retries")


class FailureClassifier:
    """Classifies errors and determines eligibility for automated retries."""

    NON_RETRYABLE_CLASSES = {
        FailureClass.SCOPE_REJECTED,
        FailureClass.INVALID_PARAMETERS,
        FailureClass.UNSUPPORTED_VERSION,
        FailureClass.CANCELLED,
    }

    @classmethod
    def classify(
        cls,
        exit_code: int | None = None,
        error_msg: str | None = None,
        stderr: str | None = None,
    ) -> FailureClass:
        """Analyze failure signatures and classify into canonical FailureClass."""
        text = f"{error_msg or ''} {stderr or ''}".lower()

        if "scope" in text or "restricted" in text or "out of" in text:
            return FailureClass.SCOPE_REJECTED
        if "invalid parameter" in text or "unknown flag" in text or "unrecognized option" in text:
            return FailureClass.INVALID_PARAMETERS
        if "not found" in text or "missing binary" in text:
            return FailureClass.TOOL_UNAVAILABLE
        if "unsupported version" in text or "incompatible" in text:
            return FailureClass.UNSUPPORTED_VERSION
        if "timed out" in text or "timeout" in text:
            return FailureClass.TIMEOUT
        if "cancelled" in text:
            return FailureClass.CANCELLED
        if "quota" in text or "rate limit" in text or "resource limit" in text:
            return FailureClass.RESOURCE_EXHAUSTED
        if exit_code is not None and exit_code != 0:
            return FailureClass.PROCESS_FAILED
        return FailureClass.UNKNOWN

    @classmethod
    def is_retryable(cls, failure_class: FailureClass) -> bool:
        """Return True only if the failure class is safe and eligible for retry."""
        return failure_class not in cls.NON_RETRYABLE_CLASSES


class RetryPolicyManager:
    """Computes bounded exponential backoff with jitter."""

    def __init__(self, base_delay: float = 2.0, max_delay: float = 30.0, jitter: bool = True):
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter

    def compute_backoff(self, attempt: int) -> float:
        """Calculate wait time in seconds before attempt (0-indexed)."""
        backoff = min(self.max_delay, self.base_delay * (2 ** attempt))
        if self.jitter:
            backoff += random.uniform(0.1, 1.0)
        return round(backoff, 2)


retry_policy_manager = RetryPolicyManager()
