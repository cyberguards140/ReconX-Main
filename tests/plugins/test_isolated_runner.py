"""Unit tests for Phase 6 Gate 4 Pluggable Isolated Plugin Sandbox Runner."""

import asyncio

import pytest

from reconx.core.plugins.base import PluginResult, ReconXPlugin
from reconx.core.plugins.exceptions import PluginExecutionError, PluginTimeoutError
from reconx.core.plugins.isolated_runner import (
    InternalVettedRunner,
    IsolatedNamespaceRunner,
    get_plugin_runner,
)


class MockHealthyPlugin(ReconXPlugin):
    @property
    def name(self) -> str:
        return "mock_healthy"

    async def execute(self, target: str) -> PluginResult:
        return PluginResult(
            status="success",
            findings=[{"title": "Open Port 443"}],
            assets=[{"value": target, "type": "domain"}],
            errors=[],
        )


class MockHangingPlugin(ReconXPlugin):
    @property
    def name(self) -> str:
        return "mock_hanging"

    async def execute(self, target: str) -> PluginResult:
        await asyncio.sleep(10.0)
        return PluginResult(success=True, data={}, errors=[])


class MockFailingPlugin(ReconXPlugin):
    @property
    def name(self) -> str:
        return "mock_failing"

    async def execute(self, target: str) -> PluginResult:
        raise RuntimeError("Fatal memory corrupt simulation")


@pytest.mark.asyncio
async def test_internal_vetted_runner_success():
    runner = InternalVettedRunner()
    plugin = MockHealthyPlugin()
    res = await runner.execute(plugin, "example.com", timeout=2.0)
    assert res.status == "success"
    assert len(res.findings) == 1


@pytest.mark.asyncio
async def test_internal_vetted_runner_timeout():
    runner = InternalVettedRunner()
    plugin = MockHangingPlugin()
    with pytest.raises(PluginTimeoutError) as exc_info:
        await runner.execute(plugin, "example.com", timeout=0.05)
    assert "timed out after 0.05s" in str(exc_info.value)


@pytest.mark.asyncio
async def test_isolated_namespace_runner_success():
    runner = IsolatedNamespaceRunner(max_memory_mb=128, max_cpus=0.5)
    plugin = MockHealthyPlugin()
    res = await runner.execute(plugin, "example.com", timeout=2.0)
    assert res.status == "success"
    assert len(res.findings) == 1


@pytest.mark.asyncio
async def test_isolated_namespace_runner_failing():
    runner = IsolatedNamespaceRunner()
    plugin = MockFailingPlugin()
    with pytest.raises(PluginExecutionError):
        await runner.execute(plugin, "example.com", timeout=2.0)


def test_get_plugin_runner_factory(monkeypatch):
    monkeypatch.setenv("RECONX_PLUGIN_TRUST_MODEL", "internal")
    assert isinstance(get_plugin_runner(), InternalVettedRunner)

    monkeypatch.setenv("RECONX_PLUGIN_TRUST_MODEL", "sandboxed")
    assert isinstance(get_plugin_runner(), IsolatedNamespaceRunner)
