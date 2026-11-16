import pytest

from reconx.core.jobs.process_manager import ProcessManager


@pytest.mark.asyncio
async def test_process_manager_echo():
    lines = []
    res = await ProcessManager.run_command(
        ["echo", "reconx test line"],
        timeout=5,
        on_stdout=lambda line: lines.append(line.strip()),
    )
    assert res.exit_code == 0
    assert "reconx test line" in res.stdout
    assert "reconx test line" in lines


@pytest.mark.asyncio
async def test_process_manager_timeout():
    res = await ProcessManager.run_command(
        ["sleep", "2"],
        timeout=0.2,
    )
    assert res.timed_out is True
    assert res.exit_code != 0


@pytest.mark.asyncio
async def test_process_manager_invalid_cmd():
    with pytest.raises(ValueError):
        await ProcessManager.run_command([])
