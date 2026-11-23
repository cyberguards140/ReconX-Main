"""
ReconX Stage 21 — Native Asynchronous TLS Collector Engine.
Executes non-intrusive TLS handshakes to collect peer certificates, full certificate
chains, negotiated protocols, cipher suites, ALPN, OCSP stapling, session resumption,
and TLS extensions. Integrates Stage 17 X.509 models and cryptographic classifications.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import ipaddress
import logging
import socket
import ssl
import time
from typing import List, Optional

from reconx.core.certificates.models import CertificateRecord
from reconx.core.certificates.parser import certificate_parser
from reconx.core.tls.alpn import alpn_collector
from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.extensions import tls_extension_parser
from reconx.core.tls.models import (
    ALPNResult,
    OCSPStaplingStatus,
    SessionResumptionBehavior,
    TLSCipherSuite,
    TLSObservation,
)
from reconx.core.tls.ocsp import ocsp_prober
from reconx.core.tls.profile import cryptographic_profile_builder
from reconx.core.tls.session import session_tester

logger = logging.getLogger("reconx.core.tls.collector")


class NativeTLSCollector:
    """Asynchronous, non-intrusive TLS collector."""

    def __init__(self, timeout: float = 5.0) -> None:
        self.timeout = timeout

    async def collect(
        self,
        host: str,
        port: int = 443,
        sni_hostname: Optional[str] = None,
        test_session: bool = True,
        allow_private: bool = False,
    ) -> TLSObservation:
        """
        Execute comprehensive TLS intelligence collection against target endpoint.
        """
        clean_host = host.strip().lower().rstrip(".")
        clean_sni = (sni_hostname or clean_host).strip().lower().rstrip(".")
        start_time = time.perf_counter()
        loop = asyncio.get_running_loop()

        # 1. DNS Resolution
        target_ip = "0.0.0.0"
        try:
            addr_info = await loop.getaddrinfo(clean_host, port, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM)
            if addr_info:
                target_ip = addr_info[0][4][0]
        except Exception as exc:
            obs_id = TLSObservation.compute_id(clean_host, port, None, None)
            return TLSObservation(
                observation_id=obs_id,
                target_host=clean_host,
                target_ip=target_ip,
                port=port,
                sni_hostname=clean_sni,
                confidence_score=0.10,
                confidence_tier="UNKNOWN",
                confidence_rationale="DNS resolution failed",
                error_message=f"DNS resolution failed: {exc}",
                response_time_ms=round((time.perf_counter() - start_time) * 1000, 2),
            )

        # 2. Scope Validation (SSRF Protection)
        if not allow_private:
            try:
                ip_obj = ipaddress.ip_address(target_ip)
                if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or target_ip == "169.254.169.254":
                    obs_id = TLSObservation.compute_id(clean_host, port, None, None)
                    return TLSObservation(
                        observation_id=obs_id,
                        target_host=clean_host,
                        target_ip=target_ip,
                        port=port,
                        sni_hostname=clean_sni,
                        confidence_score=0.10,
                        confidence_tier="UNKNOWN",
                        confidence_rationale="Prohibited address space",
                        error_message=f"Access to private/loopback IP {target_ip} prohibited without authorization",
                        response_time_ms=round((time.perf_counter() - start_time) * 1000, 2),
                    )
            except ValueError:
                pass

        # 3. Synchronous Handshake Execution
        def _execute_tls_handshake() -> tuple[
            Optional[str],
            Optional[str],
            Optional[str],
            Optional[bytes],
            list[bytes],
            Optional[bytes],
            bool,
            Optional[str],
        ]:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            try:
                ctx.set_alpn_protocols(["h2", "http/1.1"])
            except Exception:
                pass

            neg_proto = None
            neg_ciph = None
            sel_alpn = None
            peer_der = None
            chain_ders: list[bytes] = []
            ocsp_raw = None
            v_ok = True
            v_err = None

            try:
                with socket.create_connection((target_ip, port), timeout=self.timeout) as raw_sock:
                    with ctx.wrap_socket(raw_sock, server_hostname=clean_sni) as ssock:
                        neg_proto = ssock.version()
                        c_tup = ssock.cipher()
                        if c_tup:
                            neg_ciph = c_tup[0]
                        sel_alpn = ssock.selected_alpn_protocol()
                        peer_der = ssock.getpeercert(binary_form=True)
                        if hasattr(ssock, "get_raw_ocsp_response"):
                            try:
                                ocsp_raw = ssock.get_raw_ocsp_response()
                            except Exception:
                                pass

                        if hasattr(ssock, "get_verified_chain"):
                            try:
                                verified_chain = ssock.get_verified_chain()
                                if verified_chain:
                                    chain_ders = [c.public_bytes(ssl.Encoding.DER) for c in verified_chain]
                            except Exception:
                                pass

            except ssl.SSLCertVerificationError as cert_err:
                v_ok = False
                v_err = str(cert_err)
            except Exception as exc:
                v_ok = False
                v_err = str(exc)

            if peer_der and not chain_ders:
                chain_ders = [peer_der]

            return neg_proto, neg_ciph, sel_alpn, peer_der, chain_ders, ocsp_raw, v_ok, v_err

        proto, ciph_name, alpn_name, peer_der, chain_ders, ocsp_raw, v_ok, v_err = await loop.run_in_executor(
            None, _execute_tls_handshake
        )

        obs_id = TLSObservation.compute_id(clean_host, port, proto, ciph_name)

        if not proto and not peer_der:
            return TLSObservation(
                observation_id=obs_id,
                target_host=clean_host,
                target_ip=target_ip,
                port=port,
                sni_hostname=clean_sni,
                confidence_score=0.10,
                confidence_tier="UNKNOWN",
                confidence_rationale="Handshake failed or endpoint not responsive",
                error_message=v_err or "TLS handshake failed",
                response_time_ms=round((time.perf_counter() - start_time) * 1000, 2),
            )

        # 4. Parse peer and chain certificates
        leaf_cert: Optional[CertificateRecord] = None
        cert_chain: List[CertificateRecord] = []
        if peer_der:
            try:
                leaf_cert = certificate_parser.parse_der(peer_der, source=f"TLS:{port}")
            except Exception as e:
                logger.debug("Failed to parse leaf DER cert: %s", e)

        for i, c_der in enumerate(chain_ders):
            try:
                c_rec = certificate_parser.parse_der(c_der, source=f"TLS:{port}:chain[{i}]")
                c_rec.chain_depth = i
                cert_chain.append(c_rec)
            except Exception:
                pass

        if not cert_chain and leaf_cert:
            cert_chain = [leaf_cert]

        # 5. Cipher Suite Details
        cipher_details: Optional[TLSCipherSuite] = None
        if ciph_name:
            cipher_details = cipher_registry.get_by_name(ciph_name)

        # 6. ALPN Result
        alpn_result = ALPNResult(
            client_offered=["h2", "http/1.1"],
            negotiated=alpn_name,
            server_supported=[alpn_name] if alpn_name else [],
        )

        # 7. OCSP Stapling Status
        ocsp_status = ocsp_prober.parse_stapled_response(ocsp_raw)

        # 8. Session Resumption Test
        session_res: Optional[SessionResumptionBehavior] = None
        if test_session and proto:
            session_res = await session_tester.test_resumption(
                target_ip, port=port, sni_hostname=clean_sni
            )

        # 9. TLS Extensions
        extensions = tls_extension_parser.synthesize_extensions(
            sni_used=clean_sni,
            alpn_selected=alpn_name,
            ocsp_stapled=ocsp_status.is_stapled,
            session_ticket_seen=bool(session_res and "ticket" in session_res.method),
            protocol_version=proto,
        )

        # 10. Synthesize Cryptographic Profile & Classifications
        profile = cryptographic_profile_builder.build_profile(
            protocol=proto,
            cipher=cipher_details,
            leaf_cert=leaf_cert,
            chain=cert_chain,
            alpn=alpn_result,
            ocsp=ocsp_status,
            session=session_res,
            requested_sni=clean_sni,
        )

        return TLSObservation(
            observation_id=obs_id,
            target_host=clean_host,
            target_ip=target_ip,
            port=port,
            sni_hostname=clean_sni,
            negotiated_protocol=proto,
            negotiated_cipher=ciph_name,
            cipher_suite_details=cipher_details,
            offered_ciphers=[cipher_details] if cipher_details else [],
            alpn_result=alpn_result,
            certificate_chain=cert_chain,
            leaf_certificate=leaf_cert,
            chain_valid=v_ok,
            ocsp_stapling=ocsp_status,
            session_resumption=session_res,
            extensions=extensions,
            cryptographic_profile=profile,
            classifications=profile.classifications,
            confidence_score=1.00,
            confidence_tier="CONFIRMED",
            confidence_rationale="Direct TLS handshake successfully completed",
            source_tool="native_tls_collector",
            observed_at=datetime.now(timezone.utc),
            response_time_ms=round((time.perf_counter() - start_time) * 1000, 2),
            error_message=v_err,
        )


native_tls_collector = NativeTLSCollector()
