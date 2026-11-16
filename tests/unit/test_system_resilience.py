import asyncio

import pytest

from reconx.core.jobs.process_manager import ProcessManager
from reconx.core.jobs.queue import JobQueue
from reconx.core.scope import (
    NormalizedTarget,
    TargetValidationError,
    normalize_target,
    scope_allows,
)
from reconx.core.tools.registry import tool_registry


@pytest.mark.asyncio
async def test_job_queue_high_concurrency_50_jobs():
    """Verify queue handles 50 concurrent jobs with priority ordering."""
    q = JobQueue(max_concurrency=5)

    # Enqueue 50 jobs with varying priorities
    jobs = []
    for i in range(50):
        priority = 50 - i  # 50 down to 1
        j = await q.enqueue("httpx", f"target-{i}.com", "scan-test", priority=priority)
        jobs.append(j)

    assert len(q.list_jobs()) == 50

    # Consume all jobs concurrently
    processed = []

    async def worker():
        while True:
            try:
                job = await asyncio.wait_for(q.get_next_job(), timeout=0.2)
                processed.append(job)
                q.mark_task_done()
            except asyncio.TimeoutError:
                break

    workers = [asyncio.create_task(worker()) for _ in range(5)]
    await asyncio.gather(*workers)

    assert len(processed) == 50
    # First processed job should have highest priority (lowest numerical value: 1)
    assert processed[0].priority <= processed[-1].priority


@pytest.mark.asyncio
async def test_process_manager_tree_kill():
    """Verify process manager can cleanly terminate child subshells without leaving zombies."""
    # Launch a process that spawns sleep in background
    cmd = ["bash", "-c", "sleep 10 & sleep 10 & wait"]
    res = await ProcessManager.run_command(cmd, timeout=0.3)
    assert res.timed_out is True
    assert res.exit_code != 0


def test_tool_adapter_malformed_json_recovery():
    """Verify tool adapters do not crash when encountering malformed or partial output."""
    adapter = tool_registry.get_adapter("httpx")
    assert adapter is not None
    # Feed garbage and partial JSON lines
    corrupted = (
        'NOT_JSON\n{"url":"https://example.com"\n{"url":"https://good.com","status_code":200}\n'
    )
    assets = adapter.normalize_assets(corrupted, "example.com")
    # Should safely extract the valid one and skip the malformed ones
    urls = [a["value"] for a in assets]
    assert "https://good.com" in urls
    assert "https://example.com" not in urls


def test_target_normalization_and_validation():
    """Verify strict validation and normalization of varied targets."""
    # Valid domain
    t1 = normalize_target("  EXAMPLE.COM  ")
    assert t1.value == "example.com"
    assert t1.target_type == "domain"

    # Valid subdomain
    t2 = normalize_target("api.sub.example.com")
    assert t2.value == "api.sub.example.com"
    assert t2.target_type == "subdomain"

    # Valid IP
    t3 = normalize_target("192.168.1.1")
    assert t3.value == "192.168.1.1"
    assert t3.target_type == "ip"

    # Valid CIDR
    t4 = normalize_target("10.0.0.0/24")
    assert t4.value == "10.0.0.0/24"
    assert t4.target_type == "cidr"

    # URL normalization
    t5 = normalize_target("https://portal.example.com:8443/login?ref=1")
    assert t5.value == "https://portal.example.com:8443/login?ref=1"
    assert t5.target_type == "url"

    # Rejection of empty
    with pytest.raises(TargetValidationError):
        normalize_target("   ")

    # Rejection of invalid characters / shell injection attempts
    with pytest.raises(TargetValidationError):
        normalize_target("example.com; rm -rf /")

    with pytest.raises(TargetValidationError):
        normalize_target("example.com && whoami")


def test_scope_enforcement_boundaries():
    """Verify scope inclusion and exclusion boundaries."""
    include_rules = [
        NormalizedTarget(value="*.example.com", target_type="domain"),
        NormalizedTarget(value="192.168.1.0/24", target_type="cidr"),
    ]
    exclude_rules = [
        NormalizedTarget(value="admin.example.com", target_type="subdomain"),
        NormalizedTarget(value="192.168.1.50", target_type="ip"),
    ]

    # In-scope subdomain
    sub = NormalizedTarget(value="api.example.com", target_type="subdomain")
    assert scope_allows(sub, include_rules, exclude_rules) is True

    # Excluded subdomain
    admin_sub = NormalizedTarget(value="admin.example.com", target_type="subdomain")
    assert scope_allows(admin_sub, include_rules, exclude_rules) is False

    # In-scope IP
    ip_in = NormalizedTarget(value="192.168.1.20", target_type="ip")
    assert scope_allows(ip_in, include_rules, exclude_rules) is True

    # Excluded IP
    ip_out = NormalizedTarget(value="192.168.1.50", target_type="ip")
    assert scope_allows(ip_out, include_rules, exclude_rules) is False

    # Completely out of scope domain
    other = NormalizedTarget(value="otherdomain.com", target_type="domain")
    assert scope_allows(other, include_rules, exclude_rules) is False
