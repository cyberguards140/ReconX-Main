"""
ReconX Stage 24 — HTTP Status & Transport Error Classification Engine.
Classifies HTTP status codes and transport-level network outcomes into authoritative categories
without collapsing transport errors into HTTP status codes or inferring false vulnerabilities.
"""

from __future__ import annotations

from typing import Optional, Tuple

from reconx.core.http.models import HttpStatusClass, ResponseCategory


class HttpStatusClassifier:
    """Classifies HTTP response codes and transport layer outcomes."""

    @staticmethod
    def classify(
        status_code: int,
        error_message: Optional[str] = None,
    ) -> Tuple[ResponseCategory, HttpStatusClass]:
        """
        Classifies status code and error message into (ResponseCategory, HttpStatusClass).
        Preserves distinction between transport failures and HTTP application responses.
        """
        # 1. Transport-level errors (status_code == 0 or explicit error)
        if status_code == 0 or (error_message and status_code is None):
            err_lower = (error_message or "").lower()
            if "timeout" in err_lower or "timed out" in err_lower:
                return ResponseCategory.TIMEOUT, HttpStatusClass.TRANSPORT_ERROR
            if "refused" in err_lower:
                return ResponseCategory.CONNECTION_REFUSED, HttpStatusClass.TRANSPORT_ERROR
            if any(term in err_lower for term in ("ssl", "tls", "certificate", "cert")):
                return ResponseCategory.TLS_FAILURE, HttpStatusClass.TRANSPORT_ERROR
            if any(term in err_lower for term in ("dns", "getaddrinfo", "resolution failed", "name or service not known")):
                return ResponseCategory.DNS_FAILURE, HttpStatusClass.TRANSPORT_ERROR
            if "reset" in err_lower or "connection reset" in err_lower:
                return ResponseCategory.CONNECTION_RESET, HttpStatusClass.TRANSPORT_ERROR
            if "oversized" in err_lower or "too large" in err_lower or "maximum size" in err_lower:
                return ResponseCategory.OVERSIZED_RESPONSE, HttpStatusClass.TRANSPORT_ERROR
            if "unsupported protocol" in err_lower or "scheme" in err_lower:
                return ResponseCategory.UNSUPPORTED_PROTOCOL, HttpStatusClass.TRANSPORT_ERROR
            return ResponseCategory.INVALID_RESPONSE, HttpStatusClass.TRANSPORT_ERROR

        # 2. HTTP Status Code Classifications
        if 100 <= status_code < 200:
            return ResponseCategory.SUCCESSFUL_RESPONSE, HttpStatusClass.INFORMATIONAL

        if 200 <= status_code < 300:
            if status_code == 204:
                return ResponseCategory.NO_CONTENT, HttpStatusClass.SUCCESS
            if status_code == 206:
                return ResponseCategory.PARTIAL_CONTENT, HttpStatusClass.SUCCESS
            return ResponseCategory.SUCCESSFUL_RESPONSE, HttpStatusClass.SUCCESS

        if 300 <= status_code < 400:
            return ResponseCategory.REDIRECT, HttpStatusClass.REDIRECT

        if 400 <= status_code < 500:
            if status_code == 401:
                return ResponseCategory.AUTHENTICATION_REQUIRED, HttpStatusClass.CLIENT_ERROR
            if status_code == 403:
                return ResponseCategory.FORBIDDEN, HttpStatusClass.CLIENT_ERROR
            if status_code == 404:
                return ResponseCategory.NOT_FOUND, HttpStatusClass.CLIENT_ERROR
            if status_code == 405:
                return ResponseCategory.METHOD_NOT_ALLOWED, HttpStatusClass.CLIENT_ERROR
            if status_code == 429:
                return ResponseCategory.RATE_LIMITED, HttpStatusClass.CLIENT_ERROR
            return ResponseCategory.CLIENT_ERROR, HttpStatusClass.CLIENT_ERROR

        if 500 <= status_code < 600:
            return ResponseCategory.SERVER_ERROR, HttpStatusClass.SERVER_ERROR

        return ResponseCategory.UNKNOWN, HttpStatusClass.TRANSPORT_ERROR


http_status_classifier = HttpStatusClassifier()
