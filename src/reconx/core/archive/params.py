"""ReconX Stage 27 — Query Parameter Intelligence & Redaction Engine.

Extracts, indexes, and analyzes query string parameters from historical archive records,
sanitizing credentials, tokens, session IDs, and secret values while tracking parameter
structures and co-occurrence patterns.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Dict, List, Optional, Set
from urllib.parse import parse_qsl

from reconx.core.archive.models import HistoricalQueryParameter

logger = logging.getLogger("reconx.core.archive.params")

SENSITIVE_PARAM_NAMES: Set[str] = {
    "token", "access_token", "refresh_token", "auth_token", "id_token",
    "jwt", "bearer", "api_key", "apikey", "key", "secret", "client_secret",
    "password", "pass", "pwd", "passwd", "code", "session", "session_id",
    "sessid", "phpsessid", "jsessionid", "sig", "signature", "auth",
    "authorization", "private_key", "csrf", "xsrf", "ticket",
}


class QueryParameterAnalyzer:
    """Analyzes historical query strings, aggregates parameters, and enforces redaction."""

    def __init__(self, redact_values: bool = True):
        self.redact_values = redact_values
        self._param_store: Dict[str, HistoricalQueryParameter] = {}

    @classmethod
    def is_sensitive_key(cls, key: str) -> bool:
        """Check if query parameter key indicates confidential data."""
        low = key.lower().replace("-", "_")
        return any(sens in low for sens in SENSITIVE_PARAM_NAMES)

    @classmethod
    def sanitize_value(cls, key: str, value: str, redact: bool = True) -> str:
        """Sanitize query parameter value, redacting secrets if required."""
        if not value:
            return ""
        if redact and cls.is_sensitive_key(key):
            # Compute partial SHA-256 hash for forensic correlation without disclosing raw secret
            h = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8]
            return f"[REDACTED_SECRET_{h}]"
        # Bounded length for non-sensitive values
        return value[:50]

    def process_query_string(self, query_string: Optional[str], path: str) -> List[HistoricalQueryParameter]:
        """Parse query string, record parameters, and return list of observed parameters."""
        if not query_string or not query_string.strip():
            return []

        results: List[HistoricalQueryParameter] = []
        try:
            pairs = parse_qsl(query_string, keep_blank_values=True)
        except Exception:
            return []

        for key, val in pairs:
            clean_key = key.strip()
            if not clean_key:
                continue

            is_sens = self.is_sensitive_key(clean_key)
            safe_val = self.sanitize_value(clean_key, val, redact=self.redact_values)

            if clean_key in self._param_store:
                param = self._param_store[clean_key]
                param.occurrence_count += 1
                if path not in param.associated_paths and len(param.associated_paths) < 20:
                    param.associated_paths.append(path)
            else:
                param = HistoricalQueryParameter(
                    param_name=clean_key,
                    occurrence_count=1,
                    example_value=safe_val,
                    is_sensitive=is_sens,
                    associated_paths=[path],
                )
                self._param_store[clean_key] = param

            results.append(param)

        return results

    def get_aggregated_parameters(self) -> List[HistoricalQueryParameter]:
        """Return all tracked query parameters sorted by occurrence frequency."""
        return sorted(self._param_store.values(), key=lambda p: p.occurrence_count, reverse=True)
