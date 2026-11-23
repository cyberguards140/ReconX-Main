"""
ReconX Stage 21 — OCSP Stapling & Certificate Status Intelligence.
Extracts and parses stapled OCSP responses from peer TLS handshakes without
contacting arbitrary third-party OCSP responder URLs or CRL endpoints.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.tls.models import OCSPStaplingStatus

logger = logging.getLogger("reconx.core.tls.ocsp")


class OCSPStaplingProber:
    """Parses stapled OCSP response data delivered directly within the TLS handshake."""

    @classmethod
    def parse_stapled_response(cls, raw_ocsp_bytes: Optional[bytes]) -> OCSPStaplingStatus:
        """
        Safely parse raw DER OCSP response payload provided by server during handshake.
        """
        if not raw_ocsp_bytes:
            return OCSPStaplingStatus(status="NOT_STAPLED", is_stapled=False)

        status_obj = OCSPStaplingStatus(
            status="STAPLED_GOOD",
            is_stapled=True,
            raw_response_bytes=len(raw_ocsp_bytes),
        )

        try:
            from cryptography.x509 import ocsp
            from cryptography.x509.ocsp import OCSPCertStatus, OCSPResponseStatus

            ocsp_resp = ocsp.load_der_ocsp_response(raw_ocsp_bytes)
            if ocsp_resp.response_status != OCSPResponseStatus.SUCCESSFUL:
                status_obj.status = f"RESPONSE_{ocsp_resp.response_status.name}"
                return status_obj

            cert_status = ocsp_resp.certificate_status
            if cert_status == OCSPCertStatus.GOOD:
                status_obj.status = "GOOD"
                status_obj.cert_status = "GOOD"
            elif cert_status == OCSPCertStatus.REVOKED:
                status_obj.status = "REVOKED"
                status_obj.cert_status = "REVOKED"
            else:
                status_obj.status = "UNKNOWN"
                status_obj.cert_status = "UNKNOWN"

            status_obj.this_update = ocsp_resp.this_update_utc
            status_obj.next_update = ocsp_resp.next_update_utc

        except ImportError:
            # Fallback if cryptography ocsp is unavailable
            status_obj.status = "STAPLED_UNPARSED"
            status_obj.cert_status = "PRESENT"
        except Exception as exc:
            logger.debug("Failed to decode stapled OCSP DER response: %s", exc)
            status_obj.status = "MALFORMED_RESPONSE"

        return status_obj


ocsp_prober = OCSPStaplingProber()
