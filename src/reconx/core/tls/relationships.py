"""
ReconX Stage 21 — Stage 7 Knowledge Graph Integration for TLS Intelligence.
Constructs canonical graph nodes and semantic edges representing TLS configurations,
cipher suites, certificate relationships, and ALPN negotiation.
"""

from __future__ import annotations

from typing import Any, Dict, List

from reconx.core.tls.models import TLSObservation


class TLSRelationshipBuilder:
    """Builds Stage 7 Knowledge Graph entities and edges for TLS observations."""

    @classmethod
    def build_graph_elements(cls, obs: TLSObservation) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generate graph nodes and edges from a single TLSObservation.
        """
        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []

        endpoint_str = f"{obs.target_host}:{obs.port}"
        tls_node_id = f"tls:{obs.observation_id}"

        # 1. TLS Configuration Node
        nodes.append({
            "id": tls_node_id,
            "type": "tls_configuration",
            "properties": {
                "endpoint": endpoint_str,
                "protocol": obs.negotiated_protocol,
                "cipher": obs.negotiated_cipher,
                "alpn": obs.alpn_result.negotiated if obs.alpn_result else None,
                "ocsp_stapled": obs.ocsp_stapling.is_stapled if obs.ocsp_stapling else False,
                "is_modern": obs.cryptographic_profile.is_modern if obs.cryptographic_profile else False,
                "has_forward_secrecy": obs.cryptographic_profile.has_forward_secrecy if obs.cryptographic_profile else False,
            },
        })

        # 2. Cipher Suite Node & Edge
        if obs.cipher_suite_details:
            cipher_node_id = f"cipher:{obs.cipher_suite_details.iana_name}"
            nodes.append({
                "id": cipher_node_id,
                "type": "cipher_suite",
                "properties": {
                    "iana_name": obs.cipher_suite_details.iana_name,
                    "openssl_name": obs.cipher_suite_details.openssl_name,
                    "bulk_cipher": obs.cipher_suite_details.bulk_cipher,
                    "key_bits": obs.cipher_suite_details.key_bits,
                    "is_aead": obs.cipher_suite_details.is_aead,
                    "has_forward_secrecy": obs.cipher_suite_details.has_forward_secrecy,
                },
            })
            edges.append({
                "source": tls_node_id,
                "target": cipher_node_id,
                "type": "TLS_NEGOTIATED_CIPHER",
                "properties": {"protocol": obs.negotiated_protocol},
            })

        # 3. Certificate Node & Edge
        if obs.leaf_certificate:
            cert_node_id = f"cert:{obs.leaf_certificate.fingerprint_sha256}"
            edges.append({
                "source": tls_node_id,
                "target": cert_node_id,
                "type": "TLS_PRESENTS_CERTIFICATE",
                "properties": {
                    "is_valid": obs.leaf_certificate.is_currently_valid,
                    "is_expired": obs.leaf_certificate.is_expired,
                },
            })

        # 4. Service Edge (Linking port/service to TLS)
        service_node_id = f"service:{obs.target_host}:{obs.port}:tcp"
        edges.append({
            "source": service_node_id,
            "target": tls_node_id,
            "type": "SERVICE_USES_TLS",
            "properties": {"negotiated_version": obs.negotiated_protocol},
        })

        return {"nodes": nodes, "edges": edges}


tls_relationship_builder = TLSRelationshipBuilder()
