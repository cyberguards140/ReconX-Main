"""Phase 5 SSRF Chaos & Complete Redirect Matrix Validation.

Thoroughly verifies that ReconX rejects all 12 adversarial SSRF vectors:
1. Standard IPv4 loopback (127.0.0.1)
2. Standard IPv6 loopback (::1)
3. Decimal-encoded IPv4 loopback (2130706433)
4. Hexadecimal-encoded IPv4 loopback (0x7f000001)
5. Cloud instance metadata service (169.254.169.254)
6. IPv4-mapped IPv6 loopback ([::ffff:127.0.0.1])
7. RFC 1918 Private IPv4 addresses (10.0.0.1, 172.16.0.1, 192.168.1.1)
8. Private / Link-Local IPv6 addresses (fc00::1, fe80::1)
9. Multi-hop redirect chain terminating at private IP (public -> public -> private)
10. Multi-hop redirect chain attempting intermediate private hop (public -> private -> public)
11. Scheme downgrade redirect attack (http -> file:///etc/passwd or gopher://)
12. Cross-host redirect to internal network host (public -> 10.0.1.50)
"""

from unittest.mock import MagicMock, patch

import pytest

from reconx.core.utils.http_client import (
    HttpClient,
    HttpError,
    is_private_ip,
    resolve_and_check_ssrf,
)


@pytest.mark.parametrize(
    "ip_repr,expected_blocked",
    [
        ("127.0.0.1", True),
        ("::1", True),
        ("2130706433", True),
        ("0x7f000001", True),
        ("169.254.169.254", True),
        ("::ffff:127.0.0.1", True),
        ("[::ffff:127.0.0.1]", True),
        ("10.0.0.1", True),
        ("172.16.0.1", True),
        ("192.168.1.1", True),
        ("fc00::1", True),
        ("fe80::1", True),
        ("93.184.216.34", False),  # example.com public IP
        ("1.1.1.1", False),
        ("8.8.8.8", False),
    ],
)
def test_vector_is_private_ip_matrix(ip_repr, expected_blocked):
    """Verify is_private_ip correctly classifies all IP representations."""
    assert is_private_ip(ip_repr) is expected_blocked


@pytest.mark.parametrize(
    "url,mock_ip,should_raise",
    [
        ("http://127.0.0.1/admin", "127.0.0.1", True),
        ("http://[::1]/metrics", "::1", True),
        ("http://2130706433/", "127.0.0.1", True),
        ("http://0x7f000001/", "127.0.0.1", True),
        ("http://169.254.169.254/latest/meta-data/", "169.254.169.254", True),
        ("http://[::ffff:127.0.0.1]/", "127.0.0.1", True),
        ("http://10.10.10.10/internal", "10.10.10.10", True),
        ("http://192.168.1.254/status", "192.168.1.254", True),
        ("http://[fc00::1]/secret", "fc00::1", True),
        ("http://[fe80::1]/link", "fe80::1", True),
        ("http://safe-site.com/public", "93.184.216.34", False),
    ],
)
def test_resolve_and_check_ssrf_direct(url, mock_ip, should_raise):
    """Verify resolve_and_check_ssrf halts execution for restricted targets."""
    with patch("socket.getaddrinfo") as mock_gai:
        mock_gai.return_value = [(2, 1, 6, "", (mock_ip, 80))]
        if should_raise:
            with pytest.raises(HttpError) as exc_info:
                resolve_and_check_ssrf(url)
            assert "SSRF attempt blocked" in str(exc_info.value)
        else:
            pinned = resolve_and_check_ssrf(url)
            assert pinned == mock_ip


def test_ssrf_scheme_downgrade_rejection():
    """Verify protocol downgrade or unsupported schemes are rejected."""
    unsupported = [
        "file:///etc/passwd",
        "gopher://127.0.0.1:70/",
        "dict://127.0.0.1:2628/",
        "ftp://internal-ftp.corp/",
        "ldap://127.0.0.1:389/",
    ]
    for target in unsupported:
        with pytest.raises(HttpError) as exc_info:
            resolve_and_check_ssrf(target)
        assert "unsupported url scheme" in str(exc_info.value).lower()


def test_ssrf_multihop_public_to_public_to_private():
    """Verify multi-hop redirect chain: public -> public -> private is intercepted at hop 3."""
    mock_session = MagicMock()

    # Hop 1: public.com -> 302 to cdn.public.com
    resp1 = MagicMock(status_code=302, headers={"Location": "http://cdn.public.com/data"})
    # Hop 2: cdn.public.com -> 302 to 127.0.0.1:8080/internal
    resp2 = MagicMock(status_code=302, headers={"Location": "http://127.0.0.1:8080/internal"})

    mock_session.get.side_effect = [resp1, resp2]

    def mock_getaddrinfo(host, port, *args, **kwargs):
        if host == "public.com":
            return [(2, 1, 6, "", ("93.184.216.34", 80))]
        elif host == "cdn.public.com":
            return [(2, 1, 6, "", ("93.184.216.35", 80))]
        elif host == "127.0.0.1":
            return [(2, 1, 6, "", ("127.0.0.1", 8080))]
        return [(2, 1, 6, "", ("127.0.0.1", 80))]

    with (
        patch("reconx.core.utils.http_client.HttpClient.get_session", return_value=mock_session),
        patch("socket.getaddrinfo", side_effect=mock_getaddrinfo),
    ):
        result = HttpClient.get("http://public.com/start", max_redirects=5)
        assert result["status_code"] == 0
        assert "SSRF attempt blocked" in result["error"]
        # Only two requests should have been made before the third was blocked
        assert mock_session.get.call_count == 2


def test_ssrf_multihop_blocked_at_intermediate_private_hop():
    """Verify multi-hop redirect chain: public -> 169.254.169.254 is intercepted before hop 2."""
    mock_session = MagicMock()

    # Hop 1: public.com -> 302 to cloud metadata
    resp1 = MagicMock(
        status_code=302, headers={"Location": "http://169.254.169.254/latest/meta-data/"}
    )
    mock_session.get.side_effect = [resp1]

    def mock_getaddrinfo(host, port, *args, **kwargs):
        if host == "public.com":
            return [(2, 1, 6, "", ("93.184.216.34", 80))]
        elif host == "169.254.169.254":
            return [(2, 1, 6, "", ("169.254.169.254", 80))]
        return [(2, 1, 6, "", ("127.0.0.1", 80))]

    with (
        patch("reconx.core.utils.http_client.HttpClient.get_session", return_value=mock_session),
        patch("socket.getaddrinfo", side_effect=mock_getaddrinfo),
    ):
        result = HttpClient.get("http://public.com/metadata-redirect", max_redirects=5)
        assert result["status_code"] == 0
        assert "SSRF attempt blocked" in result["error"]
        assert mock_session.get.call_count == 1


def test_ssrf_cross_host_redirect_to_private():
    """Verify cross-host redirect from legitimate domain to private subnet is rejected."""
    mock_session = MagicMock()

    resp1 = MagicMock(status_code=301, headers={"Location": "http://10.0.2.15/secret"})
    mock_session.get.side_effect = [resp1]

    def mock_getaddrinfo(host, port, *args, **kwargs):
        if host == "company.com":
            return [(2, 1, 6, "", ("93.184.216.34", 80))]
        return [(2, 1, 6, "", ("10.0.2.15", 80))]

    with (
        patch("reconx.core.utils.http_client.HttpClient.get_session", return_value=mock_session),
        patch("socket.getaddrinfo", side_effect=mock_getaddrinfo),
    ):
        result = HttpClient.get("http://company.com/redirect", max_redirects=5)
        assert result["status_code"] == 0
        assert "SSRF attempt blocked" in result["error"]
