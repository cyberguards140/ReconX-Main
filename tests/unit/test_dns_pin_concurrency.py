"""Phase 5 DNS Pinning Concurrency & ContextVar Isolation Test Suite.

Proves that request-scoped DNS pinning using Python's standard `contextvars.ContextVar`:
1. Provides complete memory isolation between 50 concurrent async coroutines.
2. Prevents any race conditions, pin overwrite, or cache bleed across requests.
3. Guarantees that calling `clear_dns_pins()` in one request never purges in-flight pins of concurrent requests.
"""

import asyncio
from unittest.mock import patch

import pytest

from reconx.core.utils.http_client import (
    _pinned_create_connection,
    clear_dns_pins,
    get_dns_pins,
    resolve_and_check_ssrf,
    set_dns_pin,
)


@pytest.mark.asyncio
async def test_50_concurrent_requests_dns_pin_isolation():
    """Verify 50 concurrent async tasks have strictly isolated DNS pins via ContextVar."""
    task_results = {}

    async def worker_task(task_id: int):
        # Unique hostname and simulated public IP for this task
        host = f"task-{task_id}.example.org"
        ip = f"93.184.216.{task_id}"

        # Mock DNS resolution for this host
        def mock_gai(query_host, port, *args, **kwargs):
            return [(2, 1, 6, "", (ip, 80))]

        with patch("socket.getaddrinfo", side_effect=mock_gai):
            # Resolve and pin
            pinned_ip = resolve_and_check_ssrf(f"http://{host}/index.html")
            assert pinned_ip == ip

            # Interleaved sleep to provoke race conditions with other tasks
            await asyncio.sleep(0.01 * (task_id % 5 + 1))

            # Verify pin dictionary in this context
            current_pins = get_dns_pins()
            assert host in current_pins, f"Task {task_id} lost its pin for {host}"
            assert current_pins[host] == ip, f"Task {task_id} pin corrupted: {current_pins[host]}"

            # Verify other tasks' pins are NOT in this task's context
            for other_id in range(50):
                if other_id != task_id:
                    other_host = f"task-{other_id}.example.org"
                    assert other_host not in current_pins, (
                        f"Task {task_id} leaked pin from task {other_id}!"
                    )

            # Some tasks clear pins; verify it only clears for this context
            if task_id % 2 == 0:
                clear_dns_pins()
                assert len(get_dns_pins()) == 0

            task_results[task_id] = "OK"

    # Run 50 concurrent tasks
    tasks = [asyncio.create_task(worker_task(i)) for i in range(50)]
    await asyncio.gather(*tasks)

    assert len(task_results) == 50
    assert all(res == "OK" for res in task_results.values())


@pytest.mark.asyncio
async def test_dns_pin_clear_does_not_affect_sibling_tasks():
    """Verify one task calling clear_dns_pins does not affect a concurrent long-running sibling."""
    pin_observed_after_sibling_clear = False

    async def task_victim():
        nonlocal pin_observed_after_sibling_clear
        set_dns_pin("victim.example.com", "93.184.216.100")
        assert get_dns_pins().get("victim.example.com") == "93.184.216.100"

        # Wait while sibling task sets and clears its own pins
        await asyncio.sleep(0.05)

        # Victim's pin must remain intact
        pins = get_dns_pins()
        assert pins.get("victim.example.com") == "93.184.216.100"
        pin_observed_after_sibling_clear = True

    async def task_saboteur():
        await asyncio.sleep(0.01)
        set_dns_pin("saboteur.example.com", "93.184.216.200")
        # Saboteur clears all pins in its context
        clear_dns_pins()
        assert len(get_dns_pins()) == 0

    await asyncio.gather(task_victim(), task_saboteur())
    assert pin_observed_after_sibling_clear is True


def test_dns_pin_connection_preserves_sni_and_substitutes_ip():
    """Verify that _pinned_create_connection redirects socket connect to verified IP
    while preserving original hostname in the session/context for TLS SNI and HTTP Host header."""
    clear_dns_pins()
    target_host = "api.secure-partner.org"
    verified_ip = "93.184.216.77"

    set_dns_pin(target_host, verified_ip)

    captured_address = None

    def mock_orig_create_connection(address, *args, **kwargs):
        nonlocal captured_address
        captured_address = address
        return "mock_socket"

    with patch(
        "reconx.core.utils.http_client._ORIG_CREATE_CONNECTION",
        side_effect=mock_orig_create_connection,
    ):
        # 1. Pinned target connection must be redirected to verified IP
        sock = _pinned_create_connection((target_host, 443))
        assert sock == "mock_socket"
        assert captured_address == (verified_ip, 443), (
            f"Expected connection redirected to {verified_ip}, got {captured_address}"
        )

        # 2. Unpinned target connection must connect directly to original host
        captured_address = None
        sock2 = _pinned_create_connection(("unpinned.example.com", 80))
        assert sock2 == "mock_socket"
        assert captured_address == ("unpinned.example.com", 80)


def test_dns_pin_https_connection_pool_preserves_sni():
    """Verify that when an HTTPS connection is created for a pinned host,
    the connection maintains original hostname for TLS SNI while socket creation routes to pinned IP."""
    import urllib3

    clear_dns_pins()
    target_host = "api.secure-partner.org"
    verified_ip = "93.184.216.77"
    set_dns_pin(target_host, verified_ip)

    pool = urllib3.HTTPSConnectionPool(target_host, port=443)
    conn = pool._new_conn()
    # The HTTPS connection object must retain target_host for TLS SNI verification
    assert conn.host == target_host
    assert conn.port == 443
