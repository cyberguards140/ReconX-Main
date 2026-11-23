"""ReconX Stage 29 — HTTP Host Header and TLS SNI Probers.

Performs bounded, non-destructive HTTP requests with custom Host headers and
TLS handshakes with specific SNI values against target IP addresses to detect
virtual host routing, default fallbacks, canonical redirects, and certificate bindings.
"""

from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import logging
import re
import socket
import ssl
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

from cryptography import x509
from cryptography.x509.oid import ExtensionOID, NameOID
import httpx

from reconx.core.utils.http_client import is_private_ip
from reconx.core.vhost.models import (
    HostHeaderBehaviorType,
    HostHeaderObservation,
    SniObservation,
    TlsSniStatus,
)

logger = logging.getLogger("reconx.core.vhost.prober")

TITLE_REGEX = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


class HostHeaderProber:
    """Probes HTTP/HTTPS endpoints with varied Host headers to evaluate virtual host routing."""

    def __init__(
        self,
        target_ip: str,
        target_port: int = 80,
        scheme: str = "http",
        timeout: float = 10.0,
        verify_ssl: bool = False,
        follow_redirects: bool = False,
        allow_private_ips: bool = False,
        custom_headers: Optional[Dict[str, str]] = None,
        user_agent: str = "ReconX-VirtualHost-Intelligence/3.0.0",
    ):
        self.target_ip = target_ip.strip()
        self.target_port = target_port
        self.scheme = scheme.lower()
        self.timeout = timeout
        self.verify_ssl = verify_ssl
        self.follow_redirects = follow_redirects
        self.allow_private_ips = allow_private_ips
        self.custom_headers = custom_headers or {}
        self.user_agent = user_agent

        # Validate IP format and SSRF safety
        self._validate_ip_safety()

    def _validate_ip_safety(self) -> None:
        """Validate target IP against SSRF boundaries."""
        try:
            ip_obj = ipaddress.ip_address(self.target_ip)
            if not self.allow_private_ips:
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_reserved
                    or ip_obj.is_link_local
                    or str(ip_obj) == "169.254.169.254"
                ):
                    raise ValueError(f"Target IP {self.target_ip} is private/loopback/metadata; SSRF policy rejected connection.")
        except ValueError as e:
            if "SSRF policy rejected" in str(e):
                raise
            # If target_ip is a hostname rather than an IP, validate it as well
            if not self.allow_private_ips and is_private_ip(self.target_ip):
                raise ValueError(f"Target {self.target_ip} resolves to private range; SSRF policy rejected connection.")

    async def probe(self, host_header: str, is_baseline: bool = False) -> HostHeaderObservation:
        """Execute a safe HTTP request to target IP:port with specified Host header."""
        # CRLF injection guard
        if any(ch in host_header for ch in ("\r", "\n", "\0")):
            raise ValueError(f"CRLF injection detected in host header: {host_header!r}")

        clean_host = host_header.strip()
        obs = HostHeaderObservation(
            target_ip=self.target_ip,
            target_port=self.target_port,
            host_header=clean_host,
            scheme=self.scheme,
            is_baseline=is_baseline,
        )

        # Build URL pointing to IP:port
        is_standard_port = (self.scheme == "http" and self.target_port == 80) or (self.scheme == "https" and self.target_port == 443)
        port_suffix = "" if is_standard_port else f":{self.target_port}"
        # Format IPv6 correctly with brackets if needed
        ip_for_url = f"[{self.target_ip}]" if ":" in self.target_ip and not self.target_ip.startswith("[") else self.target_ip
        url = f"{self.scheme}://{ip_for_url}{port_suffix}/"

        headers = {
            "Host": clean_host,
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "close",
        }
        headers.update(self.custom_headers)

        start_time = time.monotonic()
        try:
            async with httpx.AsyncClient(
                verify=self.verify_ssl,
                timeout=self.timeout,
                follow_redirects=self.follow_redirects,
            ) as client:
                response = await client.get(url, headers=headers)
                obs.response_time_ms = round((time.monotonic() - start_time) * 1000, 2)
                obs.status_code = response.status_code
                obs.content_length = len(response.content)
                obs.body_sha256 = hashlib.sha256(response.content).hexdigest()
                obs.headers = dict(response.headers)
                obs.redirect_target = response.headers.get("location")

                # Extract HTML title
                text_snippet = response.content[:16384].decode("utf-8", errors="ignore")
                match = TITLE_REGEX.search(text_snippet)
                if match:
                    obs.title = match.group(1).strip()[:200]

                # Preliminary behavior type
                if obs.status_code in (301, 302, 307, 308) and obs.redirect_target:
                    obs.behavior_type = HostHeaderBehaviorType.REDIRECTED_HOST
                elif obs.status_code in (400, 403, 404):
                    obs.behavior_type = HostHeaderBehaviorType.REJECTED_HOST
                elif obs.status_code in (500, 502, 503, 504):
                    obs.behavior_type = HostHeaderBehaviorType.ERROR_HOST
                else:
                    obs.behavior_type = HostHeaderBehaviorType.ROUTED_HOST

        except httpx.TimeoutException:
            obs.response_time_ms = round((time.monotonic() - start_time) * 1000, 2)
            obs.error = f"Request timed out after {self.timeout}s"
            obs.behavior_type = HostHeaderBehaviorType.ERROR_HOST
        except httpx.RequestError as e:
            obs.response_time_ms = round((time.monotonic() - start_time) * 1000, 2)
            obs.error = f"HTTP request failed: {str(e)}"
            obs.behavior_type = HostHeaderBehaviorType.ERROR_HOST
        except Exception as e:
            obs.response_time_ms = round((time.monotonic() - start_time) * 1000, 2)
            obs.error = f"Probing exception: {str(e)}"
            obs.behavior_type = HostHeaderBehaviorType.ERROR_HOST

        return obs


class TlsSniProber:
    """Probes TLS/HTTPS endpoints with varied SNI values to evaluate certificate binding and fallback behavior."""

    def __init__(
        self,
        target_ip: str,
        target_port: int = 443,
        timeout: float = 10.0,
        allow_private_ips: bool = False,
    ):
        self.target_ip = target_ip.strip()
        self.target_port = target_port
        self.timeout = timeout
        self.allow_private_ips = allow_private_ips
        self._validate_ip_safety()

    def _validate_ip_safety(self) -> None:
        """Validate target IP against SSRF boundaries."""
        try:
            ip_obj = ipaddress.ip_address(self.target_ip)
            if not self.allow_private_ips:
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_reserved
                    or ip_obj.is_link_local
                    or str(ip_obj) == "169.254.169.254"
                ):
                    raise ValueError(f"Target IP {self.target_ip} is private/loopback/metadata; SSRF policy rejected connection.")
        except ValueError as e:
            if "SSRF policy rejected" in str(e):
                raise
            if not self.allow_private_ips and is_private_ip(self.target_ip):
                raise ValueError(f"Target {self.target_ip} resolves to private range; SSRF policy rejected connection.")

    async def probe(self, sni_value: str, is_baseline: bool = False) -> SniObservation:
        """Execute a TLS handshake presenting sni_value and parse the server certificate."""
        clean_sni = sni_value.strip().lower()
        obs = SniObservation(
            target_ip=self.target_ip,
            target_port=self.target_port,
            sni_value=clean_sni,
            is_baseline=is_baseline,
        )

        loop = asyncio.get_running_loop()

        def _sync_tls_handshake():
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

            # If clean_sni is empty or is an IP, we do not pass server_hostname
            is_ip = False
            try:
                ipaddress.ip_address(clean_sni)
                is_ip = True
            except ValueError:
                pass

            server_host = None if (is_ip or not clean_sni) else clean_sni

            with socket.create_connection((self.target_ip, self.target_port), timeout=self.timeout) as sock:
                with ctx.wrap_socket(sock, server_hostname=server_host) as ssock:
                    tls_ver = ssock.version()
                    cipher_info = ssock.cipher()
                    der_cert = ssock.getpeercert(binary_form=True)
                    return tls_ver, cipher_info, der_cert

        try:
            tls_version, cipher_info, der_cert = await asyncio.wait_for(
                loop.run_in_executor(None, _sync_tls_handshake),
                timeout=self.timeout + 2.0,
            )
            obs.tls_version = tls_version
            if cipher_info:
                obs.cipher_suite = cipher_info[0]

            if der_cert:
                obs.cert_sha256 = hashlib.sha256(der_cert).hexdigest()
                cert = x509.load_der_x509_certificate(der_cert)

                # Extract CN
                cn_attrs = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
                if cn_attrs:
                    obs.certificate_subject = cn_attrs[0].value

                # Extract Issuer
                issuer_attrs = cert.issuer.get_attributes_for_oid(NameOID.ORGANIZATION_NAME) or cert.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)
                if issuer_attrs:
                    obs.issuer = issuer_attrs[0].value

                obs.valid_from = cert.not_valid_before_utc
                obs.valid_to = cert.not_valid_after_utc

                # Extract SANs
                try:
                    san_ext = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
                    sans = san_ext.value.get_values_for_type(x509.DNSName)
                    obs.san_entries = [s.lower() for s in sans]
                except Exception:
                    obs.san_entries = []

                # Classify SNI status
                if not clean_sni or is_baseline:
                    obs.sni_status = TlsSniStatus.NOT_APPLICABLE
                else:
                    all_names = set(obs.san_entries)
                    if obs.certificate_subject:
                        all_names.add(obs.certificate_subject.lower())

                    if clean_sni in all_names:
                        obs.sni_status = TlsSniStatus.SNI_MATCH
                    else:
                        # Check wildcard matches (*.example.com)
                        is_wildcard_match = False
                        parts = clean_sni.split(".")
                        if len(parts) >= 2:
                            parent_wildcard = f"*.{'.'.join(parts[1:])}"
                            if parent_wildcard in all_names:
                                is_wildcard_match = True

                        if is_wildcard_match:
                            obs.sni_status = TlsSniStatus.SNI_WILDCARD_MATCH
                        else:
                            obs.sni_status = TlsSniStatus.SNI_FALLBACK

        except asyncio.TimeoutError:
            obs.error = f"TLS handshake timed out after {self.timeout}s"
            obs.sni_status = TlsSniStatus.HANDSHAKE_FAILED
        except ssl.SSLError as e:
            obs.error = f"SSL error: {str(e)}"
            if "unrecognized_name" in str(e).lower() or "alert" in str(e).lower():
                obs.sni_status = TlsSniStatus.SNI_REJECTED
            else:
                obs.sni_status = TlsSniStatus.HANDSHAKE_FAILED
        except Exception as e:
            obs.error = f"TLS handshake error: {str(e)}"
            obs.sni_status = TlsSniStatus.HANDSHAKE_FAILED

        return obs
