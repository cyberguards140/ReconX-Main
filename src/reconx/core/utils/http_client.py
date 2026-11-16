import contextvars
import ipaddress
import logging
import socket
from urllib.parse import urljoin, urlparse

import requests
import urllib3.util.connection as urllib3_conn
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from reconx.core.exceptions.errors import DnsError, HttpError

logger = logging.getLogger("reconx.core.utils.http_client")

USER_AGENT = "ReconX/3.0.0"

# Task-isolated DNS pinning cache for anti-rebinding
_dns_pin_var: contextvars.ContextVar[dict[str, str] | None] = contextvars.ContextVar(
    "dns_pin_cache", default=None
)


def get_dns_pins() -> dict[str, str]:
    pins = _dns_pin_var.get()
    if pins is None:
        pins = {}
        _dns_pin_var.set(pins)
    return pins


def set_dns_pin(host: str, ip: str) -> None:
    pins = dict(get_dns_pins())
    pins[host.strip("[]")] = ip.strip("[]")
    _dns_pin_var.set(pins)


def clear_dns_pins() -> None:
    _dns_pin_var.set({})


class _DnsPinCacheProxy(dict):
    def __getitem__(self, key):
        return get_dns_pins()[key]

    def __setitem__(self, key, value):
        set_dns_pin(key, value)

    def __contains__(self, key):
        return key.strip("[]") in get_dns_pins()

    def get(self, key, default=None):
        return get_dns_pins().get(key.strip("[]"), default)

    def clear(self):
        clear_dns_pins()


_DNS_PIN_CACHE = _DnsPinCacheProxy()
_ORIG_CREATE_CONNECTION = urllib3_conn.create_connection


def _pinned_create_connection(address, *args, **kwargs):
    host, port = address
    pins = get_dns_pins()
    clean_host = host.strip("[]") if isinstance(host, str) else host
    if clean_host in pins:
        pinned_ip = pins[clean_host]
        address = (pinned_ip, port)
    return _ORIG_CREATE_CONNECTION(address, *args, **kwargs)


urllib3_conn.create_connection = _pinned_create_connection


def is_private_ip(ip_str: str, authorized_lab_cidrs: list[str] | None = None) -> bool:
    """Exhaustive check for private, loopback, link-local, multicast, or reserved IPs.

    Handles standard dotted quad, decimal/integer, hexadecimal, octal/shorthand notation,
    IPv6 loopback (::1), IPv6 link-local (fe80::/10), IPv6 unique local (fc00::/7),
    carrier-grade NAT (100.64.0.0/10), and IPv4-mapped IPv6 (::ffff:127.0.0.1).

    If authorized_lab_cidrs is provided or configured, matching private lab CIDRs return False
    (permitted for authorized lab research), while loopback and cloud metadata remain strictly True.
    """
    if not ip_str:
        return False
    clean_str = str(ip_str).strip("[]")
    ip_obj = None

    try:
        ip_obj = ipaddress.ip_address(clean_str)
    except ValueError:
        # Check integer or hexadecimal representation (e.g. 2130706433 or 0x7f000001)
        try:
            val = int(clean_str, 0)
            if 0 <= val <= 0xFFFFFFFF:
                ip_obj = ipaddress.IPv4Address(val)
        except (ValueError, OverflowError):
            pass

    # Check nonstandard notation (octal dotted e.g. 0177.0.0.1, shorthand e.g. 127.1, 0x7f.1)
    if not ip_obj:
        try:
            packed = socket.inet_aton(clean_str)
            if len(packed) == 4 and (clean_str.replace(".", "").isalnum()):
                ip_obj = ipaddress.IPv4Address(packed)
        except (socket.error, ValueError, OSError):
            pass

    if not ip_obj:
        return False

    # Unwrap IPv4-mapped IPv6 address (e.g. ::ffff:127.0.0.1)
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped:
        ip_obj = ip_obj.ipv4_mapped

    # 1. Unconditionally restricted: loopback, link-local, unspecified, multicast, cloud metadata
    if (
        ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_unspecified
        or ip_obj.is_multicast
        or str(ip_obj) == "0.0.0.0"
        or str(ip_obj) == "169.254.169.254"
    ):
        return True

    # 2. Check explicitly authorized private lab CIDRs
    active_lab_cidrs = authorized_lab_cidrs
    if active_lab_cidrs is None:
        try:
            from reconx.core.scope import get_configured_lab_cidrs
            active_lab_cidrs = get_configured_lab_cidrs()
        except Exception:
            active_lab_cidrs = []

    if active_lab_cidrs:
        for cidr in active_lab_cidrs:
            try:
                net = ipaddress.ip_network(cidr.strip(), strict=False)
                if ip_obj in net:
                    return False  # Target matches explicitly authorized private lab network
            except ValueError:
                pass

    if ip_obj.is_private or ip_obj.is_reserved:
        return True

    # Carrier-grade NAT (100.64.0.0/10)
    if isinstance(ip_obj, ipaddress.IPv4Address):
        if ip_obj in ipaddress.IPv4Network("100.64.0.0/10"):
            return True

    if isinstance(ip_obj, ipaddress.IPv6Address):
        if ip_obj in ipaddress.IPv6Network("fc00::/7") or ip_obj in ipaddress.IPv6Network(
            "fe80::/10"
        ):
            return True

    return False


def resolve_and_check_ssrf(url: str, authorized_lab_cidrs: list[str] | None = None) -> str:
    """Resolves hostname, checks against SSRF/rebinding, and returns the pinned IP address."""
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https"):
        raise HttpError(f"SSRF attempt blocked: unsupported URL scheme '{parsed.scheme}'")
    hostname = parsed.hostname

    if not hostname:
        raise HttpError("Invalid URL: missing hostname")

    clean_host = hostname.strip("[]")

    # Direct IP string validation
    if is_private_ip(clean_host, authorized_lab_cidrs=authorized_lab_cidrs):
        raise HttpError(f"SSRF attempt blocked: private/restricted address '{hostname}'")

    if clean_host.lower() in ("localhost", "0.0.0.0", "::1"):  # nosec B104
        raise HttpError("SSRF attempt blocked: localhost/loopback")

    try:
        addr_info = socket.getaddrinfo(clean_host, None)
        ips = [info[4][0] for info in addr_info]
    except socket.gaierror as e:
        raise DnsError(f"DNS resolution failed for {clean_host}: {e}") from e

    if not ips:
        raise DnsError(f"DNS resolution returned no addresses for {clean_host}")

    # If ANY resolved IP is private/loopback/restricted (and not in authorized lab CIDRs), reject.
    for ip in ips:
        ip_str = str(ip)
        if is_private_ip(ip_str, authorized_lab_cidrs=authorized_lab_cidrs):
            raise HttpError(f"SSRF attempt blocked: resolved to private IP {ip_str}")

    # Pin the first verified safe IP for socket connection to defeat DNS rebinding
    pinned_ip = str(ips[0])
    _DNS_PIN_CACHE[clean_host] = pinned_ip
    return pinned_ip


class HttpClient:
    """Canonical Unified HTTP Client, preventing duplicate request wrappers and DNS rebinding."""

    _session = None

    @classmethod
    def get_session(cls) -> requests.Session:
        """Return a configured requests.Session.

        Creates a dedicated session per request to avoid thread-safety issues in async contexts,
        while maintaining test compatibility when _session is explicitly patched.
        """
        if cls._session is not None:
            return cls._session

        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        retry = Retry(
            total=5,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=frozenset(["HEAD", "GET", "OPTIONS", "POST", "PUT", "DELETE", "TRACE"]),
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=20, pool_maxsize=20)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    @staticmethod
    def _execute(
        method: str,
        url: str,
        headers: dict | None = None,
        json: dict | None = None,
        timeout: tuple = (5, 30),
        max_redirects: int = 5,
    ) -> dict:
        req_headers = dict(headers or {})
        # Force connection close to prevent socket reuse across different pinned host requests
        req_headers.setdefault("Connection", "close")
        session = HttpClient.get_session()
        should_close = HttpClient._session is None
        try:
            current_url = url

            for _ in range(max_redirects + 1):
                resolve_and_check_ssrf(current_url)
                if method.upper() == "GET":
                    resp = session.get(
                        current_url, headers=req_headers, timeout=timeout, allow_redirects=False
                    )
                elif method.upper() == "POST":
                    resp = session.post(
                        current_url,
                        json=json,
                        headers=req_headers,
                        timeout=timeout,
                        allow_redirects=False,
                    )
                else:
                    resp = session.request(
                        method,
                        current_url,
                        headers=req_headers,
                        json=json,
                        timeout=timeout,
                        allow_redirects=False,
                    )

                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("Location")
                    if location:
                        current_url = urljoin(current_url, location)
                        continue

                return {
                    "status_code": resp.status_code,
                    "headers": dict(resp.headers),
                    "body": resp.text,
                    "error": None,
                }

            return {
                "status_code": 0,
                "headers": {},
                "body": "",
                "error": "Too many redirects",
            }
        except Exception as e:
            return {
                "status_code": 0,
                "headers": {},
                "body": "",
                "error": str(e),
            }
        finally:
            if should_close:
                try:
                    session.close()
                except Exception as close_err:
                    logger.debug(f"Failed to close session: {close_err}")
            clear_dns_pins()

    @staticmethod
    def get(
        url: str,
        headers: dict | None = None,
        timeout: tuple = (5, 30),
        max_redirects: int = 5,
    ) -> dict:
        """Standard GET request wrapper returning clean status and body."""
        return HttpClient._execute(
            "GET", url, headers=headers, timeout=timeout, max_redirects=max_redirects
        )

    @staticmethod
    def post(
        url: str,
        json: dict | None = None,
        headers: dict | None = None,
        timeout: tuple = (5, 30),
        max_redirects: int = 5,
    ) -> dict:
        return HttpClient._execute(
            "POST", url, headers=headers, json=json, timeout=timeout, max_redirects=max_redirects
        )

    @staticmethod
    def request(
        method: str,
        url: str,
        headers: dict | None = None,
        timeout: tuple = (5, 30),
        max_redirects: int = 5,
    ) -> dict:
        return HttpClient._execute(
            method, url, headers=headers, timeout=timeout, max_redirects=max_redirects
        )


SafeHttpClient = HttpClient
