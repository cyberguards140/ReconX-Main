"""
ReconX Stage 17 — Certificate Topology & Graph Relationship Builder.
Constructs canonical graph vertices and directed edges linking domains, certificates,
issuers, SAN coverages, TLS endpoints, and Certificate Transparency log events.
"""

from __future__ import annotations

from typing import Any, Sequence

from reconx.core.certificates.models import (
    CertificateRecord,
    CertificateReuseObservation,
    CTLogEntry,
    SANEntry,
    TLSHandshakeTelemetry,
)


class CertificateRelationshipBuilder:
    """Extracts typed graph relationships from certificate intelligence dossiers."""

    def build_relationships(
        self,
        target: str,
        cert: CertificateRecord | None,
        telemetry: TLSHandshakeTelemetry | None,
        ct_entries: Sequence[CTLogEntry],
        sans: Sequence[SANEntry],
        reuse: Sequence[CertificateReuseObservation],
    ) -> list[dict[str, Any]]:
        """
        Build Stage 7 unified graph relationships.
        """
        clean_target = target.strip().lower().rstrip(".")
        relationships: list[dict[str, Any]] = []

        # 1. Target to Active Certificate
        if cert:
            relationships.append({
                "source": clean_target,
                "relation": "SERVED_BY_CERTIFICATE",
                "target": cert.fingerprint_sha256,
                "properties": {
                    "subject_cn": cert.subject_cn,
                    "not_after": cert.not_after.isoformat(),
                    "is_expired": cert.is_expired,
                },
            })

            # Issuer edge
            if cert.issuer_cn or cert.issuer_id:
                relationships.append({
                    "source": cert.fingerprint_sha256,
                    "relation": "ISSUED_BY_CA",
                    "target": cert.issuer_id or cert.issuer_cn or "UNKNOWN_CA",
                    "properties": {
                        "issuer_org": cert.issuer_org,
                        "issuer_dn": cert.issuer_dn,
                    },
                })

            # SAN coverage edges
            for s in sans:
                relationships.append({
                    "source": cert.fingerprint_sha256,
                    "relation": "COVERS_SAN",
                    "target": s.normalized_value,
                    "properties": {
                        "san_type": s.san_type.value,
                        "relationship": s.relationship.value,
                        "is_wildcard": s.is_wildcard,
                    },
                })

        # 2. TLS Telemetry Endpoint Edge
        if telemetry and telemetry.is_connected and cert:
            relationships.append({
                "source": cert.fingerprint_sha256,
                "relation": "DEPLOYED_ON_ENDPOINT",
                "target": f"{telemetry.target_ip}:{telemetry.port}",
                "properties": {
                    "tls_version": telemetry.negotiated_tls_version,
                    "cipher": telemetry.negotiated_cipher,
                    "alpn": telemetry.alpn_protocol,
                },
            })

        # 3. Certificate Transparency Observations
        for ct in ct_entries[:20]:  # Cap graph edge volume
            entry_id = str(ct.cert_id or ct.log_id or ct.common_name)
            relationships.append({
                "source": clean_target,
                "relation": "OBSERVED_IN_CT_LOG",
                "target": f"CT:{ct.source_name}:{entry_id}",
                "properties": {
                    "source": ct.source_name,
                    "logged_at": ct.logged_at.isoformat() if ct.logged_at else None,
                    "issuer": ct.issuer_name,
                },
            })

        # 4. Certificate Reuse Edges
        for r in reuse:
            for host in r.hostnames:
                if host != clean_target:
                    relationships.append({
                        "source": clean_target,
                        "relation": "SHARES_CERTIFICATE_WITH",
                        "target": host,
                        "properties": {
                            "shared_fingerprint": r.fingerprint_sha256,
                        },
                    })

        return relationships


# Global singleton instance
cert_relationship_builder = CertificateRelationshipBuilder()
