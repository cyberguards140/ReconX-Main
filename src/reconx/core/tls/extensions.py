"""
ReconX Stage 21 — TLS Extension Intelligence & Handshake Extension Analysis.
Identifies and catalogs client and server TLS extensions: Server Name Indication,
ALPN, Supported Groups, Signature Algorithms, Supported Versions, Key Share,
OCSP Status Request, and Session Tickets.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from reconx.core.tls.models import TLSExtension

logger = logging.getLogger("reconx.core.tls.extensions")


class TLSExtensionParser:
    """Parser and registry for TLS Handshake extensions."""

    EXTENSION_NAMES: Dict[int, str] = {
        0: "server_name",
        1: "max_fragment_length",
        5: "status_request",
        10: "supported_groups",
        11: "ec_point_formats",
        13: "signature_algorithms",
        15: "heartbeat",
        16: "application_layer_protocol_negotiation",
        18: "signed_certificate_timestamp",
        21: "padding",
        23: "extended_master_secret",
        35: "session_ticket",
        43: "supported_versions",
        45: "psk_key_exchange_modes",
        51: "key_share",
        65281: "renegotiation_info",
    }

    @classmethod
    def get_extension_name(cls, type_id: int) -> str:
        """Translate extension numeric identifier to standard name."""
        return cls.EXTENSION_NAMES.get(type_id, f"unknown_extension_{type_id}")

    @classmethod
    def synthesize_extensions(
        cls,
        sni_used: Optional[str] = None,
        alpn_selected: Optional[str] = None,
        ocsp_stapled: bool = False,
        session_ticket_seen: bool = False,
        protocol_version: Optional[str] = None,
        cert_scts_count: int = 0,
    ) -> List[TLSExtension]:
        """
        Synthesize observed extensions from validated handshake telemetry.
        """
        extensions: List[TLSExtension] = []

        # 0: SNI
        if sni_used:
            extensions.append(
                TLSExtension(
                    type_id=0,
                    name="server_name",
                    parsed_data={"server_name": sni_used, "name_type": "host_name"},
                    source="client_hello",
                )
            )

        # 16: ALPN
        if alpn_selected:
            extensions.append(
                TLSExtension(
                    type_id=16,
                    name="application_layer_protocol_negotiation",
                    parsed_data={"negotiated_protocol": alpn_selected},
                    source="server_hello",
                )
            )

        # 5: OCSP status_request
        if ocsp_stapled:
            extensions.append(
                TLSExtension(
                    type_id=5,
                    name="status_request",
                    parsed_data={"ocsp_stapled": True, "status_type": "ocsp"},
                    source="server_hello",
                )
            )

        # 35: Session ticket
        if session_ticket_seen:
            extensions.append(
                TLSExtension(
                    type_id=35,
                    name="session_ticket",
                    parsed_data={"ticket_offered": True},
                    source="server_hello",
                )
            )

        # 43: Supported versions (TLS 1.3)
        if protocol_version == "TLSv1.3":
            extensions.append(
                TLSExtension(
                    type_id=43,
                    name="supported_versions",
                    parsed_data={"selected_version": "TLSv1.3"},
                    source="server_hello",
                )
            )
            extensions.append(
                TLSExtension(
                    type_id=51,
                    name="key_share",
                    parsed_data={"key_exchange": "ECDHE"},
                    source="server_hello",
                )
            )

        # 18: SCTs / Certificate Transparency
        if cert_scts_count > 0:
            extensions.append(
                TLSExtension(
                    type_id=18,
                    name="signed_certificate_timestamp",
                    parsed_data={"sct_count": cert_scts_count},
                    source="certificate",
                )
            )

        return extensions


tls_extension_parser = TLSExtensionParser()
