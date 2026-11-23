"""
ReconX Stage 21 — TLS Protocol Version Intelligence & Controlled Handshake Probing.
Tests endpoint protocol support (TLS 1.3, TLS 1.2, TLS 1.1, TLS 1.0) using safe,
non-intrusive handshakes. Distinguishes negotiated protocols, server rejections,
and local runtime cryptographic constraints.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import ssl
from typing import Dict, List, Optional, Tuple

from reconx.core.tls.models import ProtocolNegotiationStatus, TLSVersionEnum

logger = logging.getLogger("reconx.core.tls.protocols")


class ProtocolProber:
    """Safe protocol negotiation prober for authorized endpoints."""

    VERSION_MAPPING = {
        TLSVersionEnum.TLS_1_3: getattr(ssl.TLSVersion, "TLSv1_3", None),
        TLSVersionEnum.TLS_1_2: getattr(ssl.TLSVersion, "TLSv1_2", None),
        TLSVersionEnum.TLS_1_1: getattr(ssl.TLSVersion, "TLSv1_1", None),
        TLSVersionEnum.TLS_1_0: getattr(ssl.TLSVersion, "TLSv1", None),
    }

    def __init__(self, timeout: float = 3.0) -> None:
        self.timeout = timeout

    async def probe_protocol(
        self,
        ip: str,
        port: int,
        protocol: TLSVersionEnum,
        sni_hostname: Optional[str] = None,
    ) -> Tuple[ProtocolNegotiationStatus, Optional[str], Optional[str]]:
        """
        Attempt a single isolated handshake forcing a specific protocol version.
        Returns: (Status, Negotiated Cipher, Error Message)
        """
        loop = asyncio.get_running_loop()

        def _sync_probe() -> Tuple[ProtocolNegotiationStatus, Optional[str], Optional[str]]:
            target_ssl_ver = self.VERSION_MAPPING.get(protocol)
            if target_ssl_ver is None:
                return ProtocolNegotiationStatus.UNSUPPORTED_LOCAL, None, "Protocol version not supported by local OpenSSL runtime"

            try:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                ctx.minimum_version = target_ssl_ver
                ctx.maximum_version = target_ssl_ver

                # In OpenSSL 3.0+, lowering seclevel may be needed to even test TLS 1.0 / 1.1 locally
                if protocol in (TLSVersionEnum.TLS_1_0, TLSVersionEnum.TLS_1_1):
                    try:
                        ctx.set_ciphers("DEFAULT:@SECLEVEL=0")
                    except Exception:
                        pass

                server_name = sni_hostname if sni_hostname else ip
                with socket.create_connection((ip, port), timeout=self.timeout) as raw_sock:
                    with ctx.wrap_socket(raw_sock, server_hostname=server_name) as ssock:
                        negotiated_cipher = ssock.cipher()
                        cipher_name = negotiated_cipher[0] if negotiated_cipher else None
                        return ProtocolNegotiationStatus.NEGOTIATED, cipher_name, None

            except ssl.SSLError as ssl_err:
                err_str = str(ssl_err)
                if "UNSUPPORTED_PROTOCOL" in err_str or "WRONG_VERSION_NUMBER" in err_str or "unsupported protocol" in err_str.lower():
                    return ProtocolNegotiationStatus.REJECTED, None, err_str
                if "SECLEVEL" in err_str or "ca md too weak" in err_str or "disabled" in err_str.lower():
                    return ProtocolNegotiationStatus.UNSUPPORTED_LOCAL, None, f"Local security policy restriction: {err_str}"
                return ProtocolNegotiationStatus.NEGOTIATION_FAILED, None, err_str

            except (socket.timeout, TimeoutError):
                return ProtocolNegotiationStatus.NEGOTIATION_FAILED, None, "Connection / handshake timed out"
            except ConnectionRefusedError:
                return ProtocolNegotiationStatus.NEGOTIATION_FAILED, None, "Connection refused"
            except Exception as exc:
                return ProtocolNegotiationStatus.NEGOTIATION_FAILED, None, str(exc)

        return await loop.run_in_executor(None, _sync_probe)

    async def probe_all_protocols(
        self,
        ip: str,
        port: int,
        sni_hostname: Optional[str] = None,
        protocols_to_test: Optional[List[TLSVersionEnum]] = None,
    ) -> Dict[TLSVersionEnum, Tuple[ProtocolNegotiationStatus, Optional[str], Optional[str]]]:
        """Probe multiple protocol versions sequentially or in parallel."""
        targets = protocols_to_test or [
            TLSVersionEnum.TLS_1_3,
            TLSVersionEnum.TLS_1_2,
            TLSVersionEnum.TLS_1_1,
            TLSVersionEnum.TLS_1_0,
        ]

        results: Dict[TLSVersionEnum, Tuple[ProtocolNegotiationStatus, Optional[str], Optional[str]]] = {}
        for proto in targets:
            status, cipher, err = await self.probe_protocol(ip, port, proto, sni_hostname)
            results[proto] = (status, cipher, err)

        return results


protocol_prober = ProtocolProber()
